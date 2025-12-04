# -*- coding: utf-8 -*-
import logging
from datetime import datetime
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)

class MicrosoftPlannerGroup(models.Model):
    _name = 'microsoft.planner.group'
    _description = 'Microsoft 365 Group'
    _rec_name = 'display_name'
    _order = 'display_name'

    # Microsoft 365 Group fields
    group_id = fields.Char(string='Group ID', required=True, help='Microsoft 365 Group ID')
    display_name = fields.Char(string='Display Name', required=True)
    description = fields.Text(string='Description')
    mail = fields.Char(string='Email', help='Group email address')
    mail_nickname = fields.Char(string='Mail Nickname', help='Group mail nickname')
    
    # Group details
    group_type = fields.Selection([
        ('unified', 'Microsoft 365'),
        ('security', 'Security'),
        ('distribution', 'Distribution')
    ], string='Group Type', default='unified')
    
    visibility = fields.Selection([
        ('private', 'Private'),
        ('public', 'Public')
    ], string='Visibility', default='private')
    
    # Owner and member information
    owner_id = fields.Char(string='Owner ID', help='Microsoft user ID of group owner')
    owner_name = fields.Char(string='Owner Name', help='Display name of group owner')
    member_count = fields.Integer(string='Member Count', default=0)
    
    # Sync information
    sync_status = fields.Selection([
        ('synced', 'Synced'),
        ('pending', 'Pending'),
        ('error', 'Error'),
        ('not_synced', 'Not Synced')
    ], string='Sync Status', default='not_synced')
    
    last_sync = fields.Datetime(string='Last Sync', readonly=True)
    sync_error = fields.Text(string='Sync Error', readonly=True)
    
    # Statistics
    plan_count = fields.Integer(string='Plan Count', default=0, readonly=True)
    total_plans = fields.Integer(string='Total Plans', compute='_compute_total_plans', store=True)
    
    # Microsoft Graph API fields
    etag = fields.Char(string='ETag', readonly=True, help='Microsoft Graph API ETag for concurrency control')
    created_date = fields.Datetime(string='Created Date', readonly=True)
    last_modified_date = fields.Datetime(string='Last Modified', readonly=True)

    _sql_constraints = [
        ('unique_group_id', 'UNIQUE(group_id)', 
         'Group ID must be unique!')
    ]

    @api.depends('group_id')
    def _compute_total_plans(self):
        """Compute total plans count for this group"""
        for record in self:
            if record.group_id:
                record.total_plans = self.env['microsoft.planner.plan'].search_count([
                    ('owner_id', '=', record.group_id)
                ])
            else:
                record.total_plans = 0

    @api.model
    def create_from_planner_data(self, group_data, user_config):
        """Create or update group from Microsoft 365 data"""
        try:
            # Check if group already exists
            existing_group = self.search([('group_id', '=', group_data.get('id'))])
            
            group_vals = {
                'group_id': group_data.get('id'),
                'display_name': group_data.get('displayName', ''),
                'description': group_data.get('description', ''),
                'mail': group_data.get('mail', ''),
                'mail_nickname': group_data.get('mailNickname', ''),
                'visibility': 'public' if group_data.get('visibility') == 'Public' else 'private',
                'owner_id': group_data.get('owners', [{}])[0].get('id') if group_data.get('owners') else False,
                'created_date': group_data.get('createdDateTime'),
                'last_modified_date': group_data.get('lastModifiedDateTime'),
                'etag': group_data.get('@odata.etag'),
                'sync_status': 'synced',
                'last_sync': fields.Datetime.now(),
                'sync_error': False
            }
            
            if existing_group:
                existing_group.write(group_vals)
                return existing_group
            else:
                return self.create(group_vals)
                
        except Exception as e:
            _logger.error(f'Error creating group from planner data: {str(e)}')
            raise UserError(_(f'Error creating group: {str(e)}'))

    def action_sync_group(self):
        """Sync this specific group"""
        self.ensure_one()
        
        try:
            # Get any active user config with credentials
            user_config = self.env['microsoft.user.config'].search([
                ('sync_planner', '=', True),
                ('is_connected', '=', True),
                ('credential_id', '!=', False)
            ], limit=1)
            
            if not user_config:
                raise UserError(_('No active Microsoft Planner configuration found'))
            
            # Get group details from Microsoft using base module
            group_data = user_config.credential_id.call_graph_api(f'/groups/{self.group_id}')
            
            if group_data:
                # Update group
                self.write({
                    'display_name': group_data.get('displayName', self.display_name),
                    'description': group_data.get('description', self.description),
                    'mail': group_data.get('mail', self.mail),
                    'mail_nickname': group_data.get('mailNickname', self.mail_nickname),
                    'group_type': group_data.get('groupTypes', ['unified'])[0] if group_data.get('groupTypes') else 'unified',
                    'visibility': 'public' if group_data.get('visibility') == 'Public' else 'private',
                    'last_modified_date': group_data.get('lastModifiedDateTime'),
                    'etag': group_data.get('@odata.etag'),
                    'sync_status': 'synced',
                    'last_sync': fields.Datetime.now(),
                    'sync_error': False
                })
                
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Success'),
                        'message': _('Group synchronized successfully!'),
                        'type': 'success',
                    }
                }
            else:
                error_msg = 'Failed to sync group: No group data returned'
                self.write({
                    'sync_status': 'error',
                    'sync_error': error_msg
                })
                raise UserError(_(error_msg))
                
        except Exception as e:
            error_msg = f'Sync failed: {str(e)}'
            self.write({
                'sync_status': 'error',
                'sync_error': error_msg
            })
            raise UserError(_(error_msg))

    def action_view_plans(self):
        """View plans for this group"""
        self.ensure_one()
        
        return {
            'type': 'ir.actions.act_window',
            'name': f'Plans - {self.display_name}',
            'res_model': 'microsoft.planner.plan',
            'view_mode': 'tree,form',
            'domain': [('owner_id', '=', self.group_id)],
            'context': {'default_owner_id': self.group_id},
        }

    # def action_sync_group_plans(self):
    #     """Sync all plans for this group"""
    #     self.ensure_one()
        
    #     try:
    #         # Get any active user config with credentials
    #         user_config = self.env['microsoft.user.config'].search([
    #             ('sync_planner', '=', True),
    #             ('is_connected', '=', True),
    #             ('credential_id', '!=', False)
    #         ], limit=1)
            
    #         if not user_config:
    #             raise UserError(_('No active Microsoft Planner configuration found'))
            
    #         # Import plan sync method
    #         from .microsoft_planner_plan import MicrosoftPlannerPlan
            
    #         # Sync plans for this group
    #         plans_synced = MicrosoftPlannerPlan.sync_plans(user_config, self.group_id)
            
    #         return {
    #             'type': 'ir.actions.client',
    #             'tag': 'display_notification',
    #             'params': {
    #                 'title': _('Success'),
    #                 'message': _('Synced %d plans for group %s!') % (plans_synced, self.display_name),
    #                 'type': 'success',
    #             }
    #         }
            
    #     except Exception as e:
    #         raise UserError(_(f'Error syncing group plans: {str(e)}'))

    @api.model
    def sync_all_groups(self, user_config):
        """Sync all Microsoft 365 groups"""
        try:
            if not user_config.sync_planner:
                raise UserError(_('Planner sync is not enabled for this user'))
            
            # Get all groups using base module
            groups_response = user_config.credential_id.call_graph_api('/groups')
            
            if groups_response:
                groups_data = groups_response.get('value', [])
                
                synced_count = 0
                for group_data in groups_data:
                    try:
                        self.create_from_planner_data(group_data, user_config)
                        synced_count += 1
                    except Exception as e:
                        _logger.error(f'Error syncing group {group_data.get("id")}: {str(e)}')
                
                _logger.info(f'Synced {synced_count} groups')
                return synced_count
            else:
                _logger.warning('No groups found')
                return 0
                
        except Exception as e:
            _logger.error(f'Error syncing all groups: {str(e)}')
            raise UserError(_(f'Error syncing groups: {str(e)}'))

    @api.model
    def sync_groups_with_plans(self, user_config):
        """Sync groups that have Planner plans"""
        try:
            if not user_config.sync_planner:
                raise UserError(_('Planner sync is not enabled for this user'))
            
            # Get groups with plans using base module
            groups_response = user_config.credential_id.call_graph_api('/groups?$filter=resourceProvisioningOptions/any(x:x eq \'Team\')')
            
            if groups_response:
                groups_data = groups_response.get('value', [])
                
                synced_count = 0
                for group_data in groups_data:
                    try:
                        # Check if group has plans
                        plans_response = user_config.credential_id.call_graph_api(f'/groups/{group_data.get("id")}/planner/plans')
                        if plans_response and plans_response.get('value'):
                            self.create_from_planner_data(group_data, user_config)
                            synced_count += 1
                    except Exception as e:
                        _logger.error(f'Error checking plans for group {group_data.get("id")}: {str(e)}')
                
                _logger.info(f'Synced {synced_count} groups with plans')
                return synced_count
            else:
                _logger.warning('No groups with plans found')
                return 0
                
        except Exception as e:
            _logger.error(f'Error syncing groups with plans: {str(e)}')
            raise UserError(_(f'Error syncing groups with plans: {str(e)}'))

    def get_group_members(self, user_config):
        """Get group members from Microsoft 365"""
        try:
            # Get group members using base module
            members_response = user_config.credential_id.call_graph_api(f'/groups/{self.group_id}/members')
            
            if members_response:
                members_data = members_response.get('value', [])
                
                # Update member count
                self.write({'member_count': len(members_data)})
                
                return members_data
            else:
                _logger.warning(f'No members found for group {self.group_id}')
                return []
                
        except Exception as e:
            _logger.error(f'Error getting group members: {str(e)}')
            return []

    def get_group_owners(self, user_config):
        """Get group owners from Microsoft 365"""
        try:
            # Get group owners using base module
            owners_response = user_config.credential_id.call_graph_api(f'/groups/{self.group_id}/owners')
            
            if owners_response:
                owners_data = owners_response.get('value', [])
                
                # Update owner information
                if owners_data:
                    owner = owners_data[0]
                    self.write({
                        'owner_id': owner.get('id'),
                        'owner_name': owner.get('displayName', '')
                    })
                
                return owners_data
            else:
                _logger.warning(f'No owners found for group {self.group_id}')
                return []
                
        except Exception as e:
            _logger.error(f'Error getting group owners: {str(e)}')
            return []

    def action_get_group_members(self):
        """Action to get group members"""
        self.ensure_one()
        
        try:
            # Get any active user config with credentials
            user_config = self.env['microsoft.user.config'].search([
                ('sync_planner', '=', True),
                ('is_connected', '=', True),
                ('credential_id', '!=', False)
            ], limit=1)
            
            if not user_config:
                raise UserError(_('No active Microsoft Planner configuration found'))
            
            members = self.get_group_members(user_config)
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Success'),
                    'message': _('Retrieved %d group members!') % len(members),
                    'type': 'success',
                }
            }
            
        except Exception as e:
            raise UserError(_(f'Error getting group members: {str(e)}'))

    def action_get_group_owners(self):
        """Action to get group owners"""
        self.ensure_one()
        
        try:
            # Get any active user config with credentials
            user_config = self.env['microsoft.user.config'].search([
                ('sync_planner', '=', True),
                ('is_connected', '=', True),
                ('credential_id', '!=', False)
            ], limit=1)
            
            if not user_config:
                raise UserError(_('No active Microsoft Planner configuration found'))
            
            owners = self.get_group_owners(user_config)
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Success'),
                    'message': _('Retrieved %d group owners!') % len(owners),
                    'type': 'success',
                }
            }
            
        except Exception as e:
            raise UserError(_(f'Error getting group owners: {str(e)}'))
