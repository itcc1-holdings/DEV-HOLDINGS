{
    'name': 'Web Approvals',
    'version': '0.1.0',
    'category': 'Extra Tools',
    'summary': 'Web Approvals',
    'description': """
Web Approvals
    """,
    'author': 'XBoss',
    'depends': ['web', 'mail'],
    'data': [
        'data/mail_templates.xml',
        'data/mail_activity_type_data.xml',
        'security/ir.model.access.csv',
        'security/security.xml',
        'views/action_approval_views.xml'
    ],
    'installable': True,
    'assets': {
        'web.assets_backend': [
            'xb_web_approval/static/src/**/*',
        ],
    },
    'license': 'Other proprietary'
}
