{
    'name': "CC1 Document",
    'name_vi_VN': "Bộ công cụ dành cho văn phòng",
    'description': """
    """,

    'author': "Xboss",
    'support': "support@xboss.com",
    'category': 'Operations/Office',
    'version': '3.24',

    # any module necessary for this one to work correctly
    'depends': [
        'tracking_manager',
        'xb_document_base',
        'xb_document_storage',
        'xb_office',
        'cc1_project',
        "xb_knowledge",
        "xb_binary_document_and_converter",
        "xb_approvals_configuration",
        "xb_qrcode_hash_data"
    ],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'security/ir_rule.xml',
        'security/document_user_access_request_rules.xml',

        'views/office_documentary.xml',
        'views/project_task.xml',
        'views/document_transfer.xml',
        'views/document_user_access.xml',
        'views/document_user_access_request.xml',
        'views/adjust_menus.xml',
        'views/document_workspace.xml',
        'views/document_document.xml',
        'views/document_share.xml',
        'views/document_tag.xml',
        'views/document_location.xml',

        'wizard/batch_document_owner_change_wizard_views.xml',

        'data/sequence.xml',
        'data/mail_activity_type_data.xml',
        'data/document_workspace_data.xml',
        'data/document_request_approval_config.xml',

        'report/report_office_documentary_list.xml',
        'report/office_documentary_report_views.xml',
        'report/mixin_hash_qr_code.xml',
        'report/document_location.xml',
        'report/document_document.xml',
        'report/document_workflow.xml',
        'report/document_transfer.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'cc1_document/static/src/**/*.js',
            'cc1_document/static/src/**/*.xml',
        ]
    },
    'installable': True,
    'license': 'Other proprietary'
}
