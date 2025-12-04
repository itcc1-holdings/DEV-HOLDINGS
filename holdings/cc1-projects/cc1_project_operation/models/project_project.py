from odoo import fields, models, api, _

class ProjectProject(models.Model):
    _inherit = 'project.project'

    is_manage_with_gantt = fields.Boolean('Manage with Gantt?')