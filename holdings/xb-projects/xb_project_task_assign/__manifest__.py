
{
    'name': 'Project Assign Task',
    'version': "17.0.0.1.0",
    'author': "XBoss",
    'website': 'https://git.e300.vn/xboss/project',
    'category': 'Project Assign Task',
    'depends': [
        'xb_project'
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'views/project_views.xml',
        'views/project_task_views.xml',
        'wizard/task_next_stage_views.xml',
    ],
    'license': 'LGPL-3'
}
