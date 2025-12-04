from odoo import api, SUPERUSER_ID
from odoo.osv import expression


def delete_record(env, model, xmlid):
    rule = env.ref(xmlid, raise_if_not_found=False)
    if rule and rule._name == model:
        rule.unlink()


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    delete_record(env, 'ir.model.access', 'xb_approvals.access_approval_request_team_leader')
    delete_record(env, 'ir.model.access', 'xb_approvals.access_approval_request_type_team_leader')
    delete_record(env, 'ir.model.access', 'xb_approvals.access_approval_request_type_approver_team_leader')
    delete_record(env, 'ir.model.access', 'xb_approvals.access_approval_request_approver_team_leader')
    delete_record(env, 'ir.rule', 'xb_approvals.approval_request_manager')

