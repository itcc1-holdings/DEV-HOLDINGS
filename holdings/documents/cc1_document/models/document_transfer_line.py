from odoo import fields, models, api, _


class DocumentTransferLine(models.Model):
    _inherit = "document.transfer.line"

    @api.depends('sender_id', 'transfer_id.owner_id')
    def _compute_document_domain(self):
        super(DocumentTransferLine, self)._compute_document_domain()
        for rec in self:
            if rec.type == 'lend':
                document_domain = [
                    ('storage_status', '=', 'in_storage'),
                    ('owner_id', '=', rec.transfer_id.owner_id.id),
                    ('holder_id', '=', rec.sender_id.id),
                ]
                rec.document_domain = document_domain