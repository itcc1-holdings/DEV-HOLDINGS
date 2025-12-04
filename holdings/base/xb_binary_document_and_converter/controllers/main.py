import base64
import logging
import hashlib
import werkzeug
import werkzeug.exceptions
import werkzeug.utils
import werkzeug.wrappers
import werkzeug.wsgi
from werkzeug.test import Client
from werkzeug.wrappers import BaseResponse
from werkzeug.datastructures import Headers
from werkzeug.exceptions import Forbidden
from werkzeug import urls
import mimetypes

from odoo import api, models, fields, http
from odoo.service import db, security
from odoo.tools import consteq,pycompat
from odoo.tools.mimetypes import guess_mimetype
# from odoo.addons.xb_binary_converter.models.multi_converter import convert_multiple_file
from ..models.binary_converter import convert_multiple_file
from odoo.http import request, Response
from odoo.exceptions import AccessError, UserError
from odoo.tools import file_open, file_path, replace_exceptions, str2bool

_logger = logging.getLogger(__name__)


class PreviewAsPDF(http.Controller):

    @http.route(['/web/office/convert_pdf',
                 '/web/office/convert_pdf/<int:id>',
                 '/web/office/convert_pdf/<string:xml_id>'],
                type='http', auth='public')
    def get_preview_as_pdf(self, id=None, model='ir.attachment', xml_id=None, url=None, download=False, access_token=None, dbname=None):

        env = request.env

        with replace_exceptions(UserError, by=request.not_found()):
            record = request.env['ir.binary']._find_record(xml_id, model, id and int(id), access_token)
            stream = request.env['ir.binary']._get_stream_from(record, 'raw', None, 'name', None)
            if request.httprequest.args.get('access_token'):
                stream.public = True

        send_file_kwargs = {'as_attachment': str2bool(download)}
        content = stream.read()
        converted_content, converted_filename = convert_multiple_file(binary=content,
                                                                            mimetype=stream.mimetype or guess_mimetype(content or b''),
                                                                            filename=stream.download_name,
                                                                            format='binary',
                                                                            mime_export='pdf',
                                                                            converted_filename=True)
        # set stream type as `data`
        stream.type = 'data'
        stream.data = converted_content
        stream.download_name = converted_filename
        stream.size = len(converted_content)
        res = stream.get_response(**send_file_kwargs)
        res.headers['Content-Security-Policy'] = "default-src 'none'"
        return res
