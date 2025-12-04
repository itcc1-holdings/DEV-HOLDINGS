# -*- coding: utf-8 -*-
from odoo import api, fields, models, _

class MicrosoftCalendar(models.Model):
    _name = 'microsoft.calendar'
    _description = 'Microsoft Calendar'
    _rec_name = 'name'

    name = fields.Char(string='Calendar Name', required=True)
    microsoft_id = fields.Char(string='Microsoft Calendar ID', required=False, index=True)
    owner_id = fields.Many2one('res.users', string='Owner', required=True, ondelete='cascade')
    is_primary = fields.Boolean(string='Is Primary Calendar', default=False)
    color = fields.Char(string='Color', default='#1f497d')
    can_share = fields.Boolean(string='Can Share', default=True)
    can_view_private_items = fields.Boolean(string='Can View Private Items', default=False)
    can_edit = fields.Boolean(string='Can Edit', default=True)
    
    # Sync fields
    last_sync_date = fields.Datetime(string='Last Sync Date')
    event_count = fields.Integer(compute='_compute_event_count', string='Event Count')
    sync_status = fields.Selection([
        ('pending', 'Pending'),
        ('syncing', 'Syncing'),
        ('success', 'Success'),
        ('error', 'Error')
    ], string='Sync Status', default='pending')
    sync_error = fields.Text(string='Sync Error')

    @api.depends('microsoft_id')
    def _compute_event_count(self):
        """Compute the number of events in this calendar"""
        for record in self:
            record.event_count = self.env['calendar.event'].search_count([
                ('microsoft_calendar_id', '=', record.id)
            ])

    def action_view_events(self):
        """Open the list of events for this calendar"""
        self.ensure_one()
        return {
            'name': _('Events - %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'calendar.event',
            'view_mode': 'calendar,tree,form',
            'domain': [('microsoft_calendar_id', '=', self.id)],
            'context': {
                'default_microsoft_calendar_id': self.id,
                'search_default_microsoft_calendar_id': self.id,
            },
        }

    _sql_constraints = [
        ('unique_microsoft_id', 'UNIQUE(microsoft_id)', 
         'Microsoft Calendar ID must be unique!')
    ]
    @api.model
    def create(self, vals):
        rec = super().create(vals)
        if rec.owner_id:
            configs = self.env['microsoft.user.config'].search([
                ('user_id', '=', rec.owner_id.id),
                ('sync_calendar', '=', True),
            ])
            for cfg in configs:
                cfg._update_total_calendars_count()
        return rec

    def write(self, vals):
        owners_before = {r.id: r.owner_id.id for r in self}
        res = super().write(vals)
        affected_user_ids = set()

        if 'owner_id' in vals:
            for rec in self:
                old_uid = owners_before.get(rec.id)
                if old_uid:
                    affected_user_ids.add(old_uid)
                if rec.owner_id:
                    affected_user_ids.add(rec.owner_id.id)
        else:
            affected_user_ids.update([rec.owner_id.id for rec in self if rec.owner_id])

        for uid in affected_user_ids:
            configs = self.env['microsoft.user.config'].search([
                ('user_id', '=', uid),
                ('sync_calendar', '=', True),
            ])
            for cfg in configs:
                cfg._update_total_calendars_count()
        return res

    def unlink(self):
        user_ids = [rec.owner_id.id for rec in self if rec.owner_id]
        res = super().unlink()
        for uid in set(user_ids):
            configs = self.env['microsoft.user.config'].search([
                ('user_id', '=', uid),
                ('sync_calendar', '=', True),
            ])
            for cfg in configs:
                cfg._update_total_calendars_count()
        return res
