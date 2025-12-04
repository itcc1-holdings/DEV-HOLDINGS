# -*- coding: utf-8 -*-
import logging
import requests
import json
from datetime import datetime, timedelta
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from contextlib import contextmanager

_logger = logging.getLogger(__name__)

@contextmanager
def microsoft_teams_token(user):
    """Context manager for Microsoft Teams API token"""
    yield user._get_microsoft_teams_token()

class MicrosoftTeams(models.Model):
    _name = 'microsoft.teams'
    _description = 'Microsoft Teams'
    _rec_name = 'name'

    name = fields.Char(string='Team Name', required=True)
    teams_id = fields.Char(string='Microsoft Teams ID', required=True, index=True)
    display_name = fields.Char(string='Display Name')
    description = fields.Text(string='Description')
    visibility = fields.Selection([
        ('private', 'Private'),
        ('public', 'Public')
    ], string='Visibility', default='private')

    # Owner and members
    owner_id = fields.Many2one('res.users', string='Owner', required=True, ondelete='cascade')
    member_ids = fields.Many2many('res.users', string='Members')

    # Calendar integration
    calendar_id = fields.Many2one('microsoft.calendar', string='Associated Calendar')
    event_ids = fields.One2many('calendar.event', 'teams_id', string='Events')

    # Sync fields
    last_sync_date = fields.Datetime(string='Last Sync Date')
    sync_status = fields.Selection([
        ('pending', 'Pending'),
        ('syncing', 'Syncing'),
        ('success', 'Success'),
        ('error', 'Error')
    ], string='Sync Status', default='pending')
    sync_error = fields.Text(string='Sync Error')

    # Teams specific fields
    web_url = fields.Char(string='Teams Web URL')
    email = fields.Char(string='Team Email')
    is_archived = fields.Boolean(string='Is Archived', default=False)

    _sql_constraints = [
        ('unique_teams_id', 'UNIQUE(teams_id)', 
         'Microsoft Teams ID must be unique!')
    ]

    def action_create_teams_meeting(self, event_data):
        """Create a Teams meeting for a calendar event"""
        self.ensure_one()

        try:
            with microsoft_teams_token(self.owner_id) as token:
                if not token:
                    raise UserError(_('No valid Microsoft Teams token found for user %s') % self.owner_id.name)

                # Create online meeting
                meeting_data = self._prepare_meeting_data(event_data)
                meeting = self._create_online_meeting(token, meeting_data)

                return meeting

        except Exception as e:
            _logger.error('Failed to create Teams meeting: %s', str(e))
            raise UserError(_('Failed to create Teams meeting: %s') % str(e))

    def _prepare_meeting_data(self, event_data):
        """Prepare meeting data for Microsoft Teams API"""
        return {
            'subject': event_data.get('name', 'Meeting'),
            'startDateTime': event_data.get('start', datetime.now()).isoformat(),
            'endDateTime': event_data.get('stop', datetime.now() + timedelta(hours=1)).isoformat(),
            'isOnlineMeeting': True,
            'onlineMeetingProvider': 'teamsForBusiness',
            'attendees': [
                {'emailAddress': {'address': attendee.email}}
                for attendee in event_data.get('partner_ids', [])
                if attendee.email
            ],
            'body': {
                'contentType': 'HTML',
                'content': event_data.get('description', '')
            }
        }

    def _create_online_meeting(self, token, meeting_data):
        """Create online meeting using Microsoft Graph API"""
        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }

        # Use the user's calendar to create the meeting
        url = 'https://graph.microsoft.com/v1.0/me/events'

        response = requests.post(url, headers=headers, json=meeting_data, timeout=30)

        if response.status_code == 201:
            meeting_info = response.json()
            return {
                'meeting_id': meeting_info.get('id'),
                'join_url': meeting_info.get('onlineMeeting', {}).get('joinUrl'),
                'meeting_url': meeting_info.get('webLink')
            }
        else:
            _logger.error('Failed to create Teams meeting: %s', response.text)
            raise UserError(_('Failed to create Teams meeting. Status: %s') % response.status_code)

    def action_sync_teams(self):
        """Sync teams from Microsoft Graph API"""
        self.ensure_one()

        try:
            self.sync_status = 'syncing'

            with microsoft_teams_token(self.owner_id) as token:
                if not token:
                    raise UserError(_('No valid Microsoft Teams token found'))

                teams = self._fetch_teams_from_graph(token)
                self._update_teams_data(teams)

                self.sync_status = 'success'
                self.last_sync_date = fields.Datetime.now()

        except Exception as e:
            self.sync_status = 'error'
            self.sync_error = str(e)
            _logger.error('Teams sync failed: %s', str(e))
            raise UserError(_('Teams sync failed: %s') % str(e))

    def _fetch_teams_from_graph(self, credentials, user_identifier):
        """Fetch Teams cho user (dùng cho sync)"""
        try:
            response = credentials.call_graph_api(
                f"/users/{user_identifier}/joinedTeams"
            )
            return response.get("value", []) if response else []
        except Exception as e:
            _logger.warning(f"Error fetching user Teams: {str(e)}")
            return []

    def _update_teams_data(self, teams_data):
        """Update teams data from Microsoft Graph API response"""
        for team_data in teams_data:
            team_id = team_data.get('id')
            existing_team = self.search([('teams_id', '=', team_id)], limit=1)

            team_vals = {
                'name': team_data.get('displayName'),
                'teams_id': team_id,
                'display_name': team_data.get('displayName'),
                'description': team_data.get('description'),
                'visibility': team_data.get('visibility', 'private'),
                'web_url': team_data.get('webUrl'),
                'email': team_data.get('mail'),
                'is_archived': team_data.get('isArchived', False),
            }

            if existing_team:
                existing_team.write(team_vals)
            else:
                team_vals['owner_id'] = self.owner_id.id
                self.create(team_vals)

    def action_view_events(self):
        """Open the list of events for this team"""
        self.ensure_one()
        return {
            'name': _('Events - %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'calendar.event',
            'view_mode': 'calendar,tree,form',
            'domain': [('teams_id', '=', self.id)],
            'context': {
                'default_teams_id': self.id,
                'search_default_teams_id': self.id,
            },
        }

    @api.model
    def sync_all_teams(self):
        """Sync all teams for all users with valid tokens"""
        users = self.env['res.users'].search([
            ('microsoft_teams_token', '!=', False)
        ])

        for user in users:
            try:
                user_teams = self.search([('owner_id', '=', user.id)])
                for team in user_teams:
                    team.action_sync_teams()
            except Exception as e:
                _logger.error('Failed to sync teams for user %s: %s', user.name, str(e))

    # @api.model
    # def extract_teams_meeting_from_event(self, event_data):
    #     """Trích xuất thông tin Teams meeting từ event data"""
    #     if (
    #         not event_data.get("isOnlineMeeting")
    #         or event_data.get("onlineMeetingProvider") != "teamsForBusiness"
    #     ):
    #         return False

    #     meeting_info = {
    #         "is_teams_meeting": True,
    #         "teams_meeting_id": event_data.get("id"),
    #         "teams_meeting_url": event_data.get("webLink"),
    #         "teams_join_url": (event_data.get("onlineMeeting") or {}).get("joinUrl"),
    #         "teams_sync_status": "synced",
    #         "teams_last_sync": fields.Datetime.now(),
    #         "sync_source": "outlook_sync",
    #     }

    #     # Trích xuất Meeting ID và Passcode từ body
    #     body_content = (event_data.get("body") or {}).get("content", "")
    #     if body_content:
    #         import re

    #         meeting_id_match = re.search(r"Meeting ID:\s*([0-9\s]+)", body_content)
    #         if meeting_id_match:
    #             meeting_info["teams_meeting_display_id"] = meeting_id_match.group(
    #                 1
    #             ).strip()

    #         passcode_match = re.search(r"Passcode:\s*([A-Za-z0-9]+)", body_content)
    #         if passcode_match:
    #             meeting_info["teams_meeting_passcode"] = passcode_match.group(1).strip()

    #     # Lưu organizer email
    #     organizer_email = (
    #         (event_data.get("organizer") or {}).get("emailAddress") or {}
    #     ).get("address")
    #     if organizer_email:
    #         meeting_info["teams_organizer_email"] = organizer_email

    #     return meeting_info

    # @api.model
    # def find_or_create_teams_for_meeting(
    #     self, event_data, calendar, credentials, user_identifier
    # ):
    #     """Tìm hoặc tạo Microsoft Teams record cho meeting"""
    #     # Tìm Teams record hiện có
    #     organizer_email = (
    #         (event_data.get("organizer") or {}).get("emailAddress") or {}
    #     ).get("address")
    #     user = None

    #     if organizer_email:
    #         user = self.env["res.users"].search(
    #             [("email", "=ilike", organizer_email)], limit=1
    #         )
    #         if user:
    #             teams_record = self.search([("owner_id", "=", user.id)], limit=1)
    #             if teams_record:
    #                 return teams_record

    #     # Nếu không tìm thấy, tạo Teams record mới
    #     if not user:
    #         user = calendar.owner_id if calendar else self.env.user

    #     return self._create_teams_from_meeting_context(
    #         event_data, calendar, credentials, user_identifier, user
    #     )

    # def _create_teams_from_meeting_context(self, event_data, calendar, credentials, user_identifier, user):
    #     """Tạo Microsoft Teams từ meeting context"""
    #     organizer_email = ((event_data.get('organizer') or {}).get('emailAddress') or {}).get('address')
    #     organizer_name = ((event_data.get('organizer') or {}).get('emailAddress') or {}).get('name')

    #     try:
    #         # Thử fetch Teams data từ API
    #         teams_data = self._fetch_teams_from_graph(credentials, user_identifier)
    #         if teams_data:
    #             # Tạo từ Teams data thực
    #             first_team = teams_data[0]
    #             teams_record = self.env['microsoft.teams'].create({
    #                 'name': first_team.get('displayName', f"{user.name}'s Team"),
    #                 'teams_id': first_team.get('id'),
    #                 'display_name': first_team.get('displayName'),
    #                 'description': first_team.get('description', ''),
    #                 'visibility': first_team.get('visibility', 'private'),
    #                 'owner_id': user.id,
    #                 'web_url': first_team.get('webUrl'),
    #                 'email': first_team.get('mail'),
    #                 'sync_status': 'success',
    #                 'last_sync_date': fields.Datetime.now(),
    #             })

    #             teams_record._create_integration_with_calendar(calendar)
    #             # # Tạo integration với calendar
    #             # self._create_calendar_teams_integration(calendar, teams_record)

    #             return teams_record
    #     except Exception as e:
    #         _logger.warning(f'Could not fetch Teams data: {str(e)}')

    #     # Tạo placeholder Teams record
    #     teams_record = self.create({
    #         'name': f"{organizer_name or user.name}'s Teams",
    #         'teams_id': f'placeholder_{user.id}_{int(datetime.now().timestamp())}',
    #         'display_name': f"{organizer_name or user.name}'s Teams",
    #         'owner_id': user.id,
    #         'sync_status': 'pending',
    #     })

    #     # Tạo integration với calendar
    #     teams_record._create_integration_with_calendar(calendar)

    #     return teams_record

    # def _create_integration_with_calendar(self, calendar):
    #     """Tạo integration giữa calendar và teams"""
    #     if not calendar:
    #         return

    #     # Kiểm tra integration đã tồn tại chưa
    #     existing_integration = self.env['microsoft.calendar.team'].search([
    #         ('calendar_id', '=', calendar.id),
    #         ('teams_id', '=', self.id)
    #     ], limit=1)

    #     if not existing_integration:
    #         self.env['microsoft.calendar.team'].create({
    #             'name': f'{calendar.name} - {self.name}',
    #             'calendar_id': calendar.id,
    #             'teams_id': self.id,
    #             'auto_create_teams_meetings': False,  # Không tạo mới cho sync
    #             'auto_update_teams_meetings': True,
    #             'sync_direction': 'bidirectional',
    #             'is_active': True,
    #         })
    #         _logger.info(f'Created integration: {calendar.name} - {self.name}')

    # @api.model
    # def post_sync_teams_linking(self, user_id):
    #     """Sau khi đồng bộ, liên kết các Teams meetings chưa có Teams record"""
    #     unlinked_events = self.env["calendar.event"].search(
    #         [
    #             ("user_id", "=", user_id),
    #             ("is_teams_meeting", "=", True),
    #             ("teams_id", "=", False),
    #             ("teams_organizer_email", "!=", False),
    #         ]
    #     )

    #     linked_count = 0
    #     for event in unlinked_events:
    #         teams_id = self._find_teams_for_organizer_email(event.teams_organizer_email)
    #         if teams_id:
    #             event.write({"teams_id": teams_id})
    #             linked_count += 1

    #     if linked_count > 0:
    #         _logger.info(f"Đã liên kết {linked_count} Teams meetings với Teams records")

    # def _find_teams_for_organizer_email(self, organizer_email):
    #     """Tìm Teams cho organizer email"""
    #     if not organizer_email:
    #         return False

    #     user = self.env["res.users"].search(
    #         [("email", "=ilike", organizer_email)], limit=1
    #     )
    #     if not user:
    #         return False

    #     teams = self.search([("owner_id", "=", user.id)], limit=1)
    #     return teams.id if teams else False
