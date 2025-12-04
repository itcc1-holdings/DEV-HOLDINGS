from odoo import api, SUPERUSER_ID
import logging
_logger = logging.getLogger(__name__)


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    env['ir.attachment'].with_context(active_test=False).search([
        ('document_ids', '!=', []),
    ])._compute_binding_document_id()
