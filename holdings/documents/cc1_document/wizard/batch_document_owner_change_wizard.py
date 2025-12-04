from odoo.osv import expression
from odoo import fields, models, api, _
from odoo.exceptions import UserError

class BatchDocumentOwnerChangeWizard(models.TransientModel):
    _name = "batch.document.owner.change.wizard"
    _description = "Batch Document Owner Change"

    old_owner_id = fields.Many2one('res.users', string="Old Owner", required=True)
    new_owner_id = fields.Many2one('res.users', string="New Owner", required=True)
    include_trash = fields.Boolean(string="Include Documents in Trash", default=True,
        help="If checked, documents in trash will also be included when changing owner")
    notification_message = fields.Html(string="Notification Message", compute="_compute_notification_message")

    @api.constrains('old_owner_id', 'new_owner_id')
    def _check_different_owners(self):
        for rec in self.filtered(lambda w: w.old_owner_id and w.new_owner_id):
            if rec.old_owner_id == rec.new_owner_id:
                raise UserError(_("The old owner and new owner must be different."))

    @api.depends('old_owner_id', 'new_owner_id', 'include_trash')
    def _compute_notification_message(self):
        for rec in self:
            if not rec.old_owner_id or not rec.new_owner_id:
                rec.notification_message = ''
                continue

            workspaces, documents = rec._get_workspaces_and_documents()
            message = _('<p>This action will change the owner of all documents and folders from <b>%s</b> to <b>%s</b>, including:</p>') % (
                rec.old_owner_id.name,
                rec.new_owner_id.name
            )
            items = []
            if len(workspaces) > 0:
                items.append(_('<li><b>%d</b> folder(s)</li>') % len(workspaces))
            if len(documents) > 0:
                items.append(_('<li><b>%d</b> document(s)</li>') % len(documents))

            if items:
                message += '<ul>%s</ul>' % ''.join(items)
            else:
                message += _('<i class="text-danger">No changes will be made</i>')
            rec.notification_message = message

    def _get_workspaces_and_documents(self):
        self.ensure_one()
        domain = [('owner_id', '=', self.old_owner_id.id)]
        if self.include_trash:
            domain = expression.AND([domain, [('active', 'in', [True, False])]])
        workspaces = self.env['document.workspace'].search(domain)
        domain_document = expression.AND([domain, [('is_illusion_folder', '=', False)]])
        documents = self.env['document.document'].sudo().search(domain_document)
        return [workspaces, documents]

    def action_change_owner(self):
        self.ensure_one()
        workspaces, documents = self._get_workspaces_and_documents()
        if not documents and not workspaces:
            raise UserError(_('No changes will be made'))

        values = {'owner_id': self.new_owner_id.id}
        workspaces.write(values)
        documents.write(values)
        return {'type': 'ir.actions.client', 'tag': 'reload'}