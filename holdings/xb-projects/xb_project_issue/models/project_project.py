from odoo import api, fields, models, _
import ast

class Project(models.Model):
    _inherit = 'project.project'

    issue_count = fields.Integer(
        compute='_compute_issue_count', string='Issues')
    issue_ids = fields.One2many('project.issue', 'project_id', string='Issues', domain=[
                                '|', ('stage_id.fold', '=', False), ('stage_id', '=', False)], check_company=True)
    label_issues = fields.Char(
        string='Use Issues as', help='Customize the issues label, for example to call them cases.', default='Issues')
    use_issues = fields.Boolean(
        string='Allow Issues', help="Check this box to manage customer activities through this project")
    issue_needaction_count = fields.Integer(
        compute='_compute_issue_needaction_count', string='Issues')

    def _compute_issue_count(self):
        for project_id in self:
            project_id.issue_count = self.env['project.issue'].search_count([('project_id', '=', project_id.id),
                                                                            '|',
                                                                             ('stage_id.fold',
                                                                              '=', False),
                                                                             ('stage_id', '=', False)])

    def _compute_issue_needaction_count(self):
        issue_data = self.env['project.issue'].read_group([('project_id', 'in', self.ids), ('message_needaction', '=', True)],
                                                          ['project_id'],
                                                          ['project_id'])
        result = dict((data['project_id'][0], data['project_id_count'])
                      for data in issue_data)
        for project_id in self:
            project_id.issue_needaction_count = int(
                result.get(project_id.id, 0))

    def write(self, vals):
        res = super(Project, self).write(vals)
        if vals and 'active' in vals:
            issue_ids = self.with_context(
                active_test=False).mapped('issue_ids')
            issue_ids.write({'active': vals['active']})
        return res


    def action_view_issues(self):
        action = self.env['ir.actions.act_window'].with_context({'active_id': self.id})._for_xml_id('xb_project_issue.act_project_project_2_project_issue_all')
        action['display_name'] = _("%(name)s", name=self.name)
        context = action['context'].replace('active_id', str(self.id))
        context = ast.literal_eval(context)
        context.update({
            'create': self.active,
            'active_test': self.active
            })
        action['context'] = context
        return action

    def action_kanban_view_records(self):
        if self.use_issues:
            return self.action_view_issues()
        return self.action_view_tasks()
