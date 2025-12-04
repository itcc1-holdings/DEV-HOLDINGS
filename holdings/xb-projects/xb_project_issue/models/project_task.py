from odoo import api, fields, models, _
from odoo.addons.xb_base.exceptions import ValidationError


class Task(models.Model):
    _inherit = 'project.task'

    project_issue_id = fields.Many2one(
        'project.issue', string='Project Issue', check_company=True)
    use_issues = fields.Boolean(
        string='Allow Issues', related='project_id.use_issues')
    count_project_issues = fields.Integer(
        string='Count Issues', compute='_compute_count_project_issues')

    def action_show_project_issue(self):
        action = self.with_context(**{'active_id': False, 'active_ids': []}).env\
            .ref('xb_project_issue.project_issue_entry_act0').read()[0]
        action['context'] = {
            'create': True,
            'default_project_id': self.project_id and self.project_id.id or False,
            'default_task_id': self.id
        }
        action['domain'] = [('task_id', '=', self.id)]
        return action

    def _compute_count_project_issues(self):
        for record in self:
            record.count_project_issues = self.env['project.issue'].search_count(
                [('task_id', '=', record.id)])

    def unlink(self):
        for rec in self:
            check_ids = self.env['project.issue'].search(
                [('task_id', 'in', rec.ids)])
            if check_ids:
                raise ValidationError(_('You can not delete records which have issues - \'%s\'. Please delete or archive theme!' %
                                        (', '.join(check_ids.mapped('name')))), self.ref_help_code('xb_project_issue.helpcentral_check_input'))
        return super(Task, self).unlink()
