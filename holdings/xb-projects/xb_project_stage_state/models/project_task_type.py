# -*- encoding: utf-8 -*-

from odoo import api, fields, models, tools, _

class ProjectTaskType(models.Model):
    _inherit = 'project.task.type'
    
    @api.model
    def _get_states(self):
        return [('draft', 'New'),
                ('open', 'In Progress'),
                ('pending', 'Pending'),
                ('done', 'Done'),
                ('cancelled', 'Cancelled'),
                ('exception', 'Exception')]

    state = fields.Selection(_get_states, string='State')

    