from odoo import models, api, _, fields
from odoo.exceptions import UserError


class DocumentUserAssess(models.Model):
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'code'
    _name = 'document.user.access'
    _description = 'Document User Access'

    code = fields.Char(string="Code")
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('revoked', 'Revoked'),
    ], default='draft')
    document_id = fields.Many2one('document.document', string="Document")
    owner_id = fields.Many2one('res.users', string="Owner", related='document_ids.owner_id', store=True)
    document_ids = fields.Many2many('document.document',
        'document_user_access_document_rel',
        'document_user_access_id',
        'document_id',
        )
    is_owner = fields.Boolean(compute='_compute_is_owner')
    workspace_id = fields.Many2one('document.workspace', string="Workspace")
    request_user_id = fields.Many2one('res.users', string="Request User")
    user_ids = fields.Many2many('res.users', string="Users")
    share_option = fields.Selection([
        ('reader', 'Viewer'),
        ('writer', 'Editor')],
        string='Share as', default='writer')
    approved_date = fields.Datetime(string="Approved Date")
    expiry_date = fields.Datetime(string="Expiry Date")

    @api.depends_context('uid')
    @api.depends('owner_id')
    def _compute_is_owner(self):
        for rec in self:
            rec.is_owner = rec._check_adjust_access_right(raise_if_error=False)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if 'code' not in vals:
                new_code = self.env['ir.sequence'].next_by_code('document.user.access') or '/'
                vals['code'] = new_code
        return super().create(vals_list)

    def confirm_user_request_access(self):
        """
        Confirm a user request access by setting the state to 'approved'
        and applying the access control specified in the request.
        """
        for request in self:
            request._apply_approved_access()

    def reject_user_request_access(self):
        """
        Confirm a user request access by setting the state to 'approved'
        and applying the access control specified in the request.
        """
        for request in self:
            request._reject_access()

    def revoke_user_request_access(self):
        """
        Confirm a user request access by setting the state to 'approved'
        and applying the access control specified in the request.
        """
        for request in self:
            request._revoke_approved_access()

    def _check_adjust_access_right(self, raise_if_error=True):
        if self.env.is_admin():
            return True
        if self.env.user.has_group('xb_document_base.document_group_user'):
            return True
        if len(self.document_ids.mapped('owner_id')) == 1 and self.env.user == self.owner_id:
            return True
        if not raise_if_error:
            return False
        raise UserError(_('You are not allowed to approve this request.'))

    def _grant_access(self):
        """
        Grant access to the specified users for the documents associated with
        the user access request.
        """
        for document in self.document_ids:
            access_field_name = 'write_user_ids' if self.share_option == 'writer' else 'read_user_ids'
            document.write({access_field_name: [[4, user.id] for user in (self.user_ids + self.request_user_id)]})

    def _set_rejected(self):
        self.write({'state': 'rejected'})

    def _reject_access(self):
        if self._check_adjust_access_right():
            self._set_rejected()

    def _revoke_access(self):
        """
        Revoke access to the specified users for the documents associated with
        the user access request.
        """
        for document in self.document_ids:
            access_field_name = 'write_user_ids' if self.share_option == 'writer' else 'read_user_ids'
            document.write({access_field_name: [[3, user.id] for user in (self.user_ids + self.request_user_id)]})

    def _set_approved(self):
        self.write({'state': 'approved', 'approved_date': fields.Datetime.now()})

    def _apply_approved_access(self, raise_if_error=True):
        """
        Apply the approved access permissions to the documents.

        For each document associated with the user access request, this method
        updates the access control list based on the share option. If the share
        option is 'writer', the users are added to the 'write_user_ids' field,
        otherwise they are added to the 'read_user_ids' field. The users added
        include both the specified users and the requesting user.
        """
        if self._check_adjust_access_right(raise_if_error):
            self._set_approved()
            self._grant_access()

    def _set_revoked(self):
        self.write({'state': 'revoked'})

    def _revoke_approved_access(self):
        if self._check_adjust_access_right():
            self._set_revoked()
            self._revoke_access()
