{
    'name': 'Microsoft Contact Sync',
    'version': '17.0.1.0.0',
    'category': 'Extra Tools',
    'summary': 'Sync Microsoft Contacts for specific users using Client Credentials',
    'description': '''
        Microsoft Contact Sync module that provides:
        - Inherits from microsoft_office_base configuration
        - Sync contacts for specific selected users
        - Contact synchronization with Microsoft Graph API
        - Smart button to view synced contacts
    ''',
    'depends': ['microsoft_office_base', 'contacts'],
    "data": [
        "data/cron_data.xml",
        "security/ir.model.access.csv",
        "views/microsoft_user_config_views.xml",
        "views/res_partner_views.xml",
        "wizards/microsoft_contact_wizard.xml"
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
    'external_dependencies': {
        'python': ['requests'],
    },
}
