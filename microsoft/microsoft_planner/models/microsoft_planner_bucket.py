# -*- coding: utf-8 -*-
import logging
from datetime import datetime
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)

class MicrosoftPlannerBucket(models.Model):
    _name = 'microsoft.planner.bucket'
    _description = 'Microsoft Planner Bucket'
    _rec_name = 'name'
    _order = 'order_hint, name'

    # Microsoft Planner fields
    planner_id = fields.Char(string='Bucket ID', required=True, help='Microsoft Planner Bucket ID')
    name = fields.Char(string='Bucket Name', required=True)
    description = fields.Text(string='Description')
    
    # Plan relationship
    plan_id = fields.Many2one('microsoft.planner.plan', string='Plan', required=True,
                            ondelete='cascade')
    
    # Odoo mapping
    stage_id = fields.Many2one('project.task.type', string='Odoo Stage',
                              help='Mapped Odoo project stage for this bucket')
    
    # Bucket details
    order_hint = fields.Char(string='Order Hint', help='Microsoft Planner order hint')
    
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
    task_count = fields.Integer(string='Task Count', default=0, readonly=True)
    completed_task_count = fields.Integer(string='Completed Tasks', default=0, readonly=True)
    
    # Microsoft Graph API fields
    etag = fields.Char(string='ETag', readonly=True, help='Microsoft Graph API ETag for concurrency control')
    created_date = fields.Datetime(string='Created Date', readonly=True)
    last_modified_date = fields.Datetime(string='Last Modified', readonly=True)

    _sql_constraints = [
        ('unique_planner_bucket_id', 'UNIQUE(planner_id)', 
         'Planner Bucket ID must be unique!')
    ]

    @api.model
    def create_from_planner_data(self, bucket_data, plan, user_config):
        """Create or update bucket from Microsoft Planner data"""
        try:
            # Check if bucket already exists
            existing_bucket = self.search([('planner_id', '=', bucket_data.get('id'))])
            
            bucket_vals = {
                'planner_id': bucket_data.get('id'),
                'name': bucket_data.get('name', ''),
                'description': bucket_data.get('description', ''),
                'plan_id': plan.id,
                'order_hint': bucket_data.get('orderHint', ''),
                'created_date': bucket_data.get('createdDateTime'),
                'last_modified_date': bucket_data.get('lastModifiedDateTime'),
                'etag': bucket_data.get('@odata.etag'),
                'sync_status': 'synced',
                'last_sync': fields.Datetime.now(),
                'sync_error': False
            }
            
            if existing_bucket:
                existing_bucket.write(bucket_vals)
                bucket = existing_bucket
            else:
                bucket = self.create(bucket_vals)
            
            # Create or update Odoo stage
            bucket._create_or_update_stage()
            
            return bucket
                
        except Exception as e:
            _logger.error(f'Error creating bucket from planner data: {str(e)}')
            raise UserError(_(f'Error creating bucket: {str(e)}'))

    def _create_or_update_stage(self):
        """Create or update Odoo project stage from this bucket"""
        try:
            project = self.plan_id.project_id
            if not project:
                _logger.warning(f'No project found for plan {self.plan_id.title}')
                return False
            
            # Check if stage already exists
            existing_stage = self.env['project.task.type'].search([
                ('name', '=', self.name),
                ('project_ids', 'in', project.id)
            ], limit=1)
            
            if existing_stage:
                self.write({'stage_id': existing_stage.id})
                _logger.info(f'Linked existing stage "{self.name}" to bucket')
            else:
                # Create new stage
                stage = self.env['project.task.type'].create({
                    'name': self.name,
                    'project_ids': [(6, 0, [project.id])],
                    'sequence': self._parse_order_hint(self.order_hint),
                })
                self.write({'stage_id': stage.id})
                _logger.info(f'Created new stage "{self.name}" for bucket')
            
            return True
                
        except Exception as e:
            _logger.error(f'Error creating/updating stage for bucket {self.name}: {str(e)}')
            return False

    def _parse_order_hint(self, order_hint):
        """Parse Microsoft Planner order hint to sequence number"""
        try:
            if not order_hint:
                return 0
            # Microsoft Planner order hint is a string, we'll use a simple conversion
            # This is a simplified approach - in reality, order hints are more complex
            return len(order_hint) * 10
        except:
            return 0

    def action_sync_bucket(self):
        """Sync this specific bucket"""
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
            
            # Get bucket details from Microsoft using base module
            bucket_data = user_config.credential_id.call_graph_api(f'/planner/buckets/{self.planner_id}')
            
            if bucket_data:
                # Update bucket
                self.write({
                    'name': bucket_data.get('name', self.name),
                    'description': bucket_data.get('description', self.description),
                    'order_hint': bucket_data.get('orderHint', self.order_hint),
                    'last_modified_date': bucket_data.get('lastModifiedDateTime'),
                    'etag': bucket_data.get('@odata.etag'),
                    'sync_status': 'synced',
                    'last_sync': fields.Datetime.now(),
                    'sync_error': False
                })
                
                # Update stage
                self._create_or_update_stage()
                
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Success'),
                        'message': _('Bucket synchronized successfully!'),
                        'type': 'success',
                    }
                }
            else:
                error_msg = 'Failed to sync bucket: No bucket data returned'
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

    def action_view_tasks(self):
        """View tasks in this bucket"""
        self.ensure_one()
        
        return {
            'type': 'ir.actions.act_window',
            'name': f'Tasks - {self.name}',
            'res_model': 'microsoft.planner.task',
            'view_mode': 'tree,form',
            'domain': [('category_id', '=', self.planner_id)],
            'context': {'default_category_id': self.planner_id},
        }

    def action_create_stage(self):
        """Create Odoo stage for this bucket"""
        self.ensure_one()
        
        if self.stage_id:
            raise UserError(_('This bucket already has a mapped stage'))
        
        try:
            project = self.plan_id.project_id
            if not project:
                raise UserError(_('No project found for this plan'))
            
            stage = self.env['project.task.type'].create({
                'name': self.name,
                'project_ids': [(6, 0, [project.id])],
                'sequence': self._parse_order_hint(self.order_hint),
            })
            
            self.write({'stage_id': stage.id})
            
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'project.task.type',
                'res_id': stage.id,
                'view_mode': 'form',
                'target': 'current',
            }
            
        except Exception as e:
            raise UserError(_(f'Error creating stage: {str(e)}'))

    @api.model
    def sync_plan_buckets(self, plan, user_config):
        """Sync all buckets for a specific plan"""
        try:
            if not user_config.sync_planner:
                raise UserError(_('Planner sync is not enabled for this user'))
            
            # Get buckets for this plan using base module
            buckets_response = user_config.credential_id.call_graph_api(f'/planner/plans/{plan.planner_id}/buckets')
            
            if buckets_response:
                buckets_data = buckets_response.get('value', [])
                
                synced_count = 0
                for bucket_data in buckets_data:
                    try:
                        self.create_from_planner_data(bucket_data, plan, user_config)
                        synced_count += 1
                    except Exception as e:
                        _logger.error(f'Error syncing bucket {bucket_data.get("id")}: {str(e)}')
                
                _logger.info(f'Synced {synced_count} buckets for plan {plan.title}')
                return synced_count
            else:
                _logger.warning(f'No buckets found for plan {plan.planner_id}')
                return 0
                
        except Exception as e:
            _logger.error(f'Error syncing buckets for plan {plan.title}: {str(e)}')
            raise UserError(_(f'Error syncing buckets: {str(e)}'))

    def update_bucket_details(self, details_data, user_config):
        """Update bucket details in Microsoft Planner"""
        try:
            # Update bucket details using base module
            response = user_config.credential_id.call_graph_api(
                f'/planner/buckets/{self.planner_id}',
                method='PATCH',
                data=details_data
            )
            
            if response:
                # Update local bucket record
                self.write({
                    'name': details_data.get('name', self.name),
                    'description': details_data.get('description', self.description),
                    'sync_status': 'synced',
                    'last_sync': fields.Datetime.now(),
                    'sync_error': False
                })
                
                # Update stage if exists
                if self.stage_id:
                    self.stage_id.write({'name': details_data.get('name', self.name)})
                
                return response
            else:
                raise UserError('Failed to update bucket details: No response data returned')
                
        except Exception as e:
            _logger.error(f'Error updating bucket details: {str(e)}')
            self.write({
                'sync_status': 'error',
                'sync_error': f'Failed to update details: {str(e)}'
            })
            raise UserError(_(f'Error updating bucket details: {str(e)}'))

    def delete_planner_bucket(self, user_config):
        """Delete this bucket from Microsoft Planner"""
        try:
            # Delete bucket from Microsoft Planner using base module
            response = user_config.credential_id.call_graph_api(
                f'/planner/buckets/{self.planner_id}',
                method='DELETE'
            )
            
            if response is not None:  # DELETE returns 204 No Content, so None is success
                # Mark as deleted in Odoo
                self.write({
                    'sync_status': 'deleted',
                    'last_sync': fields.Datetime.now(),
                    'sync_error': False
                })
                
                _logger.info(f'Successfully deleted bucket {self.name} from Microsoft Planner')
                return True
            else:
                raise UserError('Failed to delete bucket: No response data returned')
                
        except Exception as e:
            _logger.error(f'Error deleting bucket: {str(e)}')
            self.write({
                'sync_status': 'error',
                'sync_error': f'Failed to delete: {str(e)}'
            })
            raise UserError(_(f'Error deleting bucket: {str(e)}'))

    def action_delete_planner_bucket(self):
        """Action to delete bucket from Microsoft Planner"""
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
            
            success = self.delete_planner_bucket(user_config)
            
            if success:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Success'),
                        'message': _('Bucket deleted from Microsoft Planner successfully!'),
                        'type': 'success',
                    }
                }
            else:
                raise UserError(_('Failed to delete bucket from Microsoft Planner'))
                
        except Exception as e:
            raise UserError(_(f'Error deleting bucket: {str(e)}'))

    def sync_premium_project_bucket(self,plan):
        """Sync this specific bucket"""
        self.ensure_one()
        try:
            # Get any active user config with credentials
            bucket_rep = self.credential_id.call_datavese_api(f'/msdyn_projectbuckets')
            if bucket_rep:
                bucket_data = bucket_rep.get('value', [])
                for bucket in bucket_data:
                    bucket_vals = {
                        'planner_id': bucket.get('msdyn_projectbucketid'),
                        'name': bucket.get('msdyn_name', ''),
                        'plan_id': plan.id,
                        'order_hint': bucket.get('msdyn_displayorder', ''),
                        'created_date': bucket.get('createdDateTime'),
                        'last_modified_date': bucket.get('modifiedon'),
                        'etag': bucket.get('@odata.etag'),
                        'sync_status': 'synced',
                        'last_sync': fields.Datetime.now(),
                        'sync_error': False
                    }
                    existing_bucket = self.search([('planner_id', '=', bucket.get('msdyn_projectbucketid'))])
                    if existing_bucket:
                        existing_bucket.write(bucket_vals)
                        bucket_obj = existing_bucket
                    else:
                        bucket_obj = self.env['microsoft.planner.bucket'].create(bucket_vals)
                    bucket_obj._create_or_update_stage()

                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Success'),
                        'message': _('Bucket synchronized successfully!'),
                        'type': 'success',
                    }
                }
            else:
                error_msg = 'Failed to sync bucket: No bucket data returned'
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

