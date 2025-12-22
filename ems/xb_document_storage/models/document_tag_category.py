from odoo import fields, models, api, _


class DocumentTagCategory(models.Model):
    _inherit = 'document.tag.category'

    document_retention_period = fields.Float(readonly=False, string="Retention period(years)")