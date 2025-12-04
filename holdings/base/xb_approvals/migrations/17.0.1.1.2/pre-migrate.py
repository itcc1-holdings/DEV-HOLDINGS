from odoo.tools.sql import rename_column, drop_constraint, column_exists

def migrate(cr, version):
    type_table = 'approval_request_type'
    request_table = 'approval_request'
    drop_constraint(cr, type_table, "mimimum_approvals_check")
    if column_exists(cr, type_table, 'mimimum_approvals'):
        rename_column(cr, type_table, 'mimimum_approvals', 'minimum_approvals')
    if column_exists(cr, request_table, 'mimimum_approvals'):
        rename_column(cr, request_table, 'mimimum_approvals', 'minimum_approvals')
    cr.execute(r"""
        UPDATE ir_model_fields
        SET tracking = 0
        where name = 'mimimum_approvals'
        AND model = 'approval.request.type'
    """)
