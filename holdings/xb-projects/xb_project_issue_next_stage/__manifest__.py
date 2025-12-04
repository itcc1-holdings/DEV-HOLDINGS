{
    'name': 'Issue Next Stage',
    'version': '17.0.0.0.0',
    'category': 'Project',
    'website': 'https://xboss.com',
    'depends': [
        'xb_project_issue',
        'xb_project_task_assign',
        'xb_project_stage_state',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/project_issue_views.xml',
        'wizard/issuse_next_stage_views.xml'
    ],
    'auto_install': False,
    'license': 'LGPL-3'
}
