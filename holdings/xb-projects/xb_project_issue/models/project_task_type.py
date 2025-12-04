from odoo import models, fields

class ProjectStage(models.Model):
    _inherit = ['project.task.type']
    
    mail_template_id = fields.Many2one(domain=['|', ('model', '=', 'project.task'), ('model', '=', 'project.issue')])