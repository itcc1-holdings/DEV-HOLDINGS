from odoo import api, SUPERUSER_ID
from odoo.osv import expression


def delete_record(env, model, xmlid):
    rule = env.ref(xmlid, raise_if_not_found=False)
    if rule and rule._name == model:
        rule.unlink()


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    delete_record(env, 'ir.rule', 'xb_approvals.type_approval_user_line_comp_rule')
    delete_record(env, 'ir.rule', 'xb_approvals.request_approval_user_line_admin')
    delete_record(env, 'ir.rule', 'xb_approvals.approval_request_employee_manager_rule')
    delete_record(env, 'ir.rule', 'xb_approvals.team_approver_user_rule')
    delete_record(env, 'ir.rule', 'xb_approvals.approval_manager_rule')
    delete_record(env, 'ir.rule', 'xb_approvals.approver_officer_rule')
    delete_record(env, 'ir.model.access', 'xb_approvals.access_approval_employee_request')
    delete_record(env, 'ir.model.access', 'xb_approvals.access_approval_type_employee')
    delete_record(env, 'ir.model.access', 'xb_approvals.access_approval_type_manager')
    delete_record(env, 'ir.model.access', 'xb_approvals.access_type_approval_user_line_employee')
    delete_record(env, 'ir.model.access', 'xb_approvals.access_type_approval_user_line_admin')
    delete_record(env, 'ir.model.access', 'xb_approvals.access_request_approval_user_line_employee')
    delete_record(env, 'ir.model.access', 'xb_approvals.access_request_approval_user_line_admin')
    delete_record(env, 'ir.model.access', 'xb_approvals.access_approval_refuse_reason_wizard')
    delete_record(env, 'ir.model.access', 'xb_approvals.access_approval_request_public')
    delete_record(env, 'ir.model.access', 'xb_approvals.access_approval_request_portal')
    act_type = env.ref("xb_approvals.mail_act_approval", raise_if_not_found=False)
    if act_type:
        act_type.write({
            "name": "Approval",
            "category": "default",
            "icon": "fa-check-circle",
            "sequence": 4,
            "active": False
            })
    # Trigger the recompute of the approval request state
    env['approval.request'].search([])._compute_state()
