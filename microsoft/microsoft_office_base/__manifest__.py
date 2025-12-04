{
    "name": "Microsoft Office Base",
    "version": "17.0.1.0.0",
    "category": "Extra Tools",
    "summary": "Base configuration for Microsoft Office integration with Client Credentials",
    "description": '''
        Microsoft Office Base module that provides:
        - Client Credentials authentication for Microsoft Graph API
        - User configuration management (email, Odoo user, Microsoft user ID)
        - Base sync functionality for other Microsoft Office modules
        - Centralized configuration and authentication
    ''',
    'depends': ['base', 'hr', 'mail'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/microsoft_client_credentials_views.xml',
        'views/microsoft_user_config_views.xml',
        'data/cron_data.xml',
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
    "license": "LGPL-3",
    "external_dependencies": {
        "python": ["requests"],
    },
}
