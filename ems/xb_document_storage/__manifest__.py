{
    'name': 'Document Storage (Xboss)',
    'version': '17.0.1.6.8',
    'category': 'Productivity/Documents/Storage',
    'depends': [
        'xb_document_base'
    ],
    'external_dependencies': {
        'python': ['qrcode']
    },
    'data': [
        'security/document_security.xml',
        'security/ir.model.access.csv',
        'data/document_data.xml',
        'data/actions.xml',
        'views/document_tag_category.xml',
        'views/document_tag.xml',
        'views/document_location.xml',
        'views/document_location_history.xml',
        'views/document_transfer.xml',
        'views/document_document.xml',
        'views/document_transfer_line.xml',
        'views/res_config_settings.xml',
        'wizards/document_set_done_transfer.xml',
        'wizards/document_set_physical_storage.xml',
    ],
    'license': 'Other proprietary',
    'assets': {
        'web.assets_backend': [
            'xb_document_storage/static/src/document/document_entity.js',
            'xb_document_storage/static/src/document_sidebar/sidebar.js',
            'xb_document_storage/static/src/xml/*.xml',
        ],
    },
}
