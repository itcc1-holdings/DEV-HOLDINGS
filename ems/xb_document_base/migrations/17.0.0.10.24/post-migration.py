from odoo import api, SUPERUSER_ID

def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    env['document.document'].sudo().search([
        ('is_illusion_active', '=', False),
        ('illusion_folder_id', '!=', False),
        ('active', '=', False),
    ]).mapped('illusion_folder_id')._write({'active': False})
