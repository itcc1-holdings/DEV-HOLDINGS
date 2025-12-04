{
    'name': 'Project Xboss',
    'version': "17.0.0.2.4",
    'author': "XBoss",
    'website': 'https://git.e300.vn/xboss/project',
    'category': 'Project Management',
    'depends': [
        'project',
        'xb_base',
    ],
    'description': "Module support Create Task in Project",
    'data': [
        'data/mail_template.xml',
        'security/ir.model.access.csv',
        'security/project_security.xml',
        'report/worklog_report.xml',
        'views/project_views.xml',
    ],
    'installable': True,
    'license': 'LGPL-3'
}
