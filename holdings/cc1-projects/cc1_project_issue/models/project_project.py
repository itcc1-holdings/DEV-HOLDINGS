from odoo import api, fields, models, tools, _

class ProjectProject(models.Model):
    _inherit = 'project.project'

    issue_sequence_rule_id = fields.Many2one('ir.sequence', string="Issue Sequence Rule", copy=False, default=lambda self: self.env.ref('cc1_project_issue.sequence_project_issue_default_number', raise_if_not_found=False))