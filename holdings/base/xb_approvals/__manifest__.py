{
    'name': "Approvals",
    'license': 'LGPL-3',
    'author': "Xboss",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/tvtma/odoo/blob/14.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Human Resources/Approvals',
    'version': '1.5.3',

    # any module necessary for this one to work correctly
    'depends': ['hr', 'product'],

    # always loaded
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/mail_activty_type_data.xml',
        'data/ir_sequence_data.xml',
        'views/approval_product_line_views.xml',
        'views/approval_request_type_views.xml',
        'views/approval_request_views.xml',
        'wizard/approval_request_confirm_wizard_views.xml',
        'views/root_menu.xml',
        'views/res_config_settings_views.xml',
    ],
    'installable': True,
    'application': True,
    'post_init_hook': 'post_init_hook',
    'assets': {
        'web.assets_backend': [
            'xb_approvals/static/src/**/*',
        ],
        'web.assets_tests': [
            'xb_approvals/static/tests/tours/**/*',
        ],
        'web.tests_assets': [
            'xb_approvals/static/tests/helpers/**/*',
        ],
        'web.qunit_suite_tests': [
            'xb_approvals/static/tests/**/*tests.js',
        ],
    },
}
