
{
    'name': 'Project Task Team',
    'version': "1.0.0",
    'author': "XBoss",
    'website': 'https://xboss.com',
    'category': 'Project Task Team',
    'depends': [
        'xb_project',
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/project_task_team_security.xml',
        'views/project_views.xml',
        'views/project_task_team_views.xml'
    ],
    'post_init_hook': 'migrate_project'
}
