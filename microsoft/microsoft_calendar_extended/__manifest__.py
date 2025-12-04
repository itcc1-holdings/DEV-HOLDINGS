{
    "name": "Microsoft Calendar Extended",
    "version": "17.0.1.0.0",
    "category": "Extra Tools",
    "summary": "Extended Microsoft Calendar integration with permissions and multi-calendar sync",
    "description": """
        Extended Microsoft Calendar integration that provides:
        - Sync all calendars from Microsoft Graph API
        - Calendar permissions management
        - Two-way real-time synchronization
        - Integration with microsoft_calendar module
    """,
    "depends": [
        "base",
        "calendar",
        "microsoft_office_base",
        "microsoft_calendar_sync",
    ],
    "data": [
        "security/ir.model.access.csv",
        "security/security.xml",
        "views/calendar_permissions_views.xml",
        "views/microsoft_calendar_views.xml",
        "views/calendar_event_views.xml",
        "data/cron_data.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
    "license": "LGPL-3",
}
