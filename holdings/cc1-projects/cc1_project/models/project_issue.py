# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.addons.xb_base.exceptions import ValidationError

class ProjectIssue(models.Model):
    _inherit = 'project.issue'
    
    date_open = fields.Datetime(string='Assigned Date', readonly=False, index=True, default=fields.Datetime.now())
    user_id = fields.Many2one('res.users', string="Receiver")
    solver_ids = fields.Many2many('res.users', string="Solvers")
    creator_id = fields.Many2one('res.partner', string='Raised by', default=lambda o: o.env.user.partner_id.id, check_company=True)

    stage_id = fields.Many2one('project.task.type', readonly=True)
    can_see_next_stage = fields.Boolean('Can see next stage', compute="_compute_can_see_next_stage")
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.user.company_id.id)
    display_solving = fields.Char('Done / Total', compute="_compute_solving_issue")

    attachment_ids = fields.Many2many('ir.attachment', string="Attachments", compute="_compute_attachment_ids")
    other_attachment_ids = fields.Many2many('ir.attachment', string="Orther Attachments", compute="_compute_attachment_ids")

    def _compute_attachment_ids(self):
        for issue in self:
            attachments = self.env['ir.attachment'].search([('res_id', '=', issue.id), ('res_model', '=', 'project.issue')]).ids
            message_attachment_ids = issue.mapped('message_ids.attachment_ids').ids
            issue.attachment_ids = list(set(attachments) - set(message_attachment_ids))
            issue.other_attachment_ids = issue.mapped('message_ids.attachment_ids').ids   

    def _compute_solving_issue(self):
        for record in self:
            done = len(record.task_ids.filtered(lambda o: o.stage_id and o.stage_id.state == 'done'))
            total = len(record.task_ids)
            record.display_solving = '%d/%d' % (done, total)

    @api.onchange('task_id')
    def _onchange_task_id(self):
        self.user_id = self.task_id.creator_id.user_ids and self.task_id.creator_id.user_ids[0].id
        
    @api.depends('user_id', 'solver_ids', 'create_uid', 'creator_id')
    def _compute_can_see_next_stage(self):
        for record in self:
            if self.env.user.id in (record.user_id.ids + record.solver_ids.ids + record.create_uid.ids + record.creator_id.user_id.ids):
                record.can_see_next_stage = True
            else:
                record.can_see_next_stage = False

    @api.constrains('stage_id')
    def _check_task_stage_id(self):
        for record in self:
            if record.stage_id and record.stage_id.state == 'review':
                tasks = record.task_ids.filtered(lambda o: not (o.stage_id and o.stage_id.state in ['review', 'done', 'cancelled']))
                if len(tasks):
                    raise ValidationError(_('Need to move task solving issue to Review, Completed or Cancel status'))
               
            elif record.stage_id and record.stage_id.state == 'done':
                tasks = record.task_ids.filtered(lambda o: not (o.stage_id and o.stage_id.state in ['done', 'cancelled']))
                if len(tasks):
                    raise ValidationError(_('Need to move task solving issue to Completed or Cancel status'))
    
    def action_show_issue_solving_task(self):
        action = super(ProjectIssue, self).action_show_issue_solving_task()
        action['context'].update({
            'create': True
        })
        return action

    def set_next_stage_id(self):
        if self.env.user.id in (self.user_id.ids + self.solver_ids.ids):
            return self.env['project.task.type'].search_read([
                ('project_ids', '=', self.project_id.id),
                ('state', 'not in', ['done', 'cancelled']),
            ], ['id', 'name'], order="sequence asc")
        else:
            return super(ProjectIssue, self).set_next_stage_id()

    

