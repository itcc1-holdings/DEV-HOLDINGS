from odoo import fields, models, api, _

class ProjectTask(models.Model):
    _inherit = 'project.task'

    is_manage_with_gantt = fields.Boolean(
        related='project_id.is_manage_with_gantt', store=True)
    successor_linked_ids = fields.One2many('project.task.linked', 'from_id', string="Successors")