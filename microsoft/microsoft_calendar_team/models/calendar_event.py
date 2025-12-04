# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError
import logging
_logger = logging.getLogger(__name__)

class CalendarEvent(models.Model):
    _inherit = 'calendar.event'

    # Microsoft Teams integration
    teams_id = fields.Many2one('microsoft.teams', string='Microsoft Teams')
    teams_meeting_id = fields.Char(string='Teams Meeting ID')
    teams_meeting_url = fields.Char(string='Teams Meeting URL')
    teams_join_url = fields.Char(string='Teams Join URL')
    is_teams_meeting = fields.Boolean(string='Is Teams Meeting', default=False)
    teams_organizer_email = fields.Char(string='Teams Organizer Email')

    # Teams meeting status
    teams_sync_status = fields.Selection([
        ('not_synced', 'Not Synced'),
        ('syncing', 'Syncing'),
        ('synced', 'Synced'),
        ('sync_error', 'Sync Error')
    ], string='Teams Sync Status', default='not_synced', compute='_compute_teams_sync_status', store=True)

    teams_last_sync = fields.Datetime(string='Last Teams Sync')
    teams_sync_error = fields.Text(string='Teams Sync Error')

    @api.depends('teams_meeting_id', 'teams_sync_error')
    def _compute_teams_sync_status(self):
        """Compute Teams sync status based on meeting ID and errors"""
        for record in self:
            if record.teams_meeting_id:
                record.teams_sync_status = 'synced'
            elif record.teams_sync_error:
                record.teams_sync_status = 'sync_error'
            else:
                record.teams_sync_status = 'not_synced'

    def action_create_teams_meeting(self):
        """Create a Teams meeting for this calendar event"""
        self.ensure_one()

        if self.teams_join_url:
            raise UserError(_('Teams meeting already exists for this event'))

        try:

            # Create Teams meeting
            meeting_info = self._create_teams_meeting_direct()

            # Update event with Teams meeting info
            self.write({
                'teams_meeting_id': meeting_info.get('meeting_id'),
                'teams_meeting_url': meeting_info.get('meeting_url'),
                'teams_join_url': meeting_info.get('join_url'),
                'is_teams_meeting': True,
                'teams_sync_status': 'synced',
                'teams_last_sync': fields.Datetime.now(),
                'teams_sync_error': False,
            })

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Success'),
                    'message': _('Teams meeting created successfully'),
                    'type': 'success',
                }
            }

        except Exception as e:
            self.write({
                'teams_sync_status': 'sync_error',
                'teams_sync_error': str(e),
            })
            raise UserError(_('Failed to create Teams meeting: %s') % str(e))

    def _create_teams_meeting_direct(self):
        """Tạo Teams meeting trực tiếp qua Graph API"""
        try:
            # Lấy credentials từ user hiện tại
            user_config = self.env['microsoft.user.config'].search([
                ('user_id', '=', self.env.user.id)
            ], limit=1)

            if not user_config:
                raise UserError(_('Microsoft credentials not configured for current user'))

            # Tạo sync manager để lấy credentials
            sync_manager = self.env['microsoft.calendar.sync.manager'].create({
                'user_config_id': user_config.id
            })
            credentials, user_identifier = sync_manager._graph()

            update_data = {
                "isOnlineMeeting": True,
                "onlineMeetingProvider": "teamsForBusiness",
            }

            # Tạo meeting qua Graph API
            response = credentials.call_graph_api(
                endpoint=f"/users/{user_identifier}/events/{self.microsoft_event_id}",
                method="PATCH",
                data=update_data,
            )

            if not response:
                raise Exception("Failed to create meeting via Graph API")

            # Extract thông tin meeting
            online_meeting = response.get('onlineMeeting') or {}
            join_url = online_meeting.get('joinUrl')

            if not join_url:
                raise Exception("No join URL returned from API")

            return {
                'meeting_id': response.get('id'),
                'join_url': join_url,
                'meeting_url': response.get('webLink', '')
            }

        except Exception as e:
            _logger.error(f'Failed to create Teams meeting directly: {str(e)}')
            raise Exception(f'API Error: {str(e)}')

    def action_update_teams_meeting(self):
        """Update Teams meeting for this calendar event"""
        self.ensure_one()

        if not self.teams_meeting_id:
            raise UserError(_('No Teams meeting found for this event'))

        try:
            # Update meeting data
            meeting_data = {
                'subject': self.name,
                'startDateTime': self.start.isoformat(),
                'endDateTime': self.stop.isoformat(),
                'body': {
                    'contentType': 'HTML',
                    'content': self.description or ''
                }
            }

            # Update Teams meeting
            self._update_teams_meeting(meeting_data)

            self.write({
                'teams_sync_status': 'synced',
                'teams_last_sync': fields.Datetime.now(),
                'teams_sync_error': False,
            })

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Success'),
                    'message': _('Teams meeting updated successfully'),
                    'type': 'success',
                }
            }

        except Exception as e:
            self.write({
                'teams_sync_status': 'sync_error',
                'teams_sync_error': str(e),
            })
            raise UserError(_('Failed to update Teams meeting: %s') % str(e))

    def action_delete_teams_meeting(self):
        """Delete Teams meeting for this calendar event"""
        self.ensure_one()

        if not self.teams_join_url:
            raise UserError(_('No Teams meeting found for this event'))

        try:
            # Delete Teams meeting
            self._delete_teams_meeting()

            # Clear Teams meeting info
            self.write({
                'teams_meeting_id': False,
                'teams_meeting_url': False,
                'teams_join_url': False,
                'is_teams_meeting': False,
                'teams_sync_status': 'not_synced',
                'teams_sync_error': False,
            })

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Success'),
                    'message': _('Teams meeting deleted successfully'),
                    'type': 'success',
                }
            }

        except Exception as e:
            self.write({
                'teams_sync_status': 'sync_error',
                'teams_sync_error': str(e),
            })
            raise UserError(_('Failed to delete Teams meeting: %s') % str(e))

    def _update_teams_meeting(self, meeting_data):
        """Update Teams meeting using Microsoft Graph API"""
        if not self.teams_id or not self.teams_meeting_id:
            return

        # This would require implementing the update logic
        # using Microsoft Graph API PATCH request
        pass

    def _delete_teams_meeting(self):
        """Delete Teams meeting using Microsoft Graph API"""

        try:
            # Lấy credentials từ user hiện tại
            user_config = self.env["microsoft.user.config"].search(
                [("user_id", "=", self.env.user.id)], limit=1
            )

            if not user_config:
                raise UserError(
                    _("Microsoft credentials not configured for current user")
                )

            # Tạo sync manager để lấy credentials
            sync_manager = self.env["microsoft.calendar.sync.manager"].create(
                {"user_config_id": user_config.id}
            )
            credentials, user_identifier = sync_manager._graph()

            update_data = {
                "isOnlineMeeting": False,
                "location": {"displayName": ""},
                "body": {
                    "contentType": "text",
                    "content": self.description or "", 
                },
            }

            # Tạo meeting qua Graph API
            response = credentials.call_graph_api(
                endpoint=f"/users/{user_identifier}/events/{self.microsoft_event_id}",
                method="PATCH",
                data=update_data,
            )

            if not response:
                raise Exception("Failed to remove meeting via Graph API")

        except Exception as e:
            _logger.error(f"Failed to remove Teams meeting directly: {str(e)}")
            raise Exception(f"API Error: {str(e)}")

    # @api.model
    # def create(self, vals):
    #     event = super(CalendarEvent, self).create(vals)

    #     should_create_teams = (
    #         vals.get("is_teams_meeting")
    #         and event.teams_id
    #         and not event.teams_join_url  # Chưa có join URL từ sync
    #         and not event.teams_meeting_id  # Chưa có meeting ID
    #     )

    #     if should_create_teams:
    #         try:
    #             event.action_create_teams_meeting()
    #             _logger.info(
    #                 f"Auto-created Teams meeting for manual event: {event.name}"
    #             )
    #         except Exception as e:
    #             _logger.error("Auto Teams meeting creation failed: %s", str(e))
    #     elif event.sync_source == "outlook_sync" and event.is_teams_meeting:
    #         _logger.info(f"Teams meeting synced from Outlook: {event.name}")

    #     return event

    # def write(self, vals):
    #     """Override write to handle Teams meeting updates"""
    #     result = super(CalendarEvent, self).write(vals)

    #     # Auto-update Teams meeting if event is modified
    #     for event in self:
    #         if (event.teams_meeting_id and
    #             any(field in vals for field in ['name', 'start', 'stop', 'description'])):
    #             try:
    #                 event.action_update_teams_meeting()
    #             except Exception as e:
    #                 _logger.error('Auto Teams meeting update failed: %s', str(e))

    #     return result

    # def unlink(self):
    #     """Override unlink to handle Teams meeting deletion"""
    #     # Delete Teams meetings before deleting events
    #     for event in self:
    #         if event.teams_meeting_id:
    #             try:
    #                 event.action_delete_teams_meeting()
    #             except Exception as e:
    #                 _logger.error('Auto Teams meeting deletion failed: %s', str(e))

    #     return super(CalendarEvent, self).unlink()

    def action_join_teams_meeting(self):
        """Open Teams meeting in new tab"""
        self.ensure_one()
        if not self.teams_join_url:
            raise UserError(_('No Teams join URL found for this event'))

        return {
            'type': 'ir.actions.act_url',
            'url': self.teams_join_url,
            'target': 'new',
        }
