from odoo import api, fields, models, _

class TaskTemplate(models.Model):
    _inherit = 'project.task.template'

    report_to_ids = fields.Many2many('res.partner',
                                    'project_task_template_report_to_partner_rel',
                                    'template_id',
                                    'partner_id',
                                    string='Report To')