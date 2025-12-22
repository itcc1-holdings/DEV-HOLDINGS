from odoo import api, SUPERUSER_ID
from odoo.tools import split_every
import logging
_logger = logging.getLogger(__name__)


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})

    all_workspaces = env['document.workspace'].with_context(active_test=False).search([])
    for workspaces in split_every(300, all_workspaces.ids, env['document.workspace'].browse):
        workspaces._compute_all_readable_team_ids()
        workspaces._compute_all_readable_user_ids()
        workspaces._compute_all_readable_group_ids()
        env.cr.commit()

    all_documents = env['document.document'].with_context(active_test=False).search([
        ('is_illusion_folder', '=', False),
    ])
    for documents in split_every(300, all_documents.ids, env['document.document'].browse):
        documents._compute_all_readable_team_ids()
        documents._compute_all_readable_user_ids()
        documents._compute_all_readable_group_ids()
        env.cr.commit()
