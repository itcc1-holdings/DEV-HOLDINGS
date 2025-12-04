# -*- coding: utf-8 -*-
from odoo import api, fields, models, _

class CalendarEvent(models.Model):
    _inherit = 'calendar.event'

    # Microsoft Calendar integration fields
    microsoft_calendar_id = fields.Many2one('microsoft.calendar', string='Microsoft Calendar')
    microsoft_event_id = fields.Char(string='Microsoft Event ID')
    microsoft_web_link = fields.Char(string='Microsoft Web Link')
    
    # Sync status
    microsoft_sync_status = fields.Selection([
        ('not_synced', 'Not Synced'),
        ('synced', 'Synced'),
        ('sync_error', 'Sync Error')
    ], string='Microsoft Sync Status', default='not_synced', compute='_compute_microsoft_sync_status', store=True)
    
    microsoft_last_sync = fields.Datetime(string='Last Microsoft Sync')
    microsoft_sync_error = fields.Text(string='Microsoft Sync Error')
    
    @api.depends('microsoft_event_id', 'microsoft_sync_error')
    def _compute_microsoft_sync_status(self):
        """Compute Microsoft sync status based on event ID and errors"""
        for record in self:
            if record.microsoft_event_id:
                record.microsoft_sync_status = 'synced'
            elif record.microsoft_sync_error:
                record.microsoft_sync_status = 'sync_error'
            else:
                record.microsoft_sync_status = 'not_synced'
    
    @api.model
    def create(self, vals):
        event = super().create(vals)
        if not event.microsoft_calendar_id and event.user_id:
            primary_calendar = self.env['microsoft.calendar'].search([
                ('owner_id', '=', event.user_id.id),
                ('is_primary', '=', True)
            ], limit=1)
            
            if primary_calendar:
                event.microsoft_calendar_id = primary_calendar.id
        
        """Override create để cập nhật total_events khi tạo event mới"""
        
        
        # Cập nhật total_events cho user config nếu có
        if event.user_id:
            user_configs = self.env['microsoft.user.config'].search([
                ('user_id', '=', event.user_id.id),
                ('sync_calendar', '=', True)
            ])
            for config in user_configs:
                config._update_total_events_count()
        
        return event

    def write(self, vals):
        
        """Override write để cập nhật total_events khi thay đổi event"""
        result = super().write(vals)
        
        # Cập nhật total_events nếu user_id thay đổi
        if 'user_id' in vals:
            # Cập nhật cho user cũ (nếu có)
            for record in self:
                if record.user_id and record.user_id.id != vals['user_id']:
                    old_user_configs = self.env['microsoft.user.config'].search([
                        ('user_id', '=', record.user_id.id),
                        ('sync_calendar', '=', True)
                    ])
                    for config in old_user_configs:
                        config._update_total_events_count()
            
            # Cập nhật cho user mới
            new_user_id = vals['user_id']
            if new_user_id:
                new_user_configs = self.env['microsoft.user.config'].search([
                    ('user_id', '=', new_user_id),
                    ('sync_calendar', '=', True)
                ])
                for config in new_user_configs:
                    config._update_total_events_count()
        
        return result

    def unlink(self):
        user_ids = set()
        for ev in self:
            if ev.user_id:
                user_ids.add(ev.user_id.id)

        res = super().unlink()

        # Cập nhật total_events cho các user bị ảnh hưởng
        for user_id in user_ids:
            configs = self.env['microsoft.user.config'].search([
                ('user_id', '=', user_id),
                ('sync_calendar', '=', True),
            ])
            for cfg in configs:
                cfg._update_total_events_count()

        return res