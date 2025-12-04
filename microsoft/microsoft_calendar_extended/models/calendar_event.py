# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import AccessError

class CalendarEvent(models.Model):
    _inherit = 'calendar.event'

    microsoft_calendar_id = fields.Many2one('microsoft.calendar', string='Microsoft Calendar')
    is_primary_calendar = fields.Boolean(related='microsoft_calendar_id.is_primary', string='Is Primary Calendar', store=True)
    is_readonly = fields.Boolean(compute='_compute_is_readonly', string='Is Read Only', help='Events from non-primary calendars are read-only')
    
    @api.depends('microsoft_calendar_id', 'is_primary_calendar')
    def _compute_is_readonly(self):
        """Compute if event is read-only based on calendar type"""
        for record in self:
            record.is_readonly = record.microsoft_calendar_id and not record.is_primary_calendar
    
    @api.model
    def check_access_rights(self, operation, raise_exception=True):
        """Override to check calendar permissions"""
        result = super().check_access_rights(operation, raise_exception=False)
        
        if not result and self.microsoft_calendar_id:
            # Check calendar permissions
            permission_obj = self.env['calendar.permissions']
            has_permission = permission_obj.check_calendar_permission(
                self.microsoft_calendar_id.id,
                self.env.user.id,
                'write' if operation in ['write', 'create', 'unlink'] else 'read'
            )
            
            if has_permission:
                result = True
            elif raise_exception:
                raise AccessError(_("You don't have permission to %s this calendar event.") % operation)
        
        return result

    def _check_primary_calendar_edit(self, operation):
        """Check if event can be edited based on primary calendar status"""
        # Removed restriction - allow editing all events
        pass

    @api.model
    def create(self, vals):
        """Override create to set calendar permissions"""
        if 'microsoft_calendar_id' in vals:
            calendar_id = vals['microsoft_calendar_id']
            permission_obj = self.env['calendar.permissions']
            
            if not permission_obj.check_calendar_permission(calendar_id, self.env.user.id, 'write'):
                raise AccessError(_("You don't have write permission for this calendar."))
        
        return super().create(vals)

    def write(self, vals):
        """Override write to check calendar permissions"""
        for record in self:
            if record.microsoft_calendar_id:
                permission_obj = self.env['calendar.permissions']
                if not permission_obj.check_calendar_permission(
                    record.microsoft_calendar_id.id, 
                    self.env.user.id, 
                    'write'
                ):
                    raise AccessError(_("You don't have write permission for this calendar."))
        
        return super().write(vals)

    def unlink(self):
        """Override unlink to check calendar permissions"""
        for record in self:
            if record.microsoft_calendar_id:
                permission_obj = self.env['calendar.permissions']
                if not permission_obj.check_calendar_permission(
                    record.microsoft_calendar_id.id, 
                    self.env.user.id, 
                    'write'
                ):
                    raise AccessError(_("You don't have write permission for this calendar."))
        
        return super().unlink() 