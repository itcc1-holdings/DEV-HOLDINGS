from odoo import api, fields, models, tools, _
import json


class TaskNextStage(models.TransientModel):
    _inherit = "task.next.stage"

    new_stage_state = fields.Selection(
        related='new_stage_id.state', string='New State')

    @api.depends('task_id')
    def _compute_next_stage_domain(self):
        for rec in self:
            if not rec.task_id.check_current_user():
                rec.next_stage_domain = json.dumps([
                    ('project_ids', '=', rec.project_id.id),
                    ('id', '!=', rec.stage_id.id),
                    ('state', 'not in', ['done', 'cancelled'])
                ])
            else:
                rec.next_stage_domain = json.dumps([
                    ('project_ids', '=', rec.project_id.id),
                    ('id', '!=', rec.stage_id.id)
                ])

    @api.model
    def default_get(self, default_fields):
        res = super(TaskNextStage, self).default_get(default_fields)
        task = False
        if self._context.get('active_model', False) == 'project.task' and self._context.get('active_id', False):
            task = self._context.get('active_id')
        elif self._context.get('default_task_id', False):
            task = self._context.get('default_task_id')
        if task:
            task_id = self.env['project.task'].browse(task)
            if task_id and task_id.date_finished:
                res.update({'date_finished': task_id.date_finished})
        return res

    def assign_to_next_stage(self):
        self.ensure_one()
        self.sudo().task_id.write({
            'date_finished': self.date_finished
        })
        return super(TaskNextStage, self.sudo(False)).assign_to_next_stage()

    @api.onchange('date_finished')
    def _onchange_checkdate_finished(self):
        super(TaskNextStage, self)._onchange_checkdate_finished()
        current = fields.Datetime.now()
        if self.date_finished and self.date_finished > current:
            date_finished = False
            if self.task_id and self.task_id.date_finished:
                date_finished = self.task_id.date_finished
            self.date_finished = date_finished
            return {
                'warning': {
                    'title': _('Warning'),
                    'message': _('The done date must be the past. We will reset old data')
                }
            }
