
from odoo import models, fields, api, _


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    document_qr_tranfer_data_format = fields.Text(related='company_id.document_qr_tranfer_data_format', readonly=False, string="Documents have QR transfer data")
    # max_size_limit = fields.Integer(string="Max size limit upload",config_parameter='xb_documents.max_size_limit',)
    # max_fileupload_size = fields.Integer(string="Max size limit upload",config_parameter='document.max_fileupload_size',)
    # document_upload_supports = fields.Char(config_parameter='xb_documents.document_upload_supports')