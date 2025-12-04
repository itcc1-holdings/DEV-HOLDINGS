from odoo import fields, models, api, _


class DocumentTag(models.Model):
    _inherit = 'document.tag'
    _description = 'Document Tag'

    sequence = fields.Integer('Sequence', default=1)
    automatic_storage_location_id = fields.Many2one('document.location', string='Automatic Storage Location')
    prevent_documentary_automatic_storage = fields.Boolean(string='Prevent Documentary Automatic Storage')
