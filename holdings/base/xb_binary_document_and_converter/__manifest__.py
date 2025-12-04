# -*- coding: utf-8 -*-
{
    'name': 'Open Document and Converter (Xboss)',
    'version': '17.0.1.0.2',
    'category': 'Hidden',
    'summary': 'Xboss',
    'author': "Xboss",
    'support': "contact@xboss.com",
    'depends': [
        'base',
    ],
    'data': [
    ],
    # "external_dependencies": {
    #     "bin": ["libreoffice"],
    # },
    'assets': {
        'web.assets_backend': [
            'xb_binary_document_and_converter/static/src/core/file_viewer/file_model.js',
            'xb_binary_document_and_converter/static/src/core/**/*.xml',
        ],
    },
    'license': 'Other proprietary'
}
