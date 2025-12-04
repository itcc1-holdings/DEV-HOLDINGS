from odoo import models, fields, api, _


class IrUiView(models.Model):
    _inherit = 'ir.ui.view'

    def _validate_tag_button(self, node, name_manager, node_info):
        super()._validate_tag_button(node, name_manager, node_info)
        web_approval = node.get('web_approval')
        if web_approval is not None:
            if self.type != 'form':
                self._raise_view_error(_('Attribute web_approval can only be set on form views'), node)
            if web_approval not in ('True', 'False'):
                self._raise_view_error(_('Attribute web_approval can only be set to True or False'), node)

        
