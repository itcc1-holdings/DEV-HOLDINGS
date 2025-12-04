from odoo import models, fields, api

class MailActivity(models.Model):
    _inherit = 'mail.activity'

    res_action_id = fields.Many2one('ir.actions.act_window', string='Action', compute='_compute_res_action', store=True)

    @api.depends('res_model', 'res_id')
    def _compute_res_action(self):
        for activity in self:
            if activity.res_model and activity.res_id and activity.res_model in self.env:
                activity.res_action_id = self.env[activity.res_model].browse(activity.res_id)._systray_activity_action()


    @api.model
    def get_activity_data(self, res_model, domain, limit=None, offset=0, fetch_done=False):
        """
        Add create_date to activity_types to avoid user hidden newly created activity types
        """
        data = super().get_activity_data(res_model, domain, limit, offset, fetch_done)
        act_type_ids = [type['id'] for type in data['activity_types']]
        act_types = {type.id: type.create_date for type in self.env['mail.activity.type'].browse(act_type_ids)}
        for act_type in data['activity_types']:
            act_type['create_date'] = act_types[act_type['id']]
        return data
