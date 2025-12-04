from odoo import api, fields, models, tools, _
from odoo.addons.xb_base.exceptions import ValidationError

class ProjectIssue(models.Model):
    _inherit = 'project.issue'

    @api.constrains('stage_id')
    def _check_done_cancel_issue_solving_task(self):
        for record in self.filtered(lambda l: l.stage_id and l.stage_id.state and l.stage_id.state in ['done', 'cancelled'] and \
                                    l.task_ids):
            check_arr = record.mapped('task_ids.stage_id.state')
            if check_arr and any(x not in ['done', 'cancelled'] for x in check_arr):
                raise ValidationError(_('Please check all issue solving tasks which must be done, cancel!'), self.ref_help_code('xb_project_issue_stage_state.helpcentral_check_input'))

    def update_date_closed(self, stage):
        res = super(ProjectIssue, self).update_date_closed(stage)
        project_task_type_id = self.env['project.task.type'].browse(stage)
        if project_task_type_id and project_task_type_id.state and project_task_type_id.state in ['done', 'cancelled']:
            res.update({'date_closed': fields.Datetime.now()})
        else:
            res.update({'date_closed': False})
        return res