from odoo import fields, models, api, _

# https://www.mpxj.org/apidocs/org/mpxj/RelationType.html
# bryntum gantt
RELATION_TYPES = [
    'start_start',
    'start_finish',
    'finish_start',
    'finish_finish',
]
DISPLAY_RELATION_TYPES = [
    ('start_start', _('Start to Start')),
    ('start_finish', _('Start to Finish')),
    ('finish_start', _('Finish to Start')),
    ('finish_finish', _('Finish to Finish')),
]

class ProjectTaskLinked(models.Model):
    _inherit = 'project.task.linked'

    linked_type = fields.Selection(DISPLAY_RELATION_TYPES, string="Linked Type", compute='_compute_linked_type', inverse="_inverse_linked_type")

    @api.depends('type')
    def _compute_linked_type(self):
        for record in self:
            index = record.type if record.type <= len(RELATION_TYPES) - 1 else 2
            record.linked_type = RELATION_TYPES[index]

    def _inverse_linked_type(self):
        for record in self:
            record.type = RELATION_TYPES.index(record.linked_type)