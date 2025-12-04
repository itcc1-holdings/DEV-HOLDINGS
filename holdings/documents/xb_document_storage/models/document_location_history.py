from odoo import fields, models, api, _

from .common import DOCUMENTS_OPERATION_TYPES, DOCUMENTS_OPERATION_TYPES_DEFAULT


class DocumentLocationHistory(models.Model):
    _name = 'document.location.history'
    _description = "Document Storage Location History"

    name = fields.Char(compute='_compute_name', compute_sudo=True, store=True)
    type = fields.Selection(DOCUMENTS_OPERATION_TYPES, string="Operation Type", default=DOCUMENTS_OPERATION_TYPES_DEFAULT, required=True)
    document_id = fields.Many2one('document.document', string="Document", required=True, ondelete='restrict')
    transfer_id = fields.Many2one('document.transfer', string="Transfer")
    date = fields.Datetime(string="Date", required=True, default=lambda self: fields.datetime.now())
    sender_id = fields.Many2one('res.partner', string="Sender")
    receiver_id = fields.Many2one('res.partner', string="Receiver")
    user_id = fields.Many2one('res.users', string="Responsible", default=lambda self: self.env.user, required=True)
    location_src_id = fields.Many2one('document.location', string="Source Location", required=True)
    location_dst_id = fields.Many2one('document.location', string="Destination Location", required=True)
    is_latest = fields.Boolean(string="Is Latest", compute='_compute_is_latest', compute_sudo=True, store=True)

    @api.depends('document_id', 'document_id.code', 'location_src_id', 'location_src_id.name', 'location_dst_id', 'location_dst_id.name')
    def _compute_name(self):
        for rec in self:
            rec.name = "[{}] {}: {} -> {}".format(
                rec.document_id.code or '/',
                rec.document_id.name,
                rec.location_src_id.name,
                rec.location_dst_id.name
            )

    @api.depends('document_id', 'document_id.location_history_ids')
    def _compute_is_latest(self):
        for rec in self:
            rec.is_latest = rec._is_latest()

    def _is_latest(self):
        return self == self.search([('document_id', '=', self.document_id.id)], order='date desc, id desc', limit=1)
