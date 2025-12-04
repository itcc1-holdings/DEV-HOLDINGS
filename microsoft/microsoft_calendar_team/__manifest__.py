{
    "name": "Microsoft Calendar Team",
    "version": "17.0.1.0.0",
    "category": "Extra Tools",
    "summary": "Microsoft Teams integration for calendar events with team creation",
    "description": """
        Microsoft Calendar Team integration that provides:
        - Create Microsoft Teams meetings from calendar events
        - Automatic team creation and management
        - Integration with microsoft_calendar and microsoft_calendar_extended
        - Teams meeting scheduling and management
        - Real-time synchronization between calendar and Teams
    """,
    "depends": ["calendar", "microsoft_calendar", "microsoft_calendar_sync", "mail"],
    "data": [
        "security/ir.model.access.csv",
        "security/security.xml",
        "views/microsoft_teams_views.xml",
        "views/calendar_event_views.xml",
        "views/microsoft_calendar_team_views.xml",
        "data/cron_data.xml",
        "wizards/teams_meeting_wizard_views.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
    "license": "LGPL-3",
    "external_dependencies": {
        "python": ["requests"],
    },
}
