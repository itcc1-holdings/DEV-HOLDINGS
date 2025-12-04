# -*- coding: utf-8 -*-
import logging
import requests
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from odoo.tools import email_normalize
from contextlib import contextmanager

_logger = logging.getLogger(__name__)

# Hàm combine_ids để tạo microsoft_id đúng chuẩn Odoo/Microsoft
IDS_SEPARATOR = ':'
def combine_ids(ms_id, ms_uid):
    if not ms_id:
        return False
    return ms_id + IDS_SEPARATOR + (ms_uid if ms_uid else '')

@contextmanager
def microsoft_calendar_token(user):
    yield user._get_microsoft_calendar_token()

class MicrosoftCalendar(models.Model):
    _inherit = 'microsoft.calendar'  # Inherit instead of redefine

    # Permissions
    permission_ids = fields.One2many('calendar.permissions', 'calendar_id', string='Permissions')
    
    # Sync fields
    last_permission_sync_date = fields.Datetime(string='Last Permission Sync Date')

    SYNCABLE_PERMISSIONS = ['read', 'write']

    def _user_can_sync_event(self, user_id, calendar_id):
        """Check if user has permission to sync events for this calendar"""
        permission = self.env['calendar.permissions'].search([
            ('calendar_id', '=', calendar_id),
            ('user_id', '=', user_id)
        ], limit=1)
        if not permission:
            return False
        return permission.permission_type in self.SYNCABLE_PERMISSIONS


    @api.model
    def sync_all_calendars(self):
        """Sync all calendars from Microsoft Graph API"""
        users = self.env['res.users'].search([
            ('microsoft_calendar_token', '!=', False)
        ])
        
        for user in users:
            try:
                self._sync_user_calendars(user)
            except Exception as e:
                _logger.error(f"Failed to sync calendars for user {user.name}: {str(e)}")

    def _sync_user_calendars(self, user):
        """Sync calendars for a specific user"""
        with microsoft_calendar_token(user) as token:
            if not token:
                return
            
            headers = {
                'Authorization': f'Bearer {token}',
                'Content-Type': 'application/json',
            }
            
            try:
                response = requests.get(
                    'https://graph.microsoft.com/v1.0/me/calendars',
                    headers=headers,
                    timeout=30
                )
                response.raise_for_status()
                
                calendars_data = response.json().get('value', [])
                for calendar_data in calendars_data:
                    calendar_record = self._create_or_update_calendar(user, calendar_data)
                    # Sync permissions for each calendar
                    self._sync_calendar_permissions(user, calendar_record)
                    self._sync_events_from_microsoft(user, calendar_record)
                    
            except requests.RequestException as e:
                _logger.error(f"Failed to fetch calendars from Microsoft Graph: {str(e)}")
                raise UserError(_("Failed to sync calendars: %s") % str(e))

    def _create_or_update_calendar(self, user, calendar_data):
        """Create or update calendar from Microsoft data"""
        microsoft_id = calendar_data.get('id')
        
        existing_calendar = self.search([
            ('microsoft_id', '=', microsoft_id),
            ('owner_id', '=', user.id)
        ], limit=1)
        calendar_vals = {
            'name': calendar_data.get('name', 'Unnamed Calendar'),
            'microsoft_id': microsoft_id,
            'owner_id': user.id,
            'is_primary': calendar_data.get('isDefaultCalendar', False),  # Primary calendar is the default calendar
            'color': calendar_data.get('color', '#1f497d'),
            'can_share': calendar_data.get('canShare', True),
            'can_view_private_items': calendar_data.get('canViewPrivateItems', False),
            'can_edit': calendar_data.get('canEdit', True),
            'last_sync_date': fields.Datetime.now(),
            'sync_status': 'success',
            'sync_error': False,
        }
        
        if existing_calendar:
            existing_calendar.write(calendar_vals)
            return existing_calendar
        else:
            return self.create(calendar_vals)

    def _sync_calendar_permissions(self, user, calendar_record):
        """Sync calendar permissions from Microsoft Graph API"""
        with microsoft_calendar_token(user) as token:
            if not token or not calendar_record.can_share:
                return
            
            headers = {
                'Authorization': f'Bearer {token}',
                'Content-Type': 'application/json',
            }
            
            try:
                # Get calendar permissions from Microsoft Graph
                url = f'https://graph.microsoft.com/v1.0/me/calendars/{calendar_record.microsoft_id}/calendarPermissions'
                response = requests.get(url, headers=headers, timeout=30)
                response.raise_for_status()
                
                permissions_data = response.json().get('value', [])
                
                # Clear existing permissions (except owner)
                calendar_record.permission_ids.filtered(lambda p: p.user_id != calendar_record.owner_id).unlink()
                
                # Process Microsoft permissions
                for permission_data in permissions_data:
                    self._process_microsoft_permission(calendar_record, permission_data)
                    
                calendar_record.last_permission_sync_date = fields.Datetime.now()
                
            except requests.RequestException as e:
                _logger.warning(f"Failed to fetch permissions for calendar {calendar_record.name}: {str(e)}")
                # Don't raise error for permissions, just log warning

    def _process_microsoft_permission(self, calendar_record, permission_data):
        """Process individual Microsoft permission"""
        try:
            # Get permission details
            microsoft_user_email = permission_data.get('emailAddress', {}).get('address')
            microsoft_user_name = permission_data.get('emailAddress', {}).get('name')
            role = permission_data.get('role', 'freeBusyRead')
            
            if not microsoft_user_email:
                return
                
            # Map Microsoft roles to Odoo permissions
            permission_mapping = {
                'owner': 'write',
                'write': 'write', 
                'read': 'read',
                'freeBusyRead': 'freeBusyRead',
                'limitedRead': 'limitedRead',
                'none': 'none',
                'delegateWithoutPrivateEventAccess': 'delegateWithoutPrivateEventAccess',
                'delegateWithPrivateEventAccess': 'delegateWithPrivateEventAccess',
                'custom': 'custom',
            }
            
            odoo_permission = permission_mapping.get(role)
            if not odoo_permission:
                return
                
            # Find Odoo user by email
            odoo_user = self.env['res.users'].search([
                ('email', '=', microsoft_user_email)
            ], limit=1)
            
            # Skip if it's the owner
            if odoo_user and odoo_user == calendar_record.owner_id:
                return
                
            # Create or update permission
            existing_permission = self.env['calendar.permissions'].search([
                ('calendar_id', '=', calendar_record.id),
                ('user_id', '=', odoo_user.id if odoo_user else False),
                ('external_user_email', '=', microsoft_user_email)
            ], limit=1)
            
            permission_vals = {
                'calendar_id': calendar_record.id,
                'permission_type': odoo_permission,
                'microsoft_permission_id': permission_data.get('id'),
                'microsoft_role': role,
                'external_user_name': microsoft_user_name,
                'external_user_email': microsoft_user_email,
            }
            if odoo_user:
                permission_vals['user_id'] = odoo_user.id
            else:
                permission_vals['user_id'] = False
            
            if existing_permission:
                existing_permission.write(permission_vals)
            else:
                self.env['calendar.permissions'].create(permission_vals)
                
        except Exception as e:
            _logger.error(f"Error processing permission: {str(e)}")

    def action_sync_calendar(self):
        """Manual sync action for specific calendar"""
        for record in self:
            try:
                record.sync_status = 'syncing'
                record._sync_user_calendars(record.owner_id)
                record.sync_status = 'success'
                record.sync_error = False
            except Exception as e:
                record.sync_status = 'error'
                record.sync_error = str(e)
                raise

    def action_sync_permissions(self):
        """Manual sync permissions for specific calendar"""
        for record in self:
            try:
                record._sync_calendar_permissions(record.owner_id, record)
            except Exception as e:
                _logger.error(f"Failed to sync permissions for calendar {record.name}: {str(e)}")
                raise
    
    def action_sync_events(self):
        """Manual sync events for specific calendar"""
        for record in self:
            try:
                record._sync_events_from_microsoft(record.owner_id, record)
            except Exception as e:
                _logger.error(f"Failed to sync events for calendar {record.name}: {str(e)}")
                raise

    def action_sync_single_calendar(self):
        """Sync một calendar cụ thể khi có Microsoft Calendar ID và owner"""
        for record in self:
            # Kiểm tra điều kiện
            if not record.microsoft_id:
                raise UserError(_("Microsoft Calendar ID is required to sync this calendar."))
            if not record.owner_id:
                raise UserError(_("Calendar owner is required to sync this calendar."))
            
            try:
                record.sync_status = 'syncing'
                # Sync calendar info từ Microsoft
                record._sync_calendar_info_from_microsoft()
                # Sync permissions
                record._sync_calendar_permissions(record.owner_id, record)
                # Sync events
                record._sync_events_from_microsoft(record.owner_id, record)
                record.sync_status = 'success'
                record.sync_error = False
            except Exception as e:
                record.sync_status = 'error'
                record.sync_error = str(e)
                raise

    def _sync_calendar_info_from_microsoft(self):
        """Sync thông tin calendar từ Microsoft Graph API"""
        if not self.microsoft_id or not self.owner_id:
            return
            
        with microsoft_calendar_token(self.owner_id) as token:
            if not token:
                return
            
            headers = {
                'Authorization': f'Bearer {token}',
                'Content-Type': 'application/json',
            }
            
            try:
                # Lấy thông tin calendar từ Microsoft Graph
                url = f'https://graph.microsoft.com/v1.0/me/calendars/{self.microsoft_id}'
                response = requests.get(url, headers=headers, timeout=30)
                response.raise_for_status()
                
                calendar_data = response.json()
                
                # Cập nhật thông tin calendar
                calendar_vals = {
                    'name': calendar_data.get('name', 'Unnamed Calendar'),
                    'is_primary': calendar_data.get('isDefaultCalendar', False),
                    'color': calendar_data.get('color', '#1f497d'),
                    'can_share': calendar_data.get('canShare', True),
                    'can_view_private_items': calendar_data.get('canViewPrivateItems', False),
                    'can_edit': calendar_data.get('canEdit', True),
                    'last_sync_date': fields.Datetime.now(),
                }
                
                self.write(calendar_vals)
                _logger.info(f"Updated calendar info for '{self.name}' from Microsoft")
                    
            except requests.RequestException as e:
                _logger.error(f"Failed to fetch calendar info from Microsoft Graph: {str(e)}")
                raise UserError(_("Failed to sync calendar info: %s") % str(e))

    def get_user_accessible_calendars(self, user_id):
        """Get calendars accessible by user (owned or shared)"""
        domain = [
            '|',
            ('owner_id', '=', user_id),
            ('permission_ids.user_id', '=', user_id)
        ]
        return self.search(domain) 

    def _sync_events_from_microsoft(self, user, calendar_record):
        """Đồng bộ lại các sự kiện từ Microsoft cho một calendar đã sync về Odoo."""
        if not user or not calendar_record:
            return
        with microsoft_calendar_token(user) as token:
            if not token:
                return
            headers = {
                'Authorization': f'Bearer {token}',
                'Content-Type': 'application/json',
            }
            try:
                url = f'https://graph.microsoft.com/v1.0/me/calendars/{calendar_record.microsoft_id}/events'
                response = requests.get(url, headers=headers, timeout=30)
                response.raise_for_status()
                events_data = response.json().get('value', [])
                for event_data in events_data:
                    ms_event_id = event_data.get('id')
                    ms_event_uid = event_data.get('iCalUId')
                    combined_id = combine_ids(ms_event_id, ms_event_uid)
                    event_odoo = self.env['calendar.event'].search([
                        ('microsoft_id', '=', combined_id),
                    ], limit=1)
                    
                    if event_odoo:
                        # Cập nhật event đã tồn tại
                        vals = {
                            'microsoft_calendar_id': calendar_record.id,
                            # Có thể map thêm các trường khác nếu cần
                        }
                        event_odoo.write(vals)
                    else:
                        # Tạo mới event nếu chưa có
                        self._create_event_from_microsoft(event_data, calendar_record, user)
                        
            except requests.RequestException as e:
                _logger.warning(f"Failed to fetch events for calendar {calendar_record.name}: {str(e)}")
                # Không raise, chỉ log warning

    def _create_event_from_microsoft(self, event_data, calendar_record, user):
        """Tạo mới event từ dữ liệu Microsoft"""
        try:
            # Chuẩn bị dữ liệu cho event mới
            event_vals = {
                'name': event_data.get('subject', 'Untitled Event'),
                'microsoft_id': combine_ids(event_data.get('id'), event_data.get('iCalUId')),
                'microsoft_calendar_id': calendar_record.id,
                'user_id': user.id,  # Owner của event
                'create_uid': user.id,
                'write_uid': user.id,
            }
            
            # Xử lý thời gian bắt đầu và kết thúc
            start_data = event_data.get('start', {})
            end_data = event_data.get('end', {})
            
            if start_data.get('dateTime'):
                event_vals['start'] = start_data.get('dateTime')
            elif start_data.get('date'):
                # All-day event
                event_vals['start'] = start_data.get('date')
                event_vals['allday'] = True
                
            if end_data.get('dateTime'):
                event_vals['stop'] = end_data.get('dateTime')
            elif end_data.get('date'):
                event_vals['stop'] = end_data.get('date')
                
            # Xử lý mô tả
            if event_data.get('bodyPreview'):
                event_vals['description'] = event_data.get('bodyPreview')
                
            # Xử lý địa điểm
            if event_data.get('location', {}).get('displayName'):
                event_vals['location'] = event_data.get('location', {}).get('displayName')
                
            # Xử lý recurrence
            if event_data.get('recurrence'):
                recurrence_data = event_data.get('recurrence', {})
                if recurrence_data.get('pattern'):
                    pattern = recurrence_data.get('pattern', {})
                    event_vals['recurrency'] = True
                    # Map recurrence pattern từ Microsoft sang Odoo
                    # Có thể cần implement thêm logic mapping chi tiết
                    
            # Xử lý attendees
            attendees = event_data.get('attendees', [])
            if attendees:
                partner_ids = []
                for attendee in attendees:
                    email = attendee.get('emailAddress', {}).get('address')
                    name = attendee.get('emailAddress', {}).get('name')
                    if email:
                        partner = self.env['res.partner'].search([('email', '=', email)], limit=1)
                        if not partner and name:
                            partner = self.env['res.partner'].create({
                                'name': name,
                                'email': email
                            })
                        if partner:
                            partner_ids.append(partner.id)
                if partner_ids:
                    event_vals['partner_ids'] = [(6, 0, partner_ids)]
            
            # Tạo event mới
            new_event = self.env['calendar.event'].create(event_vals)
            _logger.info(f"Created new event '{new_event.name}' from Microsoft calendar '{calendar_record.name}'")
            
        except Exception as e:
            _logger.error(f"Failed to create event from Microsoft data: {str(e)}")
            # Không raise để không ảnh hưởng đến việc sync các event khác 