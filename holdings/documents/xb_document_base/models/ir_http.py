# -*- coding: utf-8 -*-
from odoo import models
from odoo.http import request


class IrHttp(models.AbstractModel):
    _inherit = 'ir.http'

    def session_info(self):
        info = super().session_info()
        if self.env.user._is_internal():
            trash_workspace_id = self.env['ir.model.data']._xmlid_to_res_id('xb_document_base.document_workspace_trash')
            # info["document_workspace_root_id"] = self.env['document.workspace'].search([
            #     ('parent_id', '=', False)
            # ], limit=1).id
            info["document_workspace_trash_id"] = trash_workspace_id
        return info
