from odoo import models, fields, api, _
from odoo.addons.xb_base.exceptions import UserError
from ..models.common import DOCUMENTS_OPERATION_TYPES, DOCUMENTS_LOCATION_TYPES


class DocumentsWizardSetDoneTransfer(models.TransientModel):
    _name = 'document.wizard.set.done.transfer'
    _description = "Document Wizard: Set Done Transfer"

    transfer_ids = fields.Many2many('document.transfer', string="Transfers", required=True)
    location_id = fields.Many2one('document.location', string="Storage Location", required=False)
    location_readonly = fields.Boolean(default=False)
    location_required = fields.Boolean(default=False)
    message = fields.Text(readonly=True)

    @api.onchange('transfer_ids')
    def _onchange_transfers(self):
        message = False
        # Default location to wizard:
        location_domain = [('type','!=',DOCUMENTS_LOCATION_TYPES[2][0])]
        default_external_location_id = self.env['ir.model.data']._xmlid_to_res_id('xb_document_storage.default_document_external_location')
        # Required
        if any(not l.location_dst_id for l in self.transfer_ids.mapped('line_ids')):
            # Any line is missing destination location
            # then require to select one
            self.location_required = True
            message = _("Some transfer lines have missing destination location, you need to select one.")
        # Default
        dst_locations = self.transfer_ids.mapped('line_ids.location_dst_id')
        if len(dst_locations) == 1:
            self.location_id = dst_locations[0]
        # Readonly and Domain
        types = self.transfer_ids.mapped('type')
        if all(t in ('lend', 'destroy') for t in types):
            # Only lend or destroy
            location_domain = [('id', '=', default_external_location_id)]
            if self.location_id and self.location_id.id == default_external_location_id:
                self.location_readonly = True
                if all(t == 'destroy' for t in types):
                    message = _("When you destroy documents, those will be archived and you can not see them on document library anymore.\nClick 'Done' to finish.")
                else:
                    message = _("For document lend and destroy, you don't need to select destination location.")
        elif all(t == 'return' for t in types):
            # Return
            location_domain = [('type', '=', DOCUMENTS_LOCATION_TYPES[0][0])]
        self.message = message
        return {'domain': {'location_id': location_domain}}

    def action_done(self):
        self.ensure_one()
        self.transfer_ids._action_done(self.location_id)
