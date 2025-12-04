# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)
class MicrosoftCalendarTeam(models.Model):
    _name = 'microsoft.calendar.team'
    _description = 'Microsoft Calendar Team Integration'
    _rec_name = 'name'

    name = fields.Char(string='Integration Name', required=True)
    calendar_id = fields.Many2one('microsoft.calendar', string='Microsoft Calendar', required=True)
    teams_id = fields.Many2one('microsoft.teams', string='Microsoft Teams', required=True)
    
    # Integration settings
    auto_create_teams_meetings = fields.Boolean(string='Auto Create Teams Meetings', default=True)
    auto_update_teams_meetings = fields.Boolean(string='Auto Update Teams Meetings', default=True)
    auto_delete_teams_meetings = fields.Boolean(string='Auto Delete Teams Meetings', default=True)
    
    # Sync settings
    sync_direction = fields.Selection([
        ('calendar_to_teams', 'Calendar to Teams'),
        ('teams_to_calendar', 'Teams to Calendar'),
        ('bidirectional', 'Bidirectional')
    ], string='Sync Direction', default='calendar_to_teams')
    
    # Status fields
    is_active = fields.Boolean(string='Active', default=True)
    last_sync_date = fields.Datetime(string='Last Sync Date')
    sync_status = fields.Selection([
        ('pending', 'Pending'),
        ('syncing', 'Syncing'),
        ('success', 'Success'),
        ('error', 'Error')
    ], string='Sync Status', default='pending')
    sync_error = fields.Text(string='Sync Error')
    
    # Statistics
    total_events = fields.Integer(compute='_compute_statistics', string='Total Events')
    synced_events = fields.Integer(compute='_compute_statistics', string='Synced Events')
    failed_events = fields.Integer(compute='_compute_statistics', string='Failed Events')

    _sql_constraints = [
        ('unique_calendar_teams', 'UNIQUE(calendar_id, teams_id)', 
         'Calendar and Teams combination must be unique!')
    ]

    @api.depends('calendar_id', 'teams_id')
    def _compute_statistics(self):
        """Compute integration statistics"""
        for record in self:
            if record.calendar_id and record.teams_id:
                # Total events in calendar
                total_events = self.env['calendar.event'].search_count([
                    ('microsoft_calendar_id', '=', record.calendar_id.id)
                ])
                
                # Synced events (have Teams meeting)
                synced_events = self.env['calendar.event'].search_count([
                    ('microsoft_calendar_id', '=', record.calendar_id.id),
                    ('teams_id', '=', record.teams_id.id),
                    ('teams_meeting_id', '!=', False)
                ])
                
                # Failed events (have sync errors)
                failed_events = self.env['calendar.event'].search_count([
                    ('microsoft_calendar_id', '=', record.calendar_id.id),
                    ('teams_id', '=', record.teams_id.id),
                    ('teams_sync_status', '=', 'sync_error')
                ])
                
                record.total_events = total_events
                record.synced_events = synced_events
                record.failed_events = failed_events
            else:
                record.total_events = 0
                record.synced_events = 0
                record.failed_events = 0

    def action_sync_integration(self):
        """Sync calendar events with Teams meetings"""
        self.ensure_one()
        
        try:
            self.sync_status = 'syncing'
            
            # Get events from calendar
            events = self.env['calendar.event'].search([
                ('microsoft_calendar_id', '=', self.calendar_id.id),
                ('teams_id', '=', self.teams_id.id)
            ])
            
            synced_count = 0
            failed_count = 0
            
            for event in events:
                try:
                    if not event.teams_meeting_id and self.auto_create_teams_meetings:
                        # Create Teams meeting
                        event.action_create_teams_meeting()
                        synced_count += 1
                    elif event.teams_meeting_id and self.auto_update_teams_meetings:
                        # Update Teams meeting
                        event.action_update_teams_meeting()
                        synced_count += 1
                except Exception as e:
                    failed_count += 1
                    _logger.error('Failed to sync event %s: %s', event.name, str(e))
            
            self.sync_status = 'success'
            self.last_sync_date = fields.Datetime.now()
            self.sync_error = False
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Sync Complete'),
                    'message': _('Synced %s events, %s failed') % (synced_count, failed_count),
                    'type': 'success' if failed_count == 0 else 'warning',
                }
            }
            
        except Exception as e:
            self.sync_status = 'error'
            self.sync_error = str(e)
            raise UserError(_('Sync failed: %s') % str(e))

    def action_view_events(self):
        """View events for this integration"""
        self.ensure_one()
        return {
            'name': _('Events - %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'calendar.event',
            'view_mode': 'calendar,tree,form',
            'domain': [
                ('microsoft_calendar_id', '=', self.calendar_id.id),
                ('teams_id', '=', self.teams_id.id)
            ],
            'context': {
                'default_microsoft_calendar_id': self.calendar_id.id,
                'default_teams_id': self.teams_id.id,
            },
        }

    def action_create_teams_meeting_for_all(self):
        """Create Teams meetings for all events in this integration"""
        self.ensure_one()
        
        events = self.env['calendar.event'].search([
            ('microsoft_calendar_id', '=', self.calendar_id.id),
            ('teams_id', '=', self.teams_id.id),
            ('teams_meeting_id', '=', False)
        ])
        
        created_count = 0
        failed_count = 0
        
        for event in events:
            try:
                event.action_create_teams_meeting()
                created_count += 1
            except Exception as e:
                failed_count += 1
                _logger.error('Failed to create Teams meeting for event %s: %s', event.name, str(e))
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Teams Meetings Created'),
                'message': _('Created %s Teams meetings, %s failed') % (created_count, failed_count),
                'type': 'success' if failed_count == 0 else 'warning',
            }
        }

    @api.model
    def sync_all_integrations(self):
        """Sync all active integrations"""
        integrations = self.search([('is_active', '=', True)])
        
        for integration in integrations:
            try:
                integration.action_sync_integration()
            except Exception as e:
                _logger.error('Failed to sync integration %s: %s', integration.name, str(e))

    @api.model
    def create(self, vals):
        """Override create to validate integration"""
        # Check if calendar and teams belong to same user
        calendar = self.env['microsoft.calendar'].browse(vals.get('calendar_id'))
        teams = self.env['microsoft.teams'].browse(vals.get('teams_id'))
        
        if calendar.owner_id != teams.owner_id:
            raise UserError(_('Calendar and Teams must belong to the same user'))
        
        return super(MicrosoftCalendarTeam, self).create(vals)

    def write(self, vals):
        """Override write to validate integration changes"""
        for record in self:
            if 'calendar_id' in vals or 'teams_id' in vals:
                calendar_id = vals.get('calendar_id', record.calendar_id.id)
                teams_id = vals.get('teams_id', record.teams_id.id)
                
                calendar = self.env['microsoft.calendar'].browse(calendar_id)
                teams = self.env['microsoft.teams'].browse(teams_id)
                
                if calendar.owner_id != teams.owner_id:
                    raise UserError(_('Calendar and Teams must belong to the same user'))
        
        return super(MicrosoftCalendarTeam, self).write(vals)
