# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class CalendarPermissions(models.Model):
    _name = 'calendar.permissions'
    _description = 'Calendar Permissions'
    _rec_name = 'display_name'

    calendar_id = fields.Many2one('microsoft.calendar', string='Calendar', required=True, ondelete='cascade')
    user_id = fields.Many2one('res.users', string='User', required=False, ondelete='cascade')
    permission_type = fields.Selection([
        ('none', 'None'),
        ('freeBusyRead', 'Free/Busy Read'),
        ('limitedRead', 'Limited Read'),
        ('read', 'Read'),
        ('write', 'Write'),
        ('delegateWithoutPrivateEventAccess', 'Delegate Without Private Event Access'),
        ('delegateWithPrivateEventAccess', 'Delegate With Private Event Access'),
        ('custom', 'Custom')
    ], string='Permission', required=True, default='read')
    
    # Lưu thông tin external nếu không tìm thấy user Odoo
    external_user_name = fields.Char(string='External User Name')
    external_user_email = fields.Char(string='External User Email')
    # Microsoft specific fields
    microsoft_permission_id = fields.Char(string='Microsoft Permission ID', index=True)
    microsoft_role = fields.Char(string='Microsoft Role')
    is_synced_from_microsoft = fields.Boolean(string='Synced from Microsoft', default=False)
    
    display_name = fields.Char(string='Display Name', compute='_compute_display_name', store=True)
    
    _sql_constraints = [
        ('unique_calendar_user', 'UNIQUE(calendar_id, user_id)', 
         'A user can only have one permission per calendar!')
    ]

    @api.depends('calendar_id', 'user_id', 'permission_type')
    def _compute_display_name(self):
        for record in self:
            if record.calendar_id and record.user_id:
                sync_status = " (Synced)" if record.is_synced_from_microsoft else " (Manual)"
                record.display_name = f"{record.calendar_id.name} - {record.user_id.name} ({record.permission_type}){sync_status}"
            else:
                record.display_name = "New Permission"

    @api.model
    def check_calendar_permission(self, calendar_id, user_id, permission_type='read'):
        """Check if user has specific permission for calendar"""
        # Check if user is the owner
        calendar = self.env['microsoft.calendar'].browse(calendar_id)
        if calendar.owner_id.id == user_id:
            return True
            
        permission = self.search([
            ('calendar_id', '=', calendar_id),
            ('user_id', '=', user_id)
        ], limit=1)
        
        if not permission:
            return False
            
        # Quy tắc: các quyền write/read đều được phép đọc, chỉ write mới được phép ghi
        if permission_type == 'read':
            return permission.permission_type in [
                'read', 'write', 'limitedRead', 'freeBusyRead', 'delegateWithoutPrivateEventAccess', 'delegateWithPrivateEventAccess', 'custom'
            ]
        elif permission_type == 'write':
            return permission.permission_type in [
                'write', 'delegateWithoutPrivateEventAccess', 'delegateWithPrivateEventAccess', 'custom'
            ]
        
        return False

    def write(self, vals):
        """Override write to handle Microsoft sync"""
        result = super().write(vals)
        
        # If permission is manually updated, mark as not synced from Microsoft
        if 'permission_type' in vals and not vals.get('is_synced_from_microsoft'):
            self.write({'is_synced_from_microsoft': False})
            
        return result

    @api.model
    def create(self, vals):
        """Override create to handle Microsoft sync"""
        if 'is_synced_from_microsoft' not in vals:
            vals['is_synced_from_microsoft'] = False
            
        return super().create(vals) 