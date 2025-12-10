{
    'name': "Xboss Office",
    'name_vi_VN': "Bộ công cụ dành cho văn phòng",


    'description': """
    """,

    'author': "Xboss",
    'support': "support@xboss.com",
    'category': 'Productivity/Documents/Office',
    'version': '2.18',

    # any module necessary for this one to work correctly
    'depends': ['xb_document_base', 'hr', 'xb_attachment_preview', 'xb_document_storage', 'xb_web_approval'],

    # always loaded
    'data': [
        'views/office_documentary_type_views.xml',
        'views/office_documentary_views.xml',
        'views/menus.xml',
        'security/ir.model.access.csv',
        'security/module_security.xml',
        'data/office_document_type_data.xml',
        'data/document_workspace_data.xml',
        'data/action_approval_rule_data.xml',
        'data/cron.xml',
        'wizards/send_email_wizard_views.xml',
    ],
    'installable': True,
    'license': 'Other proprietary'
}
