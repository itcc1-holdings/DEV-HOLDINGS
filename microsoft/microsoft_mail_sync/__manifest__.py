{
    "name": "Microsoft Mail Sync",
    "version": "17.0.1.0.0",
    "category": "Extra Tools",
    "summary": "Sync Microsoft Mail for specific users using Client Credentials",
    "description": """
        Microsoft Mail Sync module that provides:
        - Inherits from microsoft_office_base configuration
        - Sync emails for specific selected users
        - Email synchronization with Microsoft Graph API
        - Smart button to view synced emails
    """,
    "depends": ["microsoft_office_base", "mail"],
    "data": [
        "security/ir.model.access.csv",
        "data/cron_data.xml",
        "views/mail_message_views.xml",
        "views/microsoft_user_config_views.xml",
        "wizards/microsoft_mail_wizard.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
    "license": "LGPL-3",
    "external_dependencies": {
        "python": ["requests"],
    },
}
