from odoo import models, fields, api, _
from odoo.addons.xb_base.exceptions import ValidationError, UserError


class DocumentAccessMixin(models.AbstractModel):
    _name = 'document.access.mixin'
    _description = 'Document Access Mixin'

    access_user_ids = fields.Many2many('res.user.access', string='Access Users', tracking=True)
    access_group_ids = fields.Many2many('res.groups.access', string='Access Team', tracking=True)

    user_access_read_ids = fields.Many2many('res.users', string="Users with access read", compute="_compute_document_access", store=True)
    user_access_write_ids = fields.Many2many('res.users', string="Users with access write", compute="_compute_document_access", store=True)

    users_access_computed_ids = fields.Many2many('res.users', compute="_compute_users_access_computed_ids")
    groups_access_computed_ids = fields.Many2many('document.permission.group', compute="_compute_groups_access_computed_ids")

    @api.depends("access_user_ids")
    def _compute_users_access_computed_ids(self):
        for rec in self:
            rec.users_access_computed_ids = rec.access_user_ids.mapped('user_ids').ids

    @api.depends("access_group_ids")
    def _compute_groups_access_computed_ids(self):
        for rec in self:
            rec.groups_access_computed_ids = rec.access_group_ids.mapped('group_ids').ids

    @api.depends('access_group_ids', 'access_user_ids', 'access_group_ids.group_ids', 'access_group_ids.group_ids.users', 'access_group_ids.group_ids', 'access_group_ids.group_ids.users')
    def _compute_document_access(self):
        for rec in self:
            user_access_read_ids = []
            user_access_write_ids = []
            if rec.access_group_ids:
                user_access_read_ids += rec.access_group_ids.filtered(lambda x: x.share_option == 'reader').mapped('group_ids').mapped('users').ids
                user_access_write_ids += rec.access_group_ids.filtered(lambda x: x.share_option == 'writer').mapped('group_ids').mapped('users').ids
            if rec.access_user_ids:
                user_access_read_ids += rec.access_user_ids.filtered(lambda x: x.share_option == 'reader').mapped('user_ids').ids
                user_access_write_ids += rec.access_user_ids.filtered(lambda x: x.share_option == 'writer').mapped('user_ids').ids
            rec.user_access_read_ids = [(6,0, user_access_read_ids)]
            rec.user_access_write_ids = [(6,0, user_access_write_ids)]

    def check_document_allow_access(self, access):
        result = True
        for group in self.access_group_ids.mapped('group_ids'):
            if self.env.user.id in group.users.ids and group[access] == True:
                result = False
                break
        if self.owner_id.id == self.env.user.id or self.user_has_groups('document.group_document_manager'):
            result = False
        return result

    def raise_document_allow_access(self, access):
        addition_message = ""
        for doc in self:
            result = doc.check_document_allow_access(access)
            if result == True:
                addition_message += _("\tDocument: ") + ("%s\n" % doc.name)
        if addition_message:
            error_message = _("You dont have permission to access permission\n")
            if len(self) >= 2:
                error_message += addition_message 
            raise UserError(_(error_message))

    def write(self, vals):
        result = super(DocumentAccessMixin, self).write(vals)
        for rec in self:
            if len(rec.access_user_ids.filtered(lambda x: x.share_option == 'writer')) > 1:
                raise UserError(_("Duplicate share option"))
            if len(rec.access_user_ids.filtered(lambda x: x.share_option == 'reader')) > 1:
                raise UserError(_("Duplicate share option"))
            if len(rec.access_group_ids.filtered(lambda x: x.share_option == 'writer')) > 1:
                raise UserError(_("Duplicate share option"))
            if len(rec.access_group_ids.filtered(lambda x: x.share_option == 'reader')) > 1:
                raise UserError(_("Duplicate share option"))
        return result