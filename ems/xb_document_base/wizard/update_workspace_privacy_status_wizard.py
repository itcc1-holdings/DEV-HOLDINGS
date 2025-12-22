from odoo import fields, models, api, _


class DocumentUpdateWorkspacePrivacyStatusWizard(models.TransientModel):
    _name = 'document.update.workspace.privacy.status.wizard'
    _description = 'Document Update Workspace Privacy Status Wizard'

    workspace_id = fields.Many2one('document.workspace', string='Workspace')
    privacy_status = fields.Selection([
        ('private', 'Private'),
        ('normal', 'Normal')], string='Privacy Status')
    apply_recursively = fields.Boolean(string='Apply Recursively', default=True)

    def action_apply(self):
        self.ensure_one()
        is_private = self.privacy_status == 'private'
        self.workspace_id._update_privacy_status(is_private)
        if self.apply_recursively:
            self.workspace_id.recursive_child_ids._update_privacy_status(is_private)