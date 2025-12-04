# -*- coding: utf-8 -*-
{
    "name": "Microsoft Todo Sync",
    "version": "17.0.1.0.0",
    "category": "Extra Tools",
    "summary": "Sync Microsoft Todo for specific users using Client Credentials",
    "description": """
        Microsoft Todo Sync module that provides:
        - Inherits from microsoft_office_base configuration
        - Sync todos for specific selected users
        - Todo synchronization with Microsoft Graph API
        - Smart button to view synced todos
    """,
    "depends": ["microsoft_office_base", "mail"],
    "data": [
        "data/cron_data.xml",
        "security/ir.model.access.csv",
        "views/microsoft_user_config_views.xml",
        "views/microsoft_todo_views.xml",
        "views/microsoft_todo_task_views.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
    "license": "LGPL-3",
    "external_dependencies": {
        "python": ["requests"],
    },
}
