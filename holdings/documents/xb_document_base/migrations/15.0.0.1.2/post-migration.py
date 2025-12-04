from odoo import api, SUPERUSER_ID


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    all_workspaces = env['document.workspace'].search([])
    all_workspaces._compute_all_readable_team_ids()
    all_workspaces._compute_all_readable_user_ids()
    all_workspaces._compute_all_readable_group_ids()
