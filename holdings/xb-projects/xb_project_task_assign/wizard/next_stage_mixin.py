from odoo import api, fields, models, tools, _
import json


class NextStageMixin(models.TransientModel):
    _name = "next.stage.mixin"
    _description = "Next Stage Mixin"

    project_id = fields.Many2one(
        'project.project', string="Project", compute="_compute_field", store=False)
    stage_id = fields.Many2one(
        'project.task.type', string="Stage", compute="_compute_field", store=False)
    user_id = fields.Many2one(
        'res.users', string="Assignee", compute="_compute_field", store=False)

    new_stage_id = fields.Many2one('project.task.type', string="Move to")
    new_user_id = fields.Many2one('res.users', string="Assign to")

    next_stage_domain = fields.Char(
        compute="_compute_next_stage_domain", readonly=True, store=False)
    date_finished = fields.Datetime(string='Done Date')

    def _compute_field(self):
        self.ensure_one()
        self.project_id = False
        self.stage_id = False
        self.user_id = False

    def _compute_next_stage_domain(self):
        for rec in self:
            rec.next_stage_domain = json.dumps([('id', '!=', rec.stage_id.id)])

    def assign_to_next_stage(self):
        self.ensure_one()
        return {
            'actions': [
                {'type': 'ir.actions.act_window_close'},
                {'type': 'ir.actions.act_view_reload'}
            ]
        }

    @api.onchange('date_finished')
    def _onchange_checkdate_finished(self):
        pass
