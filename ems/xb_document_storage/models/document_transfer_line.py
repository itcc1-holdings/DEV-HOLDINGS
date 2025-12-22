import json
from odoo import fields, models, api, _
from odoo.exceptions import ValidationError, UserError
from .common import DOCUMENTS_LOCATION_TYPES, DOCUMENTS_OPERATION_TYPES, DOCUMENTS_TRANSFER_STATES


class DocumentTransferLine(models.Model):
    _name = 'document.transfer.line'
    _description = "Document Transfer Line"

    transfer_id = fields.Many2one('document.transfer', string="Document Transfer", readonly=True)
    type = fields.Selection(string="Operation Type", related='transfer_id.type',
        store=True, readonly=True)
    state = fields.Selection(string="State", related='transfer_id.state',
        store=True, readonly=True)

    request_date = fields.Date(string="Request Date", related='transfer_id.request_date')
    return_date = fields.Date(string="Return Date", related='transfer_id.return_date')
    sender_id = fields.Many2one('res.partner', string="Sender", related='transfer_id.sender_id')
    receiver_id = fields.Many2one('res.partner', string="Receiver", related='transfer_id.receiver_id')

    document_id = fields.Many2one('document.document', string="Document",
        required=True, readonly=True)
    document_domain = fields.Json(compute="_compute_document_domain")
    location_src_id = fields.Many2one('document.location', string="Source Location",
        required=True, readonly=True)
    location_dst_id = fields.Many2one('document.location', string="Destination Location", domain='location_dst_domain',
        required=False, readonly=True)

    note = fields.Text(string="Note")

    location_dst_domain = fields.Char(compute='_compute_location_domain')

    @api.onchange('transfer_id')
    def onchange_transfer_id(self):
        rec = self.transfer_id
        result = {}
        documents_line = self.env['document.document'].search([('state_transfer', '=', 'draft' if rec.type == 'transfer' else 'transfer'), ('type', '!=', 'empty'), ('owner_id', '=', self.env.user.id)])
        if 'domain' not in result:
            result['domain'] = {}
        if rec.type in ['transfer','lend', 'destroy']:
            result['domain']['document_id'] = [('id', 'in', documents_line.ids)]
        return result

    @api.depends('type', 'transfer_id')
    def _compute_document_domain(self):
        for rec in self:
            document_domain = [('storage_status', '!=', False)]
            if rec.type == 'receive':
                document_domain = [('storage_status', '=', 'no')]
            elif rec.type == 'return':
                document_domain = [('storage_status', '=', 'lend')]
            elif rec.type == 'lend':
                document_domain = [('storage_status', '=', 'in_storage')]
            rec.document_domain = document_domain

    @api.depends('type', 'location_src_id', 'transfer_id', 'transfer_id.line_ids', 'transfer_id.line_ids.location_dst_id')
    def _compute_location_domain(self):
        for rec in self:
            default_external_location_id = self.env['ir.model.data']._xmlid_to_res_id('xb_document_storage.default_document_external_location')
            domain = [('type', '!=', DOCUMENTS_LOCATION_TYPES[2][0])]  # not virtual
            if rec.type in ('lend', 'destroy'):  # lend, destroy
                domain = [('id', '=', default_external_location_id)]
            elif rec.type  == 'return':
                domain = [('type', '=', DOCUMENTS_LOCATION_TYPES[0][0])]
            domain += [('id', '!=', rec.location_src_id.id or False)]
            if rec.transfer_id \
                and rec.transfer_id.line_ids \
                and rec.transfer_id.line_ids[0].location_dst_id \
                and rec.transfer_id.line_ids[0] != rec:
                domain += [('type', '=', rec.transfer_id.line_ids[0].location_dst_id.type)]
            rec.location_dst_domain = json.dumps(domain)

    @api.onchange('document_id')
    def _set_default_locations(self):
        default_external_location_id = self.env['ir.model.data']._xmlid_to_res_id('xb_document_storage.default_document_external_location')
        if self.document_id:
            self.location_src_id = self.document_id.location_id or default_external_location_id
            if self.type in ('lend', 'destroy'):  # lend, destroy
                self.location_dst_id = default_external_location_id
            elif self.type == 'request':
                self.location_dst_id = self.location_src_id

    def _ensure_valid(self):
        if self.document_id.location_id and self.location_src_id and self.document_id.location_id != self.location_src_id:
            raise ValidationError(_("Source location on transfer line is different from location of document !"))

    def _ensure_valid_location(self):
        if self.state != 'draft' and self.type not in ('destroy') and not self.location_dst_id:
            raise ValidationError(_("Destination location is required !"))

    def _prepare_documents_history(self):
        return {
            'transfer_id': self.transfer_id.id,
            'type': self.type,
            'document_id': self.document_id.id,
            'date': fields.datetime.now(),
            'user_id': self.env.user.id,
            'sender_id': self.transfer_id.sender_id and self.transfer_id.sender_id.id or False,
            'receiver_id': self.transfer_id.receiver_id and self.transfer_id.receiver_id.id or False,
            'location_src_id': self.location_src_id and self.location_src_id.id or self.env['ir.model.data']._xmlid_to_res_id('xb_document_storage.default_document_external_location'),
            'location_dst_id': self.location_dst_id and self.location_dst_id.id or False,
        }

    def _create_documents_history(self):
        for rec in self:
            self.env['document.location.history'].create(rec._prepare_documents_history())
        # Update: holder from latest location history
        self.mapped('document_id')._update_storage_info_from_history()

    def _destroy_documents(self, inverse=False):
        documents = self.mapped('document_id')
        if documents:
            documents.write({'active': inverse})

    def _ensure_transfer_src_location(self):
        for rec in self:
            rec.location_src_id._has_control()
