from odoo import models, api, _
from odoo.exceptions import UserError

class DocumentWorkspace(models.Model):
    _inherit = ['document.workspace', 'document.hash.qr.mixin']
    _name = 'document.workspace'
    _action_view_xml_id = 'cc1_document.document_workspace_action_quick_view'
    _action_report_xml_id = 'cc1_document.action_report_document_workspace_qr_code'

    @api.ondelete(at_uninstall=False)
    def _unlink_except_knowledge_workspace(self):
        knowledge_workspace = self.env.ref('cc1_document.document_workspace_knowledge', raise_if_not_found=False)
        if knowledge_workspace and knowledge_workspace in self:
            raise UserError(_('You cannot delete the knowledge workspace.'))
