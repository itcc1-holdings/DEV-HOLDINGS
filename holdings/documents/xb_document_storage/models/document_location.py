import json
import base64
import qrcode
from io import BytesIO
from ast import literal_eval
from odoo import models, fields, api, _, SUPERUSER_ID
from odoo.tools import format_date
from odoo.tools.safe_eval import safe_eval
from odoo.addons.xb_base.exceptions import ValidationError, UserError
import datetime

from .common import DOCUMENTS_LOCATION_TYPES, DOCUMENTS_LOCATION_TYPES_DEFAULT


class DocumentLocation(models.Model):
    _name = 'document.location'
    _description = "Document Storage Location"
    _check_company_auto = True
    _rec_name = 'complete_name'
    _order = 'name'

    name = fields.Char(required=True)
    code = fields.Char(required=True)
    # NO required
    company_id = fields.Many2one(
        comodel_name='res.company',
        string="Company",
        default=lambda self: self.env.company,
    )
    complete_name = fields.Char(string="Complete Name", compute='_compute_complete_name', store=True)
    complete_code = fields.Char(string="Complete Code", compute='_compute_complete_code', store=True, recursive=True)
    type = fields.Selection(DOCUMENTS_LOCATION_TYPES, string="Type", default=DOCUMENTS_LOCATION_TYPES_DEFAULT, required=True)
    active = fields.Boolean(index=True, default=True)
    parent_id = fields.Many2one('document.location', string="Parent Location", domain='parent_domain', check_company=True)
    location_x = fields.Char()
    location_y = fields.Char()
    location_z = fields.Char()
    user_id = fields.Many2one('res.users', string="Holder", check_company=True)
    partner_id = fields.Many2one('res.partner', string="Holder (Partner)", related='user_id.partner_id', store=True)
    control_group_ids = fields.Many2many('res.groups', string="Control Groups")
    control_excluded = fields.Boolean(string="Exclude Control Access from Parent")

    document_ids = fields.One2many('document.document', 'location_id', string="Documents", readonly=True)
    document_count = fields.Integer(compute='_compute_document_count', store=True)
    parent_domain = fields.Json(compute='_compute_parent_domain')
    child_ids = fields.One2many('document.location', 'parent_id', string="Child Locations")
    child_count = fields.Integer(compute='_compute_child_count', store=True)

    qr_code_location = fields.Binary(attachment=True, string="QR Code Location", compute='_compute_qr_code_location', store=True)

    @api.depends('name','code','parent_id','document_ids')
    def _compute_qr_code_location(self):
        for record in self:
            # Tạo QR code với nội dung là giá trị của trường name
            qr = qrcode.QRCode(version=1, box_size=10, border=5)
            value = {
                'id': record.id,
                'name': record.name or '',
                'code': record.code or '',
                'parent location': record.parent_id.name or "",
                'count document': record.document_count,
            }
            qr.add_data(value)
            qr.make(fit=True)
            
            # Tạo ảnh QR code và lưu vào biến img
            img = qr.make_image(fill_color="black", back_color="white")
            
            # Lưu ảnh QR code vào trường qr_code dưới dạng binary data
            buffer = BytesIO()
            img.save(buffer, format="PNG")
            qr_code_binary = base64.b64encode(buffer.getvalue())
            record.qr_code_location = qr_code_binary

    @api.constrains('type')
    def _constrain_type(self):
        for rec in self:
            history = self.env['document.location.history'].sudo().search([
                '|', ('location_src_id', '=', rec.id), ('location_dst_id', '=', rec.id)
            ], limit=1)
            if history and self.env.uid != SUPERUSER_ID:
                raise ValidationError(_("You can not change type of location used in a transferring history"),
                                    self.ref_help_code('xb_document_base.helpcentral_documents_general'))
            transfer = self.env['document.transfer'].sudo().search([
                '|', ('line_ids.location_src_id', '=', rec.id), ('line_ids.location_dst_id', '=', rec.id)
            ], limit=1)
            if transfer and self.env.uid != SUPERUSER_ID:
                raise ValidationError(_("You can not change type of location used in a transfer"),
                                  self.ref_help_code('xb_document_base.helpcentral_documents_general'))

    @api.depends('name', 'code', 'parent_id', 'parent_id.complete_code')
    def _compute_complete_name(self):
        for rec in self:
            name = "{} ({})".format(rec.name, rec.code or _("nocode"))
            if rec.parent_id:
                rec.complete_name = "{} / {}".format(rec.parent_id.complete_code, name)
            else:
                rec.complete_name = name

    @api.depends('code', 'parent_id', 'parent_id.complete_code')
    def _compute_complete_code(self):
        for rec in self:
            if rec.parent_id:
                rec.complete_code = "{} / {}".format(rec.parent_id.complete_code, rec.code or _("nocode"))
            else:
                rec.complete_code = rec.code

    @api.depends('document_ids')
    def _compute_document_count(self):
        for rec in self:
            rec.document_count = len(rec.document_ids)

    @api.depends('child_ids')
    def _compute_child_count(self):
        for rec in self:
            rec.child_count = len(rec.child_ids)

    @api.depends('type')
    def _compute_parent_domain(self):
        for rec in self:
            diff_type = 'none'
            if rec.type == DOCUMENTS_LOCATION_TYPES[1][0]:
                diff_type = DOCUMENTS_LOCATION_TYPES[0][0]
            elif rec.type == DOCUMENTS_LOCATION_TYPES[0][0]:
                diff_type =  DOCUMENTS_LOCATION_TYPES[1][0]
            domain = [('type', '!=', diff_type)]
            rec.parent_domain = domain

    @api.onchange('parent_id')
    def _set_default_user_id(self):
        if self.parent_id == self:
            raise ValidationError(_("You can not select current location as parent location !"),
                                  self.ref_help_code('xb_document_base.helpcentral_documents_general'))
        if self.parent_id and self.parent_id.user_id:
            self.user_id = self.parent_id.user_id

    @api.onchange('type')
    def _set_default_user_control_groups(self):
        if self.type == DOCUMENTS_LOCATION_TYPES[2][0]:  # virtual
            self.user_id = None
            self.control_group_ids = None
            self.location_x = None
            self.location_y = None
            self.location_z = None

    def _has_control(self, user=None):
        if not user:
            user = self.env.user
        if user.has_group('xb_document_storage.group_document_storage_manager'):
            return True
        if user == self.user_id:
            return True
        if self.control_group_ids and self.control_group_ids & user.groups_id:
            return True
        if self._has_control_from_parent(user=user):
            return True
        return False

    def _has_control_from_parent(self, user=None):
        if not user:
            user = self.env.user
        if self.parent_id and not self.control_excluded:
            return self.parent_id._has_control(user=user)
        return False

    #########################################################################
    #                                ACTIONS                                #
    #########################################################################

    def action_open_documents(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('xb_document_base.document_document_action')
        action['name'] = _("Documents of %s") % (self.name,)
        action['domain'] = [('id', 'in', self.document_ids.ids)]
        return action

    def action_open_children_locations(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('xb_document_storage.action_document_location')
        action['name'] = _("Children locations of %s") % (self.name,)
        action['domain'] = [('parent_id', '=', self.id)]
        return action

