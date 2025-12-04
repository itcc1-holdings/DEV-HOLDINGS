from odoo import fields, models, api, _


class DocumentTag(models.Model):
    _inherit = 'document.tag'

    document_retention_period = fields.Float(readonly=False, string="Retention period(years)")

    @api.onchange('category_ids')
    def _onchange_tag_category_ids(self):
        if self.category_ids and self.category_ids.mapped('document_retention_period'):
            category_storage_limit = max(self.category_ids.mapped('document_retention_period'))
            if category_storage_limit > self.document_retention_period:
                self.document_retention_period = category_storage_limit
