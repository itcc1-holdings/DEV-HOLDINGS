from odoo import api, fields, models, tools, _
import json


class IssueNextStage(models.TransientModel):
    _name = "issue.next.stage"
    _inherit = ["next.stage.mixin"]
    _description = "Issue Next Stage"

    issue_id = fields.Many2one('project.issue', string="Issue")
    task_id = fields.Many2one(
        'project.task', related="issue_id.task_id", string="Task")
    new_stage_state = fields.Selection(
        related='new_stage_id.state', string='New State')

    @api.depends('issue_id')
    def _compute_field(self):
        self.ensure_one()
        if self.issue_id:
            self.project_id = self.issue_id.project_id.id
            self.stage_id = self.issue_id.stage_id.id
            self.user_id = self.issue_id.user_id.id
        else:
            super(IssueNextStage, self)._compute_field()

    def assign_to_next_stage(self):
        changes = {
            'stage_id': self.new_stage_id.id,
            'date_closed': self.date_finished
        }
        self.sudo().issue_id.write(changes)
        return super(IssueNextStage, self.sudo(False)).assign_to_next_stage()

    @api.depends('issue_id')
    def _compute_next_stage_domain(self):
        for rec in self:
            if self.env.user.id in (rec.issue_id.creator_id.user_ids.ids + rec.issue_id.create_uid.ids):
                rec.next_stage_domain = json.dumps([
                    ('project_ids', '=', rec.project_id.id),
                    ('id', '!=', rec.stage_id.id)
                ])
            else:
                rec.next_stage_domain = json.dumps([
                    ('project_ids', '=', rec.project_id.id),
                    ('id', '!=', rec.stage_id.id),
                    ('state', 'not in', ['done', 'cancelled'])
                ])

    @api.model
    def default_get(self, default_fields):
        res = super(IssueNextStage, self).default_get(default_fields)
        issue = False
        if self._context.get('active_model', False) == 'project.issue' and self._context.get('active_id', False):
            issue = self._context.get('active_id')
        elif self._context.get('default_issue_id', False):
            issue = self._context.get('default_issue_id')
        if issue:
            issue_id = self.env['project.issue'].browse(issue)
            if issue_id and issue_id.date_closed:
                res.update({'date_finished': issue_id.date_closed})
        return res

    @api.onchange('date_finished')
    def _onchange_checkdate_finished(self):
        super(IssueNextStage, self)._onchange_checkdate_finished()
        current = fields.Datetime.now()
        if self.date_finished and self.date_finished > current:
            date_finished = False
            if self.issue_id and self.issue_id.date_closed:
                date_finished = self.issue_id.date_closed
            self.date_finished = date_finished
            return {
                'warning': {'title': _('Warning'), 'message': _('The done date must be the past'), },
            }
