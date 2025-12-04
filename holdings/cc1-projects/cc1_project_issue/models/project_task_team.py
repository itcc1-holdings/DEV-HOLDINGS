from odoo import fields, models, api, _


class ProjectTaskTeam(models.Model):
    _inherit = 'project.task.team'

    code = fields.Char()