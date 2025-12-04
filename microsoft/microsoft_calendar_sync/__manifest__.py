{
    "name": "Microsoft Calendar Sync",
    "version": "17.0.1.0.0",
    "category": "Extra Tools",
    "summary": "Sync Microsoft Calendar for specific users using Client Credentials",
    "description": """
        Microsoft Calendar Sync module that provides:
        - Inherits from microsoft_office_base configuration
        - Sync calendars for specific selected users
        - Calendar and event synchronization
        - Smart button to view synced calendars
    """,
    "depends": ["microsoft_office_base", "calendar"],
    "data": [
        "security/ir.model.access.csv",
        "security/calendar_security.xml",
        "views/microsoft_user_config_views.xml",
        "views/calendar_event_views.xml",
        "views/microsoft_calendar_views.xml",
        "wizards/calendar_event_push_wizard_views.xml",
        "data/cron_data.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
    "license": "LGPL-3",
    "external_dependencies": {
        "python": ["requests"],
    },
}
