from odoo import api, fields, models, _
import json

class TaskTemplateMixin(models.AbstractModel):
    _inherit = 'project.task.template.mixin'

    team_id = fields.Many2one('project.task.team', string='Team')
    domain_assigned_to = fields.Char(string='Domain Assigned To', compute='_compute_domain_assigned_to')

    @api.depends('team_id.member_ids')
    def _compute_domain_assigned_to(self):
        for record in self:
            if record.team_id:
                if record.team_id.member_ids:
                    record.domain_assigned_to = json.dumps([('id', 'in', record.team_id.member_ids.ids)])
                else:
                    record.domain_assigned_to = json.dumps([('id', '=', False)])
            else:
                record.domain_assigned_to = json.dumps([])

    @api.onchange('team_id')
    def onchange_team_id(self):
        self.user_id = False