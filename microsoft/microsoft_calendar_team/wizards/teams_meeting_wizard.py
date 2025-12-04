# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import UserError

class TeamsMeetingWizard(models.TransientModel):
    _name = 'teams.meeting.wizard'
    _description = 'Teams Meeting Wizard'

    name = fields.Char(string='Meeting Name', required=True)
    start_date = fields.Datetime(string='Start Date', required=True)
    stop_date = fields.Datetime(string='End Date', required=True)
    description = fields.Text(string='Description')
    
    teams_id = fields.Many2one('microsoft.teams', string='Microsoft Teams', required=True)
    calendar_id = fields.Many2one('microsoft.calendar', string='Microsoft Calendar')
    
    partner_ids = fields.Many2many('res.partner', string='Attendees')
    
    is_teams_meeting = fields.Boolean(string='Create Teams Meeting', default=True)
    auto_sync = fields.Boolean(string='Auto Sync', default=True)

    @api.model
    def default_get(self, fields_list):
        """Set default values"""
        res = super(TeamsMeetingWizard, self).default_get(fields_list)
        
        # Get context values
        if self.env.context.get('default_teams_id'):
            res['teams_id'] = self.env.context.get('default_teams_id')
        
        if self.env.context.get('default_calendar_id'):
            res['calendar_id'] = self.env.context.get('default_calendar_id')
        
        if self.env.context.get('default_name'):
            res['name'] = self.env.context.get('default_name')
        
        if self.env.context.get('default_start_date'):
            res['start_date'] = self.env.context.get('default_start_date')
        
        if self.env.context.get('default_stop_date'):
            res['stop_date'] = self.env.context.get('default_stop_date')
        
        return res

    @api.onchange('teams_id')
    def _onchange_teams_id(self):
        """Update calendar when teams changes"""
        if self.teams_id and self.teams_id.calendar_id:
            self.calendar_id = self.teams_id.calendar_id

    def action_create_meeting(self):
        """Create calendar event and optionally Teams meeting"""
        self.ensure_one()
        
        # Create calendar event
        event_vals = {
            'name': self.name,
            'start': self.start_date,
            'stop': self.stop_date,
            'description': self.description,
            'partner_ids': [(6, 0, self.partner_ids.ids)],
            'teams_id': self.teams_id.id,
            'is_teams_meeting': self.is_teams_meeting,
        }
        
        if self.calendar_id:
            event_vals['microsoft_calendar_id'] = self.calendar_id.id
        
        event = self.env['calendar.event'].create(event_vals)
        
        # Create Teams meeting if requested
        if self.is_teams_meeting and self.teams_id:
            try:
                event.action_create_teams_meeting()
                message = _('Calendar event and Teams meeting created successfully!')
            except Exception as e:
                message = _('Calendar event created but Teams meeting failed: %s') % str(e)
        else:
            message = _('Calendar event created successfully!')
        
        # Return action to view the created event
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'calendar.event',
            'res_id': event.id,
            'view_mode': 'form',
            'target': 'current',
            'context': {'default_id': event.id},
        }

    def action_create_multiple_meetings(self):
        """Create multiple meetings based on wizard data"""
        self.ensure_one()
        
        # This could be extended to create recurring meetings
        # For now, just create a single meeting
        return self.action_create_meeting()
