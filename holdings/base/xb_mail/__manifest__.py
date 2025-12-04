{
    "name": "Mail",
    "version": "1.3",
    "category": "Tools",
    "summary": "Mail",
    "description": """
        Mail
    """,
    "depends": ["mail"],
    "data": [
        'views/mail_template.xml',
        'wizard/mail_compose_message.xml',
    ],
    "assets": {
        "web.assets_backend": [
            "xb_mail/static/src/web/**",
            ('replace', 'mail/static/src/core/web/activity_menu.js', 'xb_mail/static/src/mail/activity_menu.js'),
        ],
    },
    'license': 'LGPL-3',
}
