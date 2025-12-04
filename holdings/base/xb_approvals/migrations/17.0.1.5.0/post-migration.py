from odoo import api, SUPERUSER_ID
from odoo.osv import expression

def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    rule = env.ref('xb_approvals.approval_approver_manager', raise_if_not_found=False)
    if rule:
        rule.groups = [(3, env.ref('xb_approvals.group_approval_admin').id)]

    group = env.ref('xb_approvals.group_approval_team_leader', raise_if_not_found=False)
    if group:
        group.unlink()
