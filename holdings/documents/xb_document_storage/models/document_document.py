from ast import literal_eval
from odoo import fields, models, api, _
from odoo.addons.xb_base.exceptions import ValidationError, UserError
from .common import DOCUMENT_STORE_TYPES, DOCUMENTS_OPERATION_TYPES_DEFAULT



class Documents(models.Model):
    _inherit = 'document.document'

    store_type = fields.Selection(DOCUMENT_STORE_TYPES, string="Storage Type", compute='_compute_store_type', store=True)
    store_term = fields.Integer(string="Storage Term (year)", default=0, help="Set to 0 for permanent storage")
    storage_status = fields.Selection([
        ('no', 'Not in storage'),
        ('in_storage', 'In storage'),
        ('lend', 'Lend'),
    ], default='no', string="Storage status")
    root_location_id = fields.Many2one('document.location', string="Root storage location", compute='_compute_location_id', store=True, readonly=True)
    location_id = fields.Many2one('document.location', string="Storage Location", compute='_compute_location_id', store=True, readonly=True)
    location_temp_id = fields.Many2one('document.location', string="Temp. Storage Location", readonly=False,
        domain="[('type','=','internal')]")
    location_history_ids = fields.One2many('document.location.history', 'document_id', string="Location History", readonly=True)
    storage_owner_id = fields.Many2one('res.partner', string="Storage Owner", readonly=True)
    holder_id = fields.Many2one('res.partner', string="Holder", readonly=True)
    state_transfer = fields.Selection([
            ('draft', 'Draft'),
            ("transfer", "Transfer"),
            ("draft_lend", "Draft Lend"),
            ("lend", "Lend"),
            ("destroy", "Destroy")
        ], string="Transfer State", compute='_compute_state_transfer', store=True)
    transfer_line_ids = fields.One2many('document.transfer.line', 'document_id')
    expiry_date = fields.Date(
        string='Expiry Date',
        help='Date at which a file could be removed from the system.',
    )


    @api.depends("transfer_line_ids", "transfer_line_ids.transfer_id", "transfer_line_ids.transfer_id.type", "transfer_line_ids.transfer_id.state")
    def _compute_state_transfer(self):
        for rec in self:
            transfer_lines = rec.transfer_line_ids.filtered(lambda line: line.transfer_id)
            
            if not transfer_lines:
                rec.state_transfer = 'draft'
            else:
                transfers = transfer_lines.mapped('transfer_id')
                transfer_type_done = transfers.filtered(lambda transfer: transfer.state == 'done' and transfer.type)
                
                if not transfer_type_done:
                    rec.state_transfer = 'draft'
                elif any(transfer.type == 'lend' for transfer in transfers):
                    lend_transfers = transfers.filtered(lambda transfer: transfer.type == 'lend')
                    return_transfers = transfers.filtered(lambda transfer: transfer.type == 'return')
                    lend_draft_transfers = transfers.filtered(lambda transfer: transfer.type == 'lend' and transfer.state == 'draft')
                    lend_done_transfers = transfers.filtered(lambda transfer: transfer.type == 'lend' and transfer.state == 'done')
                    return_done_transfers = transfers.filtered(lambda transfer: transfer.type == 'return' and transfer.state == 'done')
                    
                    if len(lend_transfers) == len(return_transfers) and len(lend_done_transfers) == len(return_done_transfers):
                        rec.state_transfer = 'transfer'
                    elif lend_draft_transfers:
                        rec.state_transfer = 'draft_lend'
                    else:
                        rec.state_transfer = 'lend'
                elif any(transfer.type == 'transfer' for transfer in transfer_type_done):
                    rec.state_transfer = 'transfer'

    @api.depends('location_history_ids', 'location_history_ids.date', 'location_history_ids.location_dst_id')
    def _compute_location_id(self):
        for rec in self:
            last_history = rec._get_last_history()
            rec.location_id = last_history and last_history.location_dst_id or False

    @api.depends('location_id', 'location_temp_id')
    def _compute_store_type(self):
        for rec in self:
            if rec.location_id:
                rec.store_type = DOCUMENT_STORE_TYPES[0][0]  # physical
            elif rec.location_temp_id:
                rec.store_type = DOCUMENT_STORE_TYPES[2][0]  # to_be_store
            else:
                rec.store_type = DOCUMENT_STORE_TYPES[1][0]  # digital

    def _get_last_history(self):
        return self.location_history_ids.sorted(lambda l: l.date, reverse=True)[:1]

    def _get_last_transfer(self):
        last_history = self._get_last_history()
        return last_history and last_history.transfer_id or False

    def _ensure_set_physical_document(self):
        if not self.location_temp_id:
            raise ValidationError(_("Storage location is required to set physical storage !"),
                                  self.ref_help_code('xb_document_base.helpcentral_documents_general'))
        if not self.location_temp_id._has_control():
            raise ValidationError(_("You are not allowed to access to this storage location !"),
                                  self.ref_help_code('xb_document_base.helpcentral_documents_general'))

    def _set_physical_document(self, location=None, store_term=None):
        for rec in self:
            location_dst = location or rec.location_temp_id
            history_vals = {
                'type': DOCUMENTS_OPERATION_TYPES_DEFAULT,
                'document_id': rec.id,
                'date': fields.datetime.now(),
                'sender_id': (rec.owner_id and rec.owner_id.partner_id or self.env.user.partner_id).id,
                'receiver_id': location_dst and location_dst.partner_id and location_dst.partner_id.id or False,
                'user_id': self.env.user.id,
                'location_src_id': self.env['ir.model.data']._xmlid_to_res_id('xb_document_storage.default_document_external_location'),
                'location_dst_id': location_dst and location_dst.id or False,
            }
            doc_vals = {
                'location_history_ids': [(0, 0, history_vals)],
            }
            if location and not rec.location_temp_id:
                doc_vals['location_temp_id'] = location.id
            if store_term and not rec.store_term:
                doc_vals['store_term'] = store_term
            rec.write(doc_vals)

    def _update_storage_info_from_history(self):
        for rec in self:
            last_history = rec._get_last_history()
            if last_history:
                update_data = {}
                if last_history.type in 'lend':
                    update_data['storage_status'] = 'lend'
                elif last_history.type in 'destroy':
                    update_data['storage_status'] = 'no'
                else:
                    update_data['storage_status'] = 'in_storage'
                if last_history.type == 'receive':
                    update_data['expiry_date'] = last_history.transfer_id.expiry_date
                    update_data['tag_ids'] = [(4, tag.id) for tag in last_history.transfer_id.tag_ids]
                if last_history.type in ('transfer', 'receive', 'destroy'):
                    update_data['storage_owner_id'] = last_history.receiver_id and last_history.receiver_id.id or False
                    update_data['root_location_id'] = last_history.location_dst_id and last_history.location_dst_id.id or False
                if last_history and last_history.receiver_id:
                    update_data['holder_id'] = last_history.receiver_id.id
                rec.write(update_data)

    def _get_document_qr_code_data(self):
        data = super()._get_document_qr_code_data()
        document_sudo = self.sudo()
        data['location'] = document_sudo.location_id and [document_sudo.location_id.id, document_sudo.location_id.name] or '',
        return data

    ###########
    # ACTIONS #
    ###########

    def action_set_physical_document(self):
        action = self.env.ref('xb_document_storage.action_document_wizard_set_physical_storage').read()[0]
        view_id = self.env['ir.model.data']._xmlid_to_res_id('xb_document_storage.document_wizard_set_physical_storage_form_view')
        context = literal_eval(action.get('context', '{}'))
        action.update({
            'name': _("Set Physical Storage for {}".format(self.name)),
            'views': [[view_id, 'form']],
            'context': {
                **context,
                **self._context.copy(),
                'default_document_id': self.id,  # return
                'default_location_id': self.location_temp_id and self.location_temp_id.id,
            },
        })
        return action