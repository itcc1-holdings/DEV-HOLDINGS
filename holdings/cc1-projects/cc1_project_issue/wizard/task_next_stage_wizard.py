from odoo import api, fields, models, tools, _


class TaskNextStage(models.TransientModel):
    _inherit = "task.next.stage"

    def assign_to_next_stage(self):
        self.ensure_one()
        result = super(TaskNextStage, self).assign_to_next_stage()
        # auto move to done if all all subtask done
        if self.new_stage_id.is_closed and self.new_stage_id.state == 'done':
            self.task_id._check_and_auto_done_parent_task()
        return result

