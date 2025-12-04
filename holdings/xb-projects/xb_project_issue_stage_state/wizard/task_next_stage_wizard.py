from odoo import api, fields, models, tools, _
from odoo.addons.xb_base.exceptions import ValidationError


class TaskNextStage(models.TransientModel):
    _inherit = 'task.next.stage'

    def _check_done_cancel_project_issue(self):
        for record in self.filtered(lambda l: l.task_id and l.new_stage_id and l.new_stage_id.state
                                    and l.new_stage_id.state in ['done', 'cancelled']):
            issue_ids = self.env['project.issue'].search(
                [('task_id', '=', record.task_id.id)])
            check_arr = issue_ids.mapped('stage_id.state')
            if check_arr and any(x not in ['done', 'cancelled'] for x in check_arr):
                raise ValidationError(_('Please check all issues which must be done or cancel!'), self.ref_help_code(
                    'xb_project_issue_stage_state.helpcentral_check_input'))

    def assign_to_next_stage(self):
        self._check_done_cancel_project_issue()
        return super(TaskNextStage, self).assign_to_next_stage()
