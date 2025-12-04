# -*- coding: utf-8 -*-
from odoo import models, fields, api, _

class ProjectTaskType(models.Model):
    _inherit = 'project.task.type'
    
    state = fields.Selection(selection=[
                ('draft', 'New'),
                ('open', 'In Progress'),
                ('pending', 'Pending'),
                ('review', 'Review'),
                ('done', 'Done'),
                ('cancelled', 'Cancelled'),
                ('exception', 'Exception')], string='State')

    attach_report = fields.Boolean(string="Attach Report")