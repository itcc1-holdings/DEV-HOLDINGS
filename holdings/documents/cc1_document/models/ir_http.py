# -*- coding: utf-8 -*-
from odoo import models
from odoo.http import request

class IrHttp(models.AbstractModel):
    _inherit = 'ir.http'

    def session_info(self):
        info = super().session_info()
        if self.env.user._is_internal():
            info["document_workspace_knowledge"] = self.env['ir.model.data']._xmlid_to_res_id("cc1_document.document_workspace_knowledge"),
        return info
