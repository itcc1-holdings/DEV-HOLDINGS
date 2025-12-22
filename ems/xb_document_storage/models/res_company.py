from odoo import fields, models, api, _

QR_TRANFER_DATA_FORMAT = """
{
    "name": record.name,
    "receiver": record.receiver_id.name or '...',
}
"""



class ResCompany(models.Model):
    _inherit = 'res.company'

    document_qr_tranfer_data_format = fields.Text(string="Qr Tranfer Data Format", default=QR_TRANFER_DATA_FORMAT)