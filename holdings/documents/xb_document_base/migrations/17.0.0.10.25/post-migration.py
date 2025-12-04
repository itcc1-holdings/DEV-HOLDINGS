from odoo import api, SUPERUSER_ID

def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    env['document.workspace'].sudo().search([('code', '!=', False)])._compute_display_name()
