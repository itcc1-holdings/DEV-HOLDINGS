# Microsoft Calendar Extended

Extended Microsoft Calendar integration for Odoo 17 that provides advanced calendar management with permissions and multi-calendar synchronization.

## Features

- **Multi-Calendar Sync**: Sync all calendars from Microsoft Graph API
- **Calendar Permissions Management**: Manage read/write permissions for users
- **Real-time Synchronization**: Two-way sync between Odoo and Microsoft calendars
- **Permission-based Access Control**: Restrict calendar access based on user permissions
- **Integration with microsoft_calendar**: Extends the base Microsoft Calendar module

## Installation

1. Install the base `microsoft_calendar` module first
2. Install this module
3. Configure Microsoft Graph API credentials in Settings
4. Authenticate users with Microsoft accounts

## Configuration

### Microsoft Graph API Setup

1. Go to Settings > Microsoft Calendar Extended
2. Configure your Microsoft Graph API credentials
3. Set up OAuth2 redirect URIs
4. Configure webhook endpoints for real-time sync

### User Authentication

1. Users need to authenticate with their Microsoft accounts
2. Tokens are stored securely in the user record
3. Automatic token refresh is handled by the system

## Usage

### Calendar Management

- **Sync Calendars**: Use the "Sync Calendar" button to fetch calendars from Microsoft
- **View Permissions**: Check the Permissions tab to see who has access
- **Manual Sync**: Use "Sync Permissions" to update permission data

### Permission Management

- **Read Only**: Users can view calendar events but cannot modify
- **Read & Write**: Users can create, edit, and delete calendar events
- **Owner Access**: Calendar owners have full access automatically

### Calendar Events

- Events are automatically associated with Microsoft calendars
- Permission checks are enforced when creating/editing events
- Access control prevents unauthorized modifications

## Models

### Microsoft Calendar (`microsoft.calendar`)

- Stores calendar information from Microsoft Graph API
- Manages calendar properties and sync status
- Links to calendar permissions

### Calendar Permissions (`calendar.permissions`)

- Defines user access levels for calendars
- Tracks Microsoft permission IDs and roles
- Handles sync status for permissions

### Calendar Event (`calendar.event`)

- Extended with Microsoft calendar association
- Implements permission-based access control
- Enforces write permissions for modifications

## Security

- **Record Rules**: Users can only access calendars they own or have permissions for
- **Access Control**: Permission-based access to calendar events
- **Token Security**: Secure storage of Microsoft authentication tokens

## Cron Jobs

- **Microsoft Calendar Sync**: Runs every 30 minutes to sync calendars
- **Permission Sync**: Updates calendar permissions from Microsoft Graph API

## API Integration

### Microsoft Graph API Endpoints

- `GET /me/calendars` - Fetch user calendars
- `GET /me/calendars/{id}/calendarPermissions` - Get calendar permissions
- `POST /me/calendars/{id}/calendarPermissions` - Create permissions
- `PATCH /me/calendars/{id}/calendarPermissions/{permissionId}` - Update permissions
- `DELETE /me/calendars/{id}/calendarPermissions/{permissionId}` - Remove permissions

### Permission Mapping

| Microsoft Role | Odoo Permission |
|----------------|-----------------|
| owner          | write           |
| write          | write           |
| read           | read            |
| freeBusyRead   | read            |
| none           | none            |

## Troubleshooting

### Common Issues

1. **Token Expired**: Re-authenticate the user with Microsoft
2. **Permission Denied**: Check user permissions for the calendar
3. **Sync Failed**: Verify Microsoft Graph API credentials and permissions

### Debug Information

- Check sync status in calendar records
- Review sync error messages
- Verify token validity in user settings

## Development

### Adding New Features

1. Extend the `microsoft.calendar` model for new properties
2. Update permission logic in `calendar.permissions`
3. Modify views to display new fields
4. Add security rules for new functionality

### Testing

- Test with multiple Microsoft accounts
- Verify permission enforcement
- Check sync functionality with various calendar types

## License

LGPL-3

## Support

For issues and questions, please refer to the Odoo community forums or create an issue in the module repository. 