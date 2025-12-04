{
    'name': 'Microsoft Planner Sync',
    'version': '17.0.1.0.0',
    'category': 'Extra Tools',
    'summary': 'Synchronize Microsoft Planner tasks with Odoo projects and tasks',
    'description': '''
        Microsoft Planner Sync module that provides:
        - Bidirectional synchronization between Microsoft Planner and Odoo
        - Task management with Microsoft Planner integration
        - Project planning and task assignment
        - Real-time updates and notifications
        - User mapping between Odoo and Microsoft accounts
        - Automated sync with configurable intervals
        
        Features:
        - Create/update/delete tasks in both systems
        - Sync task assignments and due dates
        - Handle task status changes
        - Manage task categories and priorities
        - Track sync history and errors
        - Support for multiple planners and projects
        
        Requires Microsoft Office Base module for authentication and user configuration.
    ''',
    'author': 'Your Company',
    'website': 'https://www.yourcompany.com',
    'depends': [
        'base',
        'project',
        'hr',
        'microsoft_office_base',  # Sử dụng base module thay vì tự tạo
        'mail',
    ],
    "data": [
        "data/cron_data.xml",
        "data/mail_template_data.xml",
        "data/sequence.xml",
        "security/ir.model.access.csv",
        "security/security.xml",
        "views/microsoft_planner_plan_views.xml",
        "views/microsoft_planner_bucket_views.xml",
        "views/microsoft_planner_group_views.xml",
        "views/microsoft_planner_sync_log_views.xml",
        "views/microsoft_planner_task_views.xml",
        "views/microsoft_user_config_views.xml",
        "views/project_task_views.xml",
        "views/menu_views.xml",
        # "report/microsoft_planner_report_views.xml"
    ],
    # 'assets': {
    #     'web.assets_backend': [
    #         'microsoft_planner/static/src/js/planner_sync.js',
    #         'microsoft_planner/static/src/css/planner_style.css',
    #     ],
    # },
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
    'external_dependencies': {
        'python': ['requests'],
    },
}
