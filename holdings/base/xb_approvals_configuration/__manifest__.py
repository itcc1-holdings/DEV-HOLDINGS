{
    "name": "Odoo Approval Configuration",
    "version": "17.0.1.1.1",
    "category": "Approvals",
    "author": "XBoss",
    "license": "OPL-1",
    "depends": ["base_sparse_field", "xb_approvals"],
    "data": [
        # Security
        "security/ir.model.access.csv",
        "security/security.xml",
        # Wizards
        "wizard/cancel_approval_views.xml",
        "wizard/change_approver_views.xml",
        # Views
        "views/multi_approval_type_views.xml",
        "views/multi_approval_views.xml",
        # Add actions after all views.
        # Add menu after actions.
        # Wizards
        "wizard/request_approval_views.xml",
        "wizard/rework_approval_views.xml",
        "wizard/test_approval_views.xml",
    ],
    "images": ["static/description/banner.gif"],
    "test": [],
    "demo": [],
    "installable": True,
    "application": True,
    "uninstall_hook": "uninstall_hook",
}
