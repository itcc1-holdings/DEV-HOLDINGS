from odoo import fields, models, api, _, Command


class DocumentDocument(models.Model):
    _inherit = 'document.document'

    office_documentary_id = fields.Many2one('office.documentary')
    document_type = fields.Many2one('office.documentary.type')
    number_of_copy = fields.Integer()
    summary = fields.Char()
    number_of_page = fields.Integer()

    def open_resource_record(self):
        action = super().open_resource_record()
        if self.res_model == 'office.documentary':
            action['flags'] = {'mode': 'readonly'}
            action['context'] = {'create': False, 'edit': False, 'delete': False}
        return action
