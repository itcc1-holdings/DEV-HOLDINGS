import json
import qrcode
import base64
from ast import literal_eval
from datetime import datetime
from dateutil.relativedelta import relativedelta
from io import BytesIO
from odoo.tools.safe_eval import safe_eval
from odoo import fields, models, api, _
from odoo.osv import expression
from odoo.addons.xb_base.exceptions import ValidationError, UserError
from .common import DOCUMENTS_OPERATION_TYPES, DOCUMENTS_OPERATION_TYPES_DEFAULT, DOCUMENTS_TRANSFER_STATES, DOCUMENTS_TRANSFER_STATES_DEFAULT
from odoo.addons.xb_document_base.models.document_document import DOCUMENT_EXPLORER_DOMAIN
import logging
_logger = logging.getLogger(__name__)



class DocumentTransfer(models.Model):
    _name = 'document.transfer'
    # _inherit = 'mail.thread'
    _inherit = ['portal.mixin', 'mail.thread', 'mail.activity.mixin']
    _check_company_auto = True
    _description = "Document Transfer"
    _order = 'id desc'

    name = fields.Char(string="Transfer No.")
    company_id = fields.Many2one(
        comodel_name='res.company',
        string="Company",
        default=lambda self: self.env.company,
    )
    type = fields.Selection(DOCUMENTS_OPERATION_TYPES, string="Operation Type", default=DOCUMENTS_OPERATION_TYPES_DEFAULT,
        required=True, tracking=True, readonly=True)
    state = fields.Selection(DOCUMENTS_TRANSFER_STATES, string="State", default=DOCUMENTS_TRANSFER_STATES_DEFAULT,
        required=True, tracking=True, readonly=True)

    sender_id = fields.Many2one('res.partner', string="Sender",
        required=False, tracking=True)
    receiver_id = fields.Many2one('res.partner', string="Receiver",
        required=False, tracking=True)
    request_date = fields.Date(string="Request Date", default=lambda self: fields.date.today(),
        tracking=True)
    description = fields.Text(string="Description")
    return_date = fields.Date(string="Return Date", default=lambda self: fields.date.today(),
        tracking=True)

    user_id = fields.Many2one('res.users', string="Responsible",
        tracking=True, check_company=True)
    date = fields.Datetime(string="Date",
        tracking=True)
    is_transfer_admin = fields.Boolean(string="Transfer Admin", compute='_compute_is_transfer_admin')
    can_done = fields.Boolean(string="Can Done", compute='_compute_can_done')
    can_process = fields.Boolean(string="Can Process", compute='_compute_can_process')

    request_transfer_id = fields.Many2one('document.transfer', string="Document Request")
    request_lend_transfer_ids = fields.One2many('document.transfer', 'request_transfer_id', string="Lend from requests")
    request_lend_transfer_id = fields.Many2one('document.transfer', string="Lend from request", compute="_compute_request_lend_transfer_id")

    lend_transfer_id = fields.Many2one('document.transfer', string="Call Card",
        tracking=True)
    return_transfer_ids = fields.One2many('document.transfer', 'lend_transfer_id', string="Returns")

    line_ids = fields.One2many('document.transfer.line', 'transfer_id', string="Transfer Lines",
        readonly=True)
    location_history_ids = fields.One2many('document.location.history', 'transfer_id', string="Location History",
        readonly=True)

    all_returned = fields.Boolean(string="All Documents Returned", compute='_compute_all_returned')

    document_name = fields.Char(string="Document Name", compute='_compute_document_name')
    document_domain = fields.Char(compute='_compute_document_domain')

    qr_code_transfer = fields.Binary(string="QR Code Value", compute='_compute_qr_code_transfer', store=True)
    expiry_date = fields.Date(
        string='Expiry Date',
        help='Date at which a file could be removed from the system.',
    )
    tag_ids = fields.Many2many('document.tag')
    assistant_selector_destination_location_id = fields.Many2one('document.location', string="Assistant Selector Destination Location")
    assistant_selector_document_ids = fields.Many2many('document.document', 'document_transfer_assistant_selector_document_rel', 'transfer_id', 'document_id', string="Assistant Selector Documents", domain=DOCUMENT_EXPLORER_DOMAIN, context={'active_test': False})
    assistant_selector_documents_domain = fields.Json(compute="_compute_assistant_selector_documents_domain")

    def get_document_transfer(self):
        rec  = self
        result = self.env['document.document']
        if rec.type == 'transfer':
            transfer = self.env['document.transfer'].search([('id', '!=', rec.id or False),('type','=','transfer'),('state','!=','draft')])
            documents_line = transfer.mapped('line_ids.document_id')
            result = documents_line
        elif rec.type in ('destroy','lend'):
            transfer_all = self.env['document.transfer'].search([('type','=','transfer'),('state','=','done')])
            documents_line_all = transfer_all.mapped('line_ids.document_id')

            transfer_lend_not_done = self.env['document.transfer'].search([('type','=','lend'),('state','!=','done')])
            documents_line_lend_not_done = transfer_lend_not_done.mapped('line_ids.document_id')

            transfer_lend_done = self.env['document.transfer'].search([('type','=','lend'),('state','=','done')])
            documents_line_lend_unpaid = self.env['document.document']
            for transfer_lend in transfer_lend_done:
                document_lend = transfer_lend.mapped('line_ids.document_id')
                transfer_return = transfer_lend.return_transfer_ids.filtered(lambda re : re.state == 'done')
                document_return = transfer_return.mapped('line_ids.document_id') if transfer_return else self.env['document.document']
                document_unpaid = document_lend - document_return
                documents_line_lend_unpaid += document_unpaid
            documents_line_all = documents_line_all - documents_line_lend_not_done - documents_line_lend_unpaid
            result = documents_line_all
        return result
    
    @api.depends_context('uid')
    @api.depends('type')
    def _compute_can_done(self):
        for rec in self:
            is_responsible = rec.receiver_id == self.env.user.partner_id
            if rec.type == 'lend':
                is_responsible = rec.sender_id == self.env.user.partner_id
            rec.can_done = rec.is_transfer_admin or is_responsible

    @api.depends_context('uid')
    @api.depends('type')
    def _compute_is_transfer_admin(self):
        is_admin = self.env.is_admin()
        is_storage_manager = self.user_has_groups('xb_document_storage.group_document_storage_manager')
        for rec in self:
            rec.is_transfer_admin = is_admin or is_storage_manager

    @api.depends_context('uid')
    @api.depends('type')
    def _compute_can_process(self):
        for rec in self:
            is_responsible = rec.receiver_id == self.env.user.partner_id
            rec.can_process = rec.is_transfer_admin or is_responsible

    @api.depends('type', 'line_ids.document_id')
    def _compute_assistant_selector_documents_domain(self):
        for rec in self:
            current_documents_list = rec.line_ids.mapped('document_id').ids
            exclude_documents_domain = [('id', 'not in', current_documents_list)]
            document_transfer_domain = [('storage_status', '!=', False)]
            if rec.type == 'receive':
                document_transfer_domain = [('storage_status', '=', 'no')]
            elif rec.type == 'return':
                document_transfer_domain = [('storage_status', '=', 'lend')]
            elif rec.type == 'lend':
                document_transfer_domain = [('storage_status', '=', 'in_storage')]
            rec.assistant_selector_documents_domain = expression.AND([DOCUMENT_EXPLORER_DOMAIN, document_transfer_domain, exclude_documents_domain])

    # @api.onchange('tag_ids')
    # def _onchange_tag_ids(self):
    #     if self.state == 'draft' and  self.type != 'return':
    #         documents_line = self.env['document.document'].search([('state_transfer', '=', 'draft' if self.type == 'transfer' else 'transfer'), ('type', '!=', 'empty'), ('owner_id', '=', self.env.user.id)])
    #         if self.tag_ids:
    #             tag_ids = self.tag_ids.ids
    #             folder_domain = [('tag_ids', 'in', tag_ids)]
    #             all_folders = self.env['document.workspace'].search(folder_domain)
                
    #             document_domain = [('folder_id', 'child_of', all_folders.ids)]
    #             documents = self.env['document.document'].search(document_domain)
                
    #             documents = documents.filtered(lambda doc: doc.id in documents_line.ids)

    #             self.line_ids = [(5, 0, 0)]
    #             self.line_ids = [(0, 0, {'document_id': doc.id}) for doc in documents]

    #             for line in self.line_ids:
    #                 line._set_default_locations()
    #         else:
    #             self.line_ids = [(5, 0, 0)]

    @api.depends('company_id', 'company_id.document_qr_tranfer_data_format')
    def _compute_qr_code_transfer(self):
        for rec in self:
            qr_code_binary = ''
            document_qr_tranfer_data = rec.company_id.document_qr_tranfer_data_format
            if not isinstance(rec.id, models.NewId) and document_qr_tranfer_data:
                document_qr_tranfer_data = safe_eval(document_qr_tranfer_data, {'record': rec, 'datetime': datetime}, mode="eval")
                qr = qrcode.QRCode(version=1, box_size=10, border=5)
                value = document_qr_tranfer_data
                qr.add_data(value)
                qr.make(fit=True)
                
                # Tạo ảnh QR code và lưu vào biến img
                img = qr.make_image(fill_color="black", back_color="white")
                
                # Lưu ảnh QR code vào trường qr_code dưới dạng binary data
                buffer = BytesIO()
                img.save(buffer, format="PNG")
                qr_code_binary = base64.b64encode(buffer.getvalue())
            rec.qr_code_transfer = qr_code_binary

    @api.depends('line_ids', 'line_ids.document_id', 'line_ids.document_id.location_history_ids')
    def _compute_all_returned(self):
        for rec in self:
            rec.all_returned = all(document._get_last_transfer() != rec
                                    for document in rec._get_documents())

    @api.depends('type', 'lend_transfer_id')
    def _compute_document_domain(self):
        for rec in self:
            domain = [('type','!=','url')]
            if rec.type in ('lend', 'destroy'):  # lend, destroy
                domain += [('location_id','!=',False)]
            elif rec.type == 'return':  # return
                not_return_document_ids = []
                if rec.lend_transfer_id:
                    not_return_document_ids = rec.lend_transfer_id._get_to_return_documents().ids
                domain += [('id','in',not_return_document_ids)]
            rec.document_domain = json.dumps(domain)

    @api.depends('line_ids', 'line_ids.document_id', 'line_ids.document_id.name')
    def _compute_document_name(self):
        for rec in self:
            ex_lines = rec.line_ids[:3]
            doc_name = ', '.join(ex_lines.mapped('document_id.name'))
            if len(rec.line_ids) > 3:
                doc_name += ',...'
            rec.document_name = doc_name

    @api.depends('request_lend_transfer_ids')
    def _compute_request_lend_transfer_id(self):
        for rec in self:
            rec.request_lend_transfer_id = rec.request_lend_transfer_ids and rec.request_lend_transfer_ids[0] or False

    @api.onchange('assistant_selector_destination_location_id')
    def _onchange_assistant_selector_destination_location_id(self):
        if self.assistant_selector_destination_location_id:
            for line in self.line_ids:
                line.location_dst_id = self.assistant_selector_destination_location_id.id

    @api.onchange('tag_ids')
    def _onchange_tag_ids(self):
        current_date = fields.Date.context_today(self)
        if self.tag_ids.mapped('document_retention_period'):
            retention_config = max(self.tag_ids.mapped('document_retention_period'))
            expiry_date_config = current_date + relativedelta(years=retention_config)
            if not self.expiry_date or self.expiry_date < expiry_date_config:
                self.expiry_date = expiry_date_config

    @api.onchange('type')
    def _onchange_type_default_sender_receiver(self):
        sender = receiver = False
        if self.type in ('receive', 'destroy', 'return'):
            receiver = self.env.user.partner_id.id
        if self.type in ('destroy', 'request', 'lend', 'transfer'):
            sender = self.env.user.partner_id.id
        if not self.receiver_id:
            self.receiver_id = receiver
        if not self.sender_id:
            self.sender_id = sender

    @api.onchange('type')
    def _set_default_locations(self):
        for line in self.line_ids:
            line._set_default_locations()

    @api.onchange('type', 'lend_transfer_id')
    def _get_default_return_documents(self):
        if self.type == 'return' and self.lend_transfer_id:  # return
            to_return_lines = self.lend_transfer_id._get_to_return_lines()
            self.line_ids = False
            self.line_ids = [(0, 0, {
                'document_id': l.document_id.id,
                'location_src_id': l.location_dst_id.id,
                'location_dst_id': l.location_src_id.id,
            }) for l in to_return_lines]

    @api.onchange('assistant_selector_document_ids')
    def _onchange_assistant_selector_document_ids(self):
        new_lines_data = []
        current_documents = self.line_ids.mapped('document_id')
        default_external_location_id = self.env['ir.model.data']._xmlid_to_res_id('xb_document_storage.default_document_external_location')
        for document in self.assistant_selector_document_ids:
            if document.id in current_documents.ids:
                continue
            if document.is_illusion_folder:
                for doc in document.illusion_folder_id.document_ids:
                    if doc.id not in current_documents.ids:
                        new_lines_data.append((0, 0, {
                            'document_id': doc.id,
                            'location_src_id': document.location_id.id or default_external_location_id,
                        }))
            else:
                new_lines_data.append((0, 0, {
                    'document_id': document.id,
                    'location_src_id': document.location_id.id or default_external_location_id,
                }))
        if new_lines_data:
            self.line_ids = new_lines_data
        # clear selector document ids
        self.assistant_selector_document_ids = [(5,)]
    
    def _fill_suggested_destination_location(self):
        for rec in self:
            if rec.type in ('receive', 'transfer') and rec.assistant_selector_destination_location_id:
                rec.line_ids.filtered(lambda line: not line.location_dst_id).write({
                    'location_dst_id': rec.assistant_selector_destination_location_id.id
                })

    def _get_documents(self):
        return self.line_ids.mapped('document_id')

    def _get_to_return_lines(self):
        default_external_location = self.env['ir.model.data']._xmlid_to_res_id('xb_document_storage.default_document_external_location')
        return self.line_ids.filtered(lambda line:
            line.document_id.location_id.id == default_external_location and \
            line.document_id._get_last_transfer() == self)

    def _get_to_return_documents(self):
        return self._get_to_return_lines().mapped('document_id')

    def _process_document_transfer_code(self):
        Sequence = self.env['ir.sequence']
        for rec in self:
            rec.name = Sequence.next_by_code('document.transfer.code')

    def _ensure_return_date(self):
        if self.return_date and self.request_date and self.return_date < self.request_date:
            raise ValidationError(_("Return date must be after or equal to request date !"),
                                    self.ref_help_code('xb_document_base.helpcentral_documents_general'))

    def _ensure_valid_transfer_lines(self):
        if not self.line_ids:
            raise ValidationError(_("You must add a document before you can continue !"),
                                  self.ref_help_code('xb_document_base.helpcentral_documents_general'))
        for line in self.line_ids:
            line._ensure_valid_location()

    def _ensure_valid_lend(self):
        if self.type == 'lend':  # return
            self._ensure_return_date()

    def _ensure_valid_return(self):
        if self.type == 'return':  # return
            if not self.lend_transfer_id or self.lend_transfer_id.type != 'lend':  # lend
                raise ValidationError(_("Call card is required to create a return !"),
                                      self.ref_help_code('xb_document_base.helpcentral_documents_general'))
            lend_documents = self.lend_transfer_id._get_documents()
            if any(document not in lend_documents for document in self._get_documents()):
                raise ValidationError(_("You can not return document that is not contained in call card !"),
                                        self.ref_help_code('xb_document_base.helpcentral_documents_general'))

    def _update_transfer_lines(self):
        transfer_lines = self.mapped('line_ids')
        for line in transfer_lines:
            line._set_default_locations()

    def _update_destionation_location(self, location_dst):
        self.mapped('line_ids').write({'location_dst_id': location_dst.id})

    def _create_documents_history(self):
        transfer_lines = self.filtered(lambda x: x.type != 'request').mapped('line_ids')
        transfer_lines._create_documents_history()
        # Update other draft transfers
        updated_document_ids = transfer_lines.mapped('document_id').ids
        other_draft_transfers = self.search([
            ('id','not in',self.ids),
            ('state','=',DOCUMENTS_TRANSFER_STATES[0][0]),  # draft state
            ('line_ids.document_id','in',updated_document_ids),
        ])
        other_draft_transfers._update_transfer_lines()

    def _destroy_documents(self, inverse=False):
        destroy_lines = self.mapped('line_ids')
        destroy_lines._destroy_documents(inverse=inverse)

    def name_get(self):
        result = []
        operation_type_selections = dict(self._fields['type']._description_selection(self.env))
        for rec in self:
            name = rec.name if rec.name else _("Draft {}".format(operation_type_selections.get(rec.type)))
            result.append((rec.id, name))
        return result

    def unlink(self):
        for rec in self:
            if rec.state != DOCUMENTS_TRANSFER_STATES[0][0]:
                raise UserError(_("You can only delete a draft transfer !"),
                                self.ref_help_code('xb_document_base.helpcentral_documents_general'))
        return super(DocumentTransfer, self).unlink()

    ###########
    # ACTIONS #
    ###########

    def action_submit(self):
        self._fill_suggested_destination_location()
        self.validate_line_ids()
        if any(state != DOCUMENTS_TRANSFER_STATES[0][0] for state in self.mapped('state')):  # draft state
            raise ValidationError(_("All document transfers must be in 'draft' state !"),
                                  self.ref_help_code('xb_document_base.helpcentral_documents_general'))
        for rec in self:
            # transfer lines empty in case 'request'
            if rec.type != 'request':
                rec._ensure_valid_transfer_lines()
            rec._ensure_valid_lend()
            rec._ensure_valid_return()

            for document_line in rec.line_ids.filtered(lambda x: not x.document_id.lock_uid):
                document_line.document_id.toggle_lock()
        self._action_submit()

    @api.constrains('line_ids')
    def validate_line_ids(self):
        document_loaned = self.env['document.transfer'].search([
            ('type', '=', 'lend'),
            ('line_ids.document_id', 'in', self.line_ids.mapped('document_id.id')),
            ('state', '!=', 'done')
        ])
        document_tranfer_destroy_done = self.env['document.transfer'].search([
            ('type', 'in', ['transfer','destroy']),
            ('type', '=', self.type),
            ('line_ids.document_id', 'in', self.line_ids.mapped('document_id.id')),
            ('state', '=', 'done')
        ])
        if (document_loaned and self.type == 'destroy') or document_tranfer_destroy_done: 
            raise ValidationError(_("There are documents added to the loan slip!"))

    def _complete_request(self):
        self.write({
            'state': 'done',  # done state
            'user_id': self.env.user.id,
            'date': fields.datetime.now(),
        })

    def _send_activity(self):
        pass

    def _action_submit(self):
        # Only update 'draft' transfers
        draft_transfers = self.filtered(lambda s: s.state == DOCUMENTS_TRANSFER_STATES[0][0])
        draft_transfers.write({'state': DOCUMENTS_TRANSFER_STATES[1][0]})  # submit state
        draft_transfers._process_document_transfer_code()
        draft_transfers._send_activity()

    def action_in_process(self):
        self.validate_line_ids()
        if any(type not in ('transfer', 'request') for type in self.mapped('type')):
            raise ValidationError(_("Only transfers and requests are allowed to set to 'in process' state !"),
                                  self.ref_help_code('xb_document_base.helpcentral_documents_general'))
        states = self.mapped('state')
        if DOCUMENTS_TRANSFER_STATES[2][0] in states \
                or DOCUMENTS_TRANSFER_STATES[3][0] in states \
                or DOCUMENTS_TRANSFER_STATES[4][0] in states:  # process | done | cancel
            raise ValidationError(_("All document transfers must be in 'draft' or 'submitted' states !"),
                                  self.ref_help_code('xb_document_base.helpcentral_documents_general'))
        for rec in self:
            # transfer lines empty in case 'request'
            if rec.type != 'request':
                rec._ensure_valid_transfer_lines()
        #TODO: Check user has control on source location of all transfer lines
        self._action_in_process()

    def _action_in_process(self):
        # Only update 'draft' & 'submit' transfers
        draft_submit_transfers = self.filtered(lambda s:
            s.state in (DOCUMENTS_TRANSFER_STATES[0][0], DOCUMENTS_TRANSFER_STATES[1][0]))
        draft_submit_transfers.write({
            'state': DOCUMENTS_TRANSFER_STATES[2][0],  # process state
        })

    def action_done(self):
        self.validate_line_ids()
        states = self.mapped('state')
        if DOCUMENTS_TRANSFER_STATES[3][0] in states or DOCUMENTS_TRANSFER_STATES[4][0] in states:  # done | cancel
            raise ValidationError(_("All document transfers must be in 'draft' or 'submitted' states !"),
                                  self.ref_help_code('xb_document_base.helpcentral_documents_general'))
        requests_transfer = self.filtered(lambda x: x.type == 'request')
        requests_transfer.action_complete_request()
        others_transfer = self - requests_transfer
        if not others_transfer:
            return
        for rec in others_transfer:
            rec._ensure_valid_transfer_lines()
            rec._action_done()
        #TODO: Check user has control on destination location of all transfer lines
        # Wizard action
        # action = self.env.ref('xb_document_storage.action_document_wizard_set_done_transfer').read()[0]
        # context = literal_eval(action.get('context', '{}'))
        # action.update({
        #     'name': _("Set Done Transfers"),
        #     'context': {
        #         **context,
        #         **self._context.copy(),
        #         'default_transfer_ids': [(6, 0, others_transfer.ids)],
        #     },
        # })
        # return action

    def _action_done(self, location_dst=None):
        # Only update 'draft' & 'submit' & 'process' transfers
        draft_submit_process_transfers = self.filtered(lambda s:
            s.state in (DOCUMENTS_TRANSFER_STATES[0][0], DOCUMENTS_TRANSFER_STATES[1][0], DOCUMENTS_TRANSFER_STATES[2][0]))
        draft_submit_process_transfers.write({
            'state': DOCUMENTS_TRANSFER_STATES[3][0],  # done state
            'user_id': self.env.user.id,
            'date': fields.datetime.now(),
        })
        if location_dst:
            draft_submit_process_transfers._update_destionation_location(location_dst)
        draft_submit_process_transfers._create_documents_history()
        # Destroy documents
        destroys = draft_submit_process_transfers.filtered(lambda s: s.type == 'destroy')
        destroys._destroy_documents()

    def action_complete_request(self):
        for rec in self:
            rec._complete_request()

    def action_cancel(self):
        done_transfers = self.filtered(lambda s: s.state == DOCUMENTS_TRANSFER_STATES[3][0])  # done state
        if False in done_transfers.mapped('location_history_ids.is_latest'):
            raise ValidationError(_("You can only cancel the latest document transfer !"),
                                  self.ref_help_code('xb_document_base.helpcentral_documents_general'))
        if done_transfers.filtered(lambda s: s.type == 'receive'):  # cancel state
            raise ValidationError(_("The receipt cannot be canceled!"),
                                  self.ref_help_code('xb_document_base.helpcentral_documents_general'))
        self._action_cancel()

    def _action_cancel(self):
        # Only update not 'cancel' transfers
        not_cancel_transfers = self.filtered(lambda s: s.state != DOCUMENTS_TRANSFER_STATES[4][0])
        not_cancel_transfers.write({'state': DOCUMENTS_TRANSFER_STATES[4][0]})  # cancel state
        not_cancel_transfers.mapped('location_history_ids').sudo().unlink()

    def action_set_to_draft(self):
        if any(state == DOCUMENTS_TRANSFER_STATES[3][0] for state in self.mapped('state')):  # done state
            raise ValidationError(_("Document transfers in 'done' state cannot be set to draft !"),
                                  self.ref_help_code('xb_document_base.helpcentral_documents_general'))
        self._action_set_to_draft()

        for document_line in self.line_ids.filtered(lambda x: x.document_id.lock_uid):
            document_line.document_id.toggle_lock()

    def _action_set_to_draft(self):
        # Only update not 'done' transfers
        not_done_transfers = self.filtered(lambda s: s.state != DOCUMENTS_TRANSFER_STATES[3][0])
        not_done_transfers.write({'state': DOCUMENTS_TRANSFER_STATES[0][0]})  # draft state
        self._update_transfer_lines()
        # Destroy documents
        destroys = not_done_transfers.filtered(lambda s: s.type == 'destroy')
        destroys._destroy_documents(inverse=True)

    def action_create_return_transfer(self):
        self.ensure_one()
        return self._action_create_return_transfer()

    def _action_create_return_transfer(self):
        action = self.env.ref('xb_document_storage.action_document_transfer_return').read()[0]
        view_id = self.env.ref('xb_document_storage.view_document_transfer_form').id
        context = literal_eval(action.get('context', '{}'))
        action.update({
            'name': _("Return for {}".format(self.name)),
            'context': {
                **context,
                **self._context.copy(),
                'default_type': 'return',  # return
                'default_lend_transfer_id': self.id,
                'default_sender_id': self.receiver_id.id,
                'default_receiver_id': self.sender_id.id,
            },
            'view_mode': 'form',
            'views': [[view_id, 'form']],
        })
        return action

    def _get_action_open_form_view_transfer(self, xmlid):
        action = self.env['ir.actions.act_window']._for_xml_id(xmlid)
        view_id = self.env['ir.model.data']._xmlid_to_res_id('xb_document_storage.view_document_transfer_form')
        action['views'] = [[view_id, 'form']]
        return action

    def action_open_transfer_request(self):
        action = self._get_action_open_form_view_transfer('xb_document_storage.action_document_transfer_request')
        action['res_id'] = self.request_transfer_id.id
        return action

    def action_make_or_open_lend_from_request(self):
        action = self._get_action_open_form_view_transfer('xb_document_storage.action_document_transfer_lend')
        if self.request_lend_transfer_id:
            action['res_id'] = self.request_lend_transfer_id.id
            return action
        ctx = literal_eval(action['context'])
        ctx.update({
            'default_sender_id': self.receiver_id.id,
            'default_receiver_id': self.sender_id.id,
            'default_request_transfer_id': self.id,
            'default_line_ids': [(0, 0, {
                'document_id': l.document_id.id,
                'location_src_id': l.location_dst_id.id,
                'location_dst_id': l.location_src_id.id,
                'note': l.note
            }) for l in self.line_ids]
        })
        action['context'] = ctx
        return action

    @api.model
    def _send_mail_return_transfer(self):
        transfers = self.env['document.transfer'].search([
            ('type', '=', 'lend'),
            ('state', '=', 'done'),
            ('receiver_id', '!=', False),
            ('return_date', '=', fields.Date.today()),])
        for transfer in transfers:
            to_return_lines = transfer._get_to_return_lines()
            if to_return_lines:
                # sử dụng activity để gửi mail
                # user = self.env['res.users'].search([('partner_id', '=', transfer.receiver_id.id)])
                # if user:
                #     transfer.activity_schedule(
                #         activity_type_id=self.env.ref('mail.mail_activity_data_email').id,
                #         summary=_('Return transfer %s: %s ') % (transfer.return_date, transfer.name),
                #         user_id=user.id)
                # gưi mail bằng mail.compose.message
                # template = self.env.ref('mvillage_hotel.email_template_reservation_confirmation', raise_if_not_found=False)
                
                subject = 'Nhắc nhở trả hồ sơ %s hạn chót %s ' % (transfer.name, transfer.return_date)
                body = "<h3>Kính gửi: %s </h3><p>Danh sách các hồ sơ cần trả:</p>" % (transfer.receiver_id.name)
                for line in to_return_lines:
                    body += "<p> - %s </p>" % (line.document_id.name)
                ComposeMessage = self.env['mail.compose.message']
                values = {
                    'model':'document.transfer',
                    'res_id': transfer.id,
                    'composition_mode': 'comment',
                }
                compose_message_wizard = ComposeMessage.with_context(
                    active_ids=transfer.ids,
                    active_id=transfer.id,
                    active_model=transfer._name,
                    proforma=True,
                    custom_layout="mail.mail_notification_paynow",
                    partner_ids=[(6,0,[transfer.receiver_id.id])],).create(values)
                compose_message_wizard.subject = subject
                compose_message_wizard.body = body
                compose_message_wizard.action_send_mail()