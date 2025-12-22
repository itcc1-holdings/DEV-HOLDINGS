from odoo import fields, models, api, _


class DocumentUpdateWizard(models.Model):
    _name = 'document.update.wizard'
    _description = 'Document Update Wizard'

    document_ids = fields.Many2many('document.document', string='Documents', context={'active_test': False})
    new_owner_id = fields.Many2one('res.users', string='Owner')

    def _update_owner(self, document_ids):
        to_changes = document_ids.filtered(lambda d: d.user_can_write and d.owner_id != self.new_owner_id)
        to_changes.write({'owner_id': self.new_owner_id.id})
        folder_documents = document_ids.filtered(lambda d: d.is_illusion_folder)
        for folder in folder_documents:
            folder.illusion_folder_id.write({'owner_id': self.new_owner_id.id})
            self._update_owner(folder.illusion_folder_id.document_ids)

    def action_update_document_owner(self):
        self.ensure_one()
        self._update_owner(self.document_ids)