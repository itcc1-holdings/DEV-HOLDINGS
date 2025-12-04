from odoo import fields, models, api, _


class DocumentLocation(models.Model):
    _inherit = ['document.location', 'document.hash.qr.mixin']
    _name = 'document.location'
    _action_view_xml_id = 'xb_document_storage.action_document_location'
    _action_report_xml_id = 'cc1_document.action_report_document_location_qr_code'
