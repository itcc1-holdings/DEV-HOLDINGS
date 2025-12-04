from odoo import api, fields, models, _


class Project(models.Model):
    _inherit = "project.project"

    log_assignee = fields.Selection([
        ('supp', 'Supporters')
    ], string="Log assignee", default="supp")