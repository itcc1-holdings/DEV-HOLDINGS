import ast
from odoo import fields, models, api, _
from odoo.addons.xb_base.exceptions import ValidationError, UserError


class DocumentUserAccessRequest(models.Model):
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _name = "document.user.access.request"
    _description = "Document User Access Request"
    _rec_name = 'code'

    code = fields.Char(string="Code", readonly=True, copy=False)
    document_ids = fields.Many2many(
        "document.document", string="Documents", required=True, ondelete="cascade"
    )
    extra_document_ids = fields.Many2many(
        "document.document", 
        'doc_request_extra_doc_rel',
        'doc_request_id',
        'doc_id',
        compute="_compute_extra_document_ids",
        store=True,
        compute_sudo=True,
        string="Extra Documents", ondelete="restrict",
    )
    user_id = fields.Many2one("res.users", string="Requester", default=lambda self: self.env.user)
    supporter_id = fields.Many2one("res.users", string="Supporter")
    people_in_charge_ids = fields.Many2many("res.users", string="People in charge")
    request_date = fields.Date(string="Request Date", default=lambda self: fields.date.today(), tracking=True)
    # responsible_user_ids = fields.Many2one("res.users", string="Responsible")
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("canceled", "Canceled"),
        ],
        default="draft")
    description = fields.Text(string="Description")
    document_transfer_ids = fields.One2many("document.transfer", "access_request_id", string="Transfers")
    document_transfer_count = fields.Integer(compute="_compute_document_transfer_count", store=True)
    document_user_access_ids = fields.One2many("document.user.access", "access_request_id", string="Users Access")
    document_user_access_count = fields.Integer(compute="_compute_document_user_access_count", store=True)
    need_access = fields.Boolean(string="Need Access")
    need_transfer = fields.Boolean(string="Need Transfer")
    can_adjust_access = fields.Boolean(string="Can Adjust Access", compute='_compute_can_adjust_access')
    document_request_domain = fields.Json(string="Document Request Domain", compute='_compute_document_request_domain')
    share_option = fields.Selection(
        [
            ("reader", "Viewer"),
            ("writer", "Editor"),
        ],
        string="Share as",
        default="writer",
    )

    @api.constrains('need_access', 'need_transfer')
    def _check_request_is_access_or_transfer(self):
        for rec in self:
            if not rec.need_access and not rec.need_transfer:
                raise ValidationError(_('The request must choose at least one option (either access or lend)'))

    @api.depends("document_transfer_ids")
    def _compute_document_transfer_count(self):
        for rec in self:
            rec.document_transfer_count = len(rec.document_transfer_ids)

    @api.depends("document_user_access_ids")
    def _compute_document_user_access_count(self):
        for rec in self:
            rec.document_user_access_count = len(rec.document_user_access_ids)

    @api.depends("people_in_charge_ids", "need_transfer")
    def _compute_document_request_domain(self):
        for rec in self:
            domain = [('owner_id', 'in', rec.people_in_charge_ids.ids)]
            if rec.need_transfer:
                domain += [('storage_status', '=', 'in_storage')]
            rec.document_request_domain = domain
    
    @api.depends('people_in_charge_ids')
    def _compute_can_adjust_access(self):
        is_admin = self.env.is_admin()
        for rec in self:
            rec.can_adjust_access = is_admin or self.env.user in rec.people_in_charge_ids
    
    @api.depends('document_ids', 'document_transfer_ids.line_ids.document_id', 'document_user_access_ids.document_ids')
    def _compute_extra_document_ids(self):
        for rec in self:
            rec.extra_document_ids = (rec.document_transfer_ids.mapped('line_ids.document_id') + rec.document_user_access_ids.mapped('document_ids')) - rec.document_ids

    @api.onchange('document_ids')
    def _onchange_document_ids(self):
        self.people_in_charge_ids = [(4, x.id) for x in self.document_ids.mapped('owner_id')]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if 'code' not in vals:
                new_code = self.env['ir.sequence'].next_by_code('document.user.access.request') or '/'
                vals['code'] = new_code
        return super().create(vals_list)

    def _get_default_transfer_lend_lines(self, documents):
        result = []
        for doc in documents:
            result.append((0, 0, {
                'document_id': doc.id,
                'location_src_id': doc.location_id.id
            }))
        return result

    def _get_generated_transfer_lend_vals(self, owner_id):
        # 'line_ids': self._get_default_transfer_lend_lines(owner_id),
        # 'sender_id': owner_id.partner_id.id,
        return {
            'access_request_id': self.id,
            'receiver_id': self.user_id.partner_id.id,
            'owner_id': owner_id.id,
            'type': 'lend'
        }

    def _generate_request_transfer(self):
        for owner_id in self.people_in_charge_ids:
            new_transfers = self.env['document.transfer']
            vals = self._get_generated_transfer_lend_vals(owner_id)
            if not self.document_ids:
                new_transfers |= self.env['document.transfer'].sudo(False).create(vals)
            else:
                in_storage_docs = self.document_ids.filtered(lambda x: x.storage_status == 'in_storage' and x.owner_id == owner_id)
                for holder in in_storage_docs.mapped('holder_id'):
                    docs = in_storage_docs.filtered(lambda x: x.holder_id == holder)
                    new_vals = dict(vals)
                    new_vals['sender_id'] = holder.id
                    new_vals['line_ids'] = self._get_default_transfer_lend_lines(docs)
                    new_transfers |= self.env['document.transfer'].sudo(False).create(new_vals)
            new_transfers.activity_schedule(
                'xb_document_base.mail_activity_type_data_to_review',
                user_id=owner_id.id,
            )

    def _generate_request_access(self):
        for owner_id in self.people_in_charge_ids:
            owned_documents = self.document_ids.filtered(lambda doc: doc.owner_id == owner_id)
            if not self.document_ids or owned_documents:
                new_access_request = self.env['document.user.access'].sudo(False).create({
                    'access_request_id': self.id,
                    'request_user_id': self.user_id.id,
                    'share_option': self.share_option,
                    'document_ids': [(6, 0, owned_documents.ids)],
                })
                new_access_request.activity_schedule(
                    'cc1_document.mail_document_activity_type_request_access',
                    user_id=owner_id.id,
                )

    def action_make_new_request_transfer(self):
        action = self.env['ir.actions.act_window']._for_xml_id('xb_document_storage.action_document_transfer_lend')
        ctx = ast.literal_eval(action['context'])
        ctx.update({
            'default_access_request_id': self.id,
            'default_receiver_id': self.user_id.partner_id.id,
            'default_sender_id': self.env.user.partner_id.id,
            'default_owner_id': self.env.user.id,
        })
        action['context'] = ctx
        action['views'] = [(False, 'form')]
        return action

    def action_view_request_transfers(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('xb_document_storage.action_document_transfer_lend')
        action['domain'] = [('access_request_id', '=', self.id)]
        ctx = ast.literal_eval(action['context'])
        ctx.update({
            'create': False
        })
        action['context'] = ctx
        return action

    def action_view_request_users_access(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('xb_document_base.document_user_access_action_view')
        action['domain'] = [('access_request_id', '=', self.id)]
        ctx = ast.literal_eval(action['context'])
        ctx.update({
            'default_access_request_id': self.id,
            'create': False,
        })
        action['context'] = ctx
        return action

    def action_make_new_request_access(self):
        self.ensure_one()
        # for owner_id in self.document_ids.mapped("owner_id"):
        #     self.env['document.user.access'].create({
        #         'access_request_id': self.id,
        #         'request_user_id': self.user_id.id,
        #         'document_ids': [(6, 0, self.document_ids.filtered(lambda doc: doc.owner_id == owner_id).ids)],
        #     })
        action = self.action_view_request_users_access()
        action['views'] = [(False, 'form')]
        ctx = action['context']
        ctx.update({
            'default_transfer_line_ids': [],
            'default_request_user_id': self.user_id.id,
            'default_share_option': self.share_option,
            'create': False,
        })
        action['context'] = ctx
        return action

    def validate_info(self):
        for rec in self:
            if not rec.document_ids and not rec.people_in_charge_ids:
                raise ValidationError(_("Please select at least one document or people in charge"))
            for user in rec.people_in_charge_ids:
                if not user.employee_id:
                    raise ValidationError(_("Can not find employee for %s") % user.name)

    def action_submit(self):
        self.validate_info()
        self.write({"state": "submitted"})

    def action_approve(self):
        self.write({"state": "approved"})

    def action_reject(self):
        self.write({"state": "rejected"})

    def action_cancel(self):
        self.write({"state": "canceled"})

    def _restore_or_rollback_approved_request(self):
        # self.write({"state": "submitted"})
        # do something to approved request
        # remove generated access requests/transfers
        if self.state == 'approved':
            request_sudo = self.sudo()
            has_approved_access = request_sudo.document_user_access_ids.filtered(lambda r: r.state == 'approved')
            has_completed_transfer = request_sudo.document_transfer_ids.filtered(lambda r: r.state == 'done')
            if has_approved_access or has_completed_transfer:
                raise UserError(_("The document request has been locked either by lending or by approving access."))
            if request_sudo.document_user_access_ids:
                request_sudo.document_user_access_ids._write({'state': 'draft'})
                request_sudo.document_user_access_ids.unlink()
            if request_sudo.document_transfer_ids:
                request_sudo.document_transfer_ids._write({'state': 'draft'})
                request_sudo.document_transfer_ids.unlink()
            self.write({"state": "submitted"})

    def unlink(self):
        for rec in self:
            if rec.state != 'draft':
                raise UserError(_("You can only delete a draft request !"))
        return super(DocumentUserAccessRequest, self).unlink()


