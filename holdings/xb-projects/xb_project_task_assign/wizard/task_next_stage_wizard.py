from odoo import api, fields, models, tools, _


class TaskNextStage(models.TransientModel):
    _name = "task.next.stage"
    _inherit = ["next.stage.mixin"]
    _description = "Task Next Stage"

    task_id = fields.Many2one('project.task', string="Task")
    members = fields.Many2many('res.users', compute="_compute_task_member")

    @api.depends('task_id')
    def _compute_task_member(self):
        has_assign_group = self.user_has_groups('xb_project_task_assign.group_project_next_assign_to')
        for rec in self:
            rec.members = False if not rec.task_id or not has_assign_group else self.task_id.members

    @api.depends('task_id')
    def _compute_field(self):
        self.ensure_one()
        if self.task_id:
            self.project_id = self.task_id.project_id.id
            self.stage_id = self.task_id.stage_id.id
            self.user_id = self.task_id.user_ids and self.task_id.user_ids[0].id or False
        else:
            super(TaskNextStage, self)._compute_field()

    def get_field_change_user(self):
        field_change = {}
        field_change['user_ids'] = [(4, self.new_user_id.id)]
        if self.project_id.log_assignee == 'supp' and self.user_id.partner_id:
            if hasattr(self, 'supporter_id'):
                field_change['supporter_id'] = self.user_id.partner_id.id
            else:
                field_change['supporter_ids'] = [
                    (4, self.user_id.partner_id.id)]
        return field_change

    def assign_to_next_stage(self):
        self.ensure_one()
        field_change = {
            'stage_id': self.new_stage_id.id
        }
        if self.new_user_id and self.user_id.id != self.new_user_id.id:
            field_change.update(self.get_field_change_user())
        self.sudo().task_id.write(field_change)
        return super(TaskNextStage, self.sudo(False)).assign_to_next_stage()
