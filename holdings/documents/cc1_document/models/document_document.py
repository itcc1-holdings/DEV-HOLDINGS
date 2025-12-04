from odoo import fields, models, api, _
from odoo.addons.xb_binary_document_and_converter.models.binary_converter import check_pdf_convertible
from werkzeug.urls import url_encode, url_join
from urllib.parse import quote

class DocumentDocument(models.Model):
    _inherit = ['document.document', 'document.hash.qr.mixin']
    _name = 'document.document'

    _action_view_xml_id = 'cc1_document.document_document_action_quick_view'
    _action_report_xml_id = 'xb_document_base.action_report_document_document_qr_code'

    def _compute_previewable_with_pdf(self):
        for rec in self:
            rec.previewable_with_pdf = check_pdf_convertible(rec.mimetype)

    def _get_document_quick_preview_link(self):
        if self.is_illusion_folder:
            return ''
        if self.type == 'url':
            return self.url
        if self._is_image_previewable_file():
            return self._get_image_quick_preview_link()
        elif self._is_text_previewable_file():
            return self._get_text_quick_preview_link()
        elif self._is_pdf_previewable_file():
            return self._get_pdf_quick_preview_link()
        elif self._is_convertible_pdf_previewable_file():
            return self._get_convertible_pdf_quick_preview_link()
        return ''

    def _is_image_previewable_file(self):
        return self.mimetype and self.mimetype.startswith('image/')

    def _is_text_previewable_file(self):
        return self.mimetype and self.mimetype.startswith('text/')

    def _is_pdf_previewable_file(self):
        return self.mimetype and self.mimetype.startswith('application/pdf')

    def _is_convertible_pdf_previewable_file(self):
        return self.previewable_with_pdf

    def _get_image_quick_preview_link(self):
        return f'{self.get_base_url()}/web/image/{self.attachment_id.id}?filename={self.name}'

    def _get_text_quick_preview_link(self):
        return f'{self.get_base_url()}/web/content/{self.attachment_id.id}?filename={self.name}'

    def _get_pdf_quick_preview_link(self):
        content_url = quote(f'{self.get_base_url()}/web/content/{self.attachment_id.id}?filename={self.name}', safe='')
        return f'{self.get_base_url()}/web/static/lib/pdfjs/web/viewer.html?file={content_url}'

    def _get_convertible_pdf_quick_preview_link(self):
        content_url = quote(f'{self.get_base_url()}/web/office/convert_pdf/{self.attachment_id.id}?filename={self.name}', safe='')
        return f'{self.get_base_url()}/web/static/lib/pdfjs/web/viewer.html?file={content_url}#pagemode=none'

    # override, return hash qr code img
    def _get_qr_code_value(self):
        if self.is_illusion_folder:
            return self.illusion_folder_id._get_hash_qr_code_img()
        return self._get_hash_qr_code_img()

    def _prepare_init_location_history_data(self, location):
        return {
            'type': 'receive',
            'document_id': self.id,
            'date': fields.datetime.now(),
            'user_id': self.env.user.id,
            'sender_id': False,
            'receiver_id': self.env.user.partner_id.id,
            'location_src_id': self.env['ir.model.data']._xmlid_to_res_id('xb_document_storage.default_document_external_location'),
            'location_dst_id': location.id,
        }

    def _put_to_storage_location(self, location):
        """
            Put a document to a location in storage, if the document is not already
            in storage. This is an internal method, it is not meant to be called
            directly.

            :param location: The location to put the document in storage.
            :type location: document.location
        """
        
        if not self.location_id and self.storage_status == 'no':
            init_data = self._prepare_init_location_history_data(location)
            self.env['document.location.history'].create(init_data)
            self._update_storage_info_from_history()

    def _tm_track_create_unlink(self, mode):
        if mode == 'create':
            self = self.filtered(lambda rec: not rec.is_illusion_folder)
        return super(DocumentDocument, self)._tm_track_create_unlink(mode)
