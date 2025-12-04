{
    'name': 'Project Issue',
    'version': '17.0.0.1.1',
    'author': "XBoss",
    'category': 'Project',
    'summary': 'Project Issue',
    'website': 'https://git.e300.vn/xboss/project',
    'depends': [
        'project'
    ],
    'data': [
        'security/project_issue_security.xml',
        'security/ir.model.access.csv',
        'data/mail_message_subtype_data.xml',
        'data/helpcentral_help_data.xml',
        'data/decimal_precision_data.xml',
        'report/project_issue_report_views.xml',
        'views/project_issue_views.xml',
        'views/project_project_views.xml',
        'views/project_task_view.xml',
        'views/res_partner_views.xml',
        'views/res_config_settings_view.xml',
    ],
    'demo': [
        'data/project_issue_demo.xml'
    ],
    'application': True,
    'license': 'LGPL-3'
}
