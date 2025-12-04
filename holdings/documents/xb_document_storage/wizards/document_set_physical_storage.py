from odoo import models, fields, api, _
from odoo.addons.xb_base.exceptions import UserError


class DocumentsWizardSetPhysicalStorage(models.TransientModel):
    _name = 'document.wizard.set.physical.storage'
    _description = "Document Wizard: Set Physical Storage"

    document_id = fields.Many2one('document.document', string="Document", required=True)
    location_id = fields.Many2one('document.location', string="Storage Location", required=True,
        domain="[('type','=','internal')]")
    store_term = fields.Integer(string="Storage Term (year)", default=0, help="Set to 0 for permanent storage")

    def action_done(self):
        self.ensure_one()
        self.document_id._ensure_set_physical_document()
        self.document_id._set_physical_document(location=self.location_id, store_term=self.store_term)
