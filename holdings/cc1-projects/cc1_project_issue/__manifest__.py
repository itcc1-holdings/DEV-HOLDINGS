{
    'name': 'CC1 Project Issue',
    'version': "17.0.0.2.5",
    'author': "XBoss",
    'website': 'https://git.e300.vn/xboss/cc1',
    'category': 'CC1 Project',
    'depends': [
        'cc1_project',
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/ir_rules.xml',
        'data/ir_sequence.xml',
        'data/project.xml',
        'views/project_project.xml',
        'views/project_task_team.xml',
        'views/project_task_type.xml',
        'views/project_issue_category.xml',
        'views/project_issue_views.xml',
        'wizard/issue_next_stage_wizard.xml',
    ],
    'license': 'LGPL-3'
}
