from odoo import fields, models, api, _



class ProjectIssueCategory(models.Model):
    _name = 'project.issue.category'
    _description = 'Project Issue Category'

    name = fields.Char()
