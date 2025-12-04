from odoo import fields, models, api, _


class DocumentHashQrMixin(models.AbstractModel):
    _name = 'document.hash.qr.mixin'
    _description = 'Document Hash QR Mixin'
    _action_view_xml_id = ''
    _action_report_xml_id = ''

    hash_qr_code = fields.Char(string='Hash QR Code', compute='_compute_hash_qr_code', store=True)

    @api.depends('create_uid')
    def _compute_hash_qr_code(self):
        action_id = self.env['ir.model.data']._xmlid_to_res_id(self._action_view_xml_id, raise_if_not_found=False)
        for record in self:
            record.hash_qr_code = self.env['security.hash.data'].create_hash_from_data({
                'res_model': record._name,
                'res_id': record.id,
                'action_id': action_id,
            })

    def _get_hash_qr_code_img(self):
        return self.env['security.hash.data'].create_qrcode_img_string(self.hash_qr_code)

    def _get_hash_qr_title(self):
        return self.display_name

    def action_view_hash_qr_code(self):
        action = self.env.ref(self._action_report_xml_id).report_action(self)
        return action