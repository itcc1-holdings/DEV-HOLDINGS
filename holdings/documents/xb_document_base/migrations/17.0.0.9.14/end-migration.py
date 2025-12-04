from odoo import api, SUPERUSER_ID
import logging
_logger = logging.getLogger(__name__)


def migrate(cr, version):
    migrate_sync_fields = [
            'write_team_ids',
            'read_team_ids',
            'write_user_ids',
            'read_user_ids',
            'write_group_ids',
            'read_group_ids',
        ]

    def _rewrite_access(workspace):
        rewrite_data = {}
        for field_name in migrate_sync_fields:
            if workspace[field_name]:
                rewrite_data[field_name] = [(4, _id) for _id in workspace[field_name].ids]
        # update illusion
        workspace._sync_illusion_document()
        # update documents
        workspace.document_ids.write(rewrite_data)
        # update child workspace
        for child in workspace.child_ids:
            child.write(rewrite_data)
            _rewrite_access(child)

    env = api.Environment(cr, SUPERUSER_ID, {})
    all_workspace = env['document.workspace'].search([('parent_id', '=', False)])
    for workspace in all_workspace:
        _rewrite_access(workspace)