# -*- coding: utf-8 -*-
import logging
import re
import requests
import json
from datetime import datetime, timedelta, timezone
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)

ISO_RE = re.compile(
        r'^(?P<main>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})'
        r'(?P<fraction>\.\d+)?'
        r'(?P<tz>Z|[+\-]\d{2}:\d{2})?$'
    )

class MicrosoftPlannerPlan(models.Model):
    _name = 'microsoft.planner.plan'
    _description = 'Microsoft Planner Plan'
    _rec_name = 'title'

    

    user_config_id = fields.Many2one(
        "microsoft.user.config", required=True, ondelete="cascade"
    )
    # Microsoft Planner fields
    planner_id = fields.Char(string='Planner ID', required=True, help='Microsoft Planner Plan ID')
    title = fields.Char(string='Plan Title', required=True)
    description = fields.Text(string='Description')
    
    # Odoo mapping
    project_id = fields.Many2one('project.project', string='Odoo Project', 
                               help='Mapped Odoo project for this plan')
    
    # Owner information
    owner_id = fields.Char(string='Owner ID', help='Microsoft user ID of plan owner')
    owner_name = fields.Char(string='Owner Name', help='Display name of plan owner')
    
    # Group relationship
    group_id = fields.Many2one('microsoft.planner.group', string='Microsoft 365 Group',
                              help='Associated Microsoft 365 Group')
    
    # Plan details
    created_date = fields.Datetime(string='Created Date', readonly=True)
    last_modified_date = fields.Datetime(string='Last Modified', readonly=True)
    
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
    bucket_count = fields.Integer(string='Bucket Count', default=0, readonly=True)
    
    # Configuration
    is_active = fields.Boolean(string='Active', default=True)
    auto_sync = fields.Boolean(string='Auto Sync', default=True,
                             help='Automatically sync this plan')
    
    # Microsoft Graph API fields
    etag = fields.Char(string='ETag', readonly=True, help='Microsoft Graph API ETag for concurrency control')

    plan_type = fields.Selection([
        ('basic', 'Basic'),
        ('premium', 'Premium'),
    ], string='Plan Type', default='basic')

    _sql_constraints = [
        ('unique_planner_id', 'UNIQUE(planner_id)', 
         'Planner ID must be unique!')
    ]

    # @api.model
    # def create_from_planner_data(self, planner_data, config):
    #     """Create or update plan from Microsoft Planner data"""
    #     try:
    #         # Check if plan already exists
    #         existing_plan = self.search([('planner_id', '=', planner_data.get('id'))])
            
    #         plan_vals = {
    #             'planner_id': planner_data.get('id'),
    #             'title': planner_data.get('title', ''),
    #             'description': planner_data.get('description', ''),
    #             'owner_id': planner_data.get('owner'),
    #             'created_date': planner_data.get('createdDateTime'),
    #             'last_modified_date': planner_data.get('lastModifiedDateTime'),
    #             'etag': planner_data.get('@odata.etag'),
    #             'sync_status': 'synced',
    #             'last_sync': fields.Datetime.now(),
    #             'sync_error': False
    #         }
            
    #         if existing_plan:
    #             existing_plan.write(plan_vals)
    #             return existing_plan
    #         else:
    #             # Try to find matching project by name
    #             project = self.env['project.project'].search([
    #                 ('name', 'ilike', planner_data.get('title', ''))
    #             ], limit=1)
                
    #             if project:
    #                 plan_vals['project_id'] = project.id
    #             elif config.default_project_id:
    #                 plan_vals['project_id'] = config.default_project_id.id
                
    #             # Try to find associated group
    #             if planner_data.get('owner'):
    #                 group = self.env['microsoft.planner.group'].search([
    #                     ('group_id', '=', planner_data.get('owner'))
    #                 ], limit=1)
    #                 if group:
    #                     plan_vals['group_id'] = group.id
                
    #             return self.create(plan_vals)
                
    #     except Exception as e:
    #         _logger.error(f'Error creating plan from planner data: {str(e)}')
    #         raise UserError(_(f'Error creating plan: {str(e)}'))

    def action_sync_plan(self):
        """Sync this specific plan"""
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
            
            # Sử dụng method từ base module để gọi API
            # Get plan details from Microsoft using base module
            plan_data = user_config.credential_id.call_graph_api(f'/planner/plans/{self.planner_id}')
            
            if plan_data:
                
                # Update plan
                self.write({
                    'title': plan_data.get('title', self.title),
                    'description': plan_data.get('description', self.description),
                    'last_modified_date': plan_data.get('lastModifiedDateTime'),
                    'etag': plan_data.get('@odata.etag'),
                    'sync_status': 'synced',
                    'last_sync': fields.Datetime.now(),
                    'sync_error': False
                })
                
                # Sync tasks for this plan
                self._sync_plan_tasks(user_config)
                
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Success'),
                        'message': _('Plan synchronized successfully!'),
                        'type': 'success',
                    }
                }
            else:
                error_msg = 'Failed to sync plan: No plan data returned'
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

    def _sync_plan_tasks(self, user_config):
        """Sync tasks for this plan"""
        try:
            # Get tasks for this plan using base module
            tasks_response = user_config.credential_id.call_graph_api(f'/planner/plans/{self.planner_id}/tasks')
            
            if tasks_response:
                tasks_data = tasks_response.get('value', [])
                
                # Sync each task
                for task_data in tasks_data:
                    self.env["microsoft.planner.task"].create_from_planner_data_for_user(task_data, user_config, self)
                
                # Update task counts
                self.write({
                    'task_count': len(tasks_data),
                    'completed_task_count': len([t for t in tasks_data if t.get('percentComplete', 0) == 100])
                })
                
        except Exception as e:
            _logger.error(f'Error syncing plan tasks: {str(e)}')

    def action_create_project(self):
        """Create Odoo project for this plan"""
        self.ensure_one()
        
        if self.project_id:
            raise UserError(_('This plan already has a mapped project'))
        
        try:
            project = self.env['project.project'].create({
                'name': self.title,
                'description': self.description,
                'partner_id': False,
                'user_id': self.env.user.id,
            })
            
            self.write({'project_id': project.id})
            
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'project.project',
                'res_id': project.id,
                'view_mode': 'form',
                'target': 'current',
            }
            
        except Exception as e:
            raise UserError(_(f'Error creating project: {str(e)}'))

    def action_view_tasks(self):
        """View tasks for this plan"""
        self.ensure_one()
        
        return {
            'type': 'ir.actions.act_window',
            'name': f'Tasks - {self.title}',
            'res_model': 'microsoft.planner.task',
            'view_mode': 'tree,form',
            'domain': [('plan_id', '=', self.id)],
            'context': {'default_plan_id': self.id},
        }

    def action_view_buckets(self):
        """View buckets for this plan"""
        self.ensure_one()
        
        return {
            'type': 'ir.actions.act_window',
            'name': f'Buckets - {self.title}',
            'res_model': 'microsoft.planner.bucket',
            'view_mode': 'tree,form',
            'domain': [('plan_id', '=', self.id)],
            'context': {'default_plan_id': self.id},
        }

    @api.model
    def sync_plans(self, user_config, group_id, delegated=False, group_record=None):
        """Unified method to sync plans - all plans or from specific group"""
        try:
            if not user_config.sync_planner:
                raise UserError(_('Planner sync is not enabled for this user'))
            
            endpoint = f'/groups/{group_id}/planner/plans'
            log_prefix = f'from group {group_id}'
            
            # Get plans using base module
            plans_response = user_config.credential_id.call_graph_api(endpoint, delegated=delegated)
            # Get plans premium using base module
            if plans_response:
                plans_data = plans_response.get('value', [])

                synced_count = 0
                for plan_data in plans_data:
                    try:
                        self.create_from_planner_data(plan_data, user_config, group_record)
                        synced_count += 1
                    except Exception as e:
                        _logger.error(f'Error syncing plan {plan_data.get("id")}: {str(e)}')
                        continue
                
                _logger.info(f'Synced {synced_count} plans {log_prefix}')
                return synced_count
            else:
                raise UserError(f'Failed to get plans {log_prefix}: No plans data returned')
                
        except Exception as e:
            _logger.error(f'Error syncing plans {log_prefix}: {str(e)}')
            raise UserError(_(f'Error syncing plans: {str(e)}'))

    @api.model
    def create_from_planner_data(self, planner_data, user_config, group_record=None):
        """Unified method to create or update plan from Microsoft Planner data"""
        try:
            # Check if plan already exists
            existing_plan = self.search([('planner_id', '=', planner_data.get('id')),
                                         ('user_config_id', '=', user_config.id)])
            
            plan_vals = {
                'planner_id': planner_data.get('id'),
                'title': planner_data.get('title', ''),
                'description': planner_data.get('description', ''),
                'owner_id': planner_data.get('owner'),
                'created_date': self._parse_iso_dt(planner_data.get('createdDateTime')),
                'last_modified_date': self._parse_iso_dt(planner_data.get('lastModifiedDateTime')),
                'etag': planner_data.get('@odata.etag'),
                'sync_status': 'synced',
                'last_sync': fields.Datetime.now(),
                'sync_error': False,
                'user_config_id': user_config.id,
            }
            if group_record:
                plan_vals['group_id'] = group_record.id
            if existing_plan:
                existing_plan.write(plan_vals)
                return existing_plan
            else:
                # Try to find matching project by name
                project = self.env['project.project'].search([
                    ('name', 'ilike', planner_data.get('title', ''))
                ], limit=1)
                
                if project:
                    plan_vals['project_id'] = project.id
                elif hasattr(user_config, 'default_project_id') and user_config.default_project_id:
                    plan_vals['project_id'] = user_config.default_project_id.id
                
                # Try to find associated group
                if planner_data.get('owner'):
                    group = self.env['microsoft.planner.group'].search([
                        ('group_id', '=', planner_data.get('owner'))
                    ], limit=1)
                    if group:
                        plan_vals['group_id'] = group.id
                
                return self.create(plan_vals)
                
        except Exception as e:
            _logger.error(f'Error creating plan from planner data: {str(e)}')
            raise UserError(_(f'Error creating plan: {str(e)}'))

    @api.model
    def sync_plan_premium(self, user_config, credential):
        try:
            # Get plans premium using base module
            endpoint_premium = f'/msdyn_projects'
            if credential:
                plan_premium_response = credential.call_dataverse_api(endpoint_premium, delegated=False)
                if plan_premium_response:
                    plan_premium_data = plan_premium_response.get('value', [])
                    synced_count = 0
                    for plan in plan_premium_data:
                        try:
                            self.create_from_planner_premium_data(plan, user_config)
                            synced_count += 1
                        except Exception as e:
                            _logger.error(f'Error syncing plan premium {plan.get("msdyn_projectid")}: {str(e)}')
                            continue

                    _logger.info(f'Synced {synced_count}')
                    return synced_count
                else:
                    raise UserError(f'Failed to get plans: No plans data returned')

        except Exception as e:
            _logger.error(f'Error syncing plan premium: {str(e)}')
            raise UserError(_(f'Error syncing plans: {str(e)}'))

    def create_from_planner_premium_data(self, planner_data, user_config):
        """Unified method to create or update plan from Microsoft Planner premium data"""
        try:
            # Check if plan already exists
            existing_plan = self.search([('planner_id', '=', planner_data.get('msdyn_projectid'))])
            project = self.env['project.project'].search([
                ('name', '=', planner_data.get('msdyn_subject', ''))
            ], limit=1)
            plan_vals = {
                'planner_id': planner_data.get('msdyn_projectid'),
                'title': planner_data.get('msdyn_subject', ''),
                'description': planner_data.get('msdyn_description', ''),
                'owner_id': planner_data.get('_ownerid_value'),
                'created_date': self._parse_iso_dt(planner_data.get('createdon')),
                'last_modified_date': self._parse_iso_dt(planner_data.get('modifiedon')),
                'sync_status': 'synced',
                'plan_type': 'premium',
                'last_sync': fields.Datetime.now(),
                'sync_error': False,
                'user_config_id': user_config.id
            }
            if project:
                plan_vals['project_id'] = project.id
            else:
                try:
                    project = self.env['project.project'].create({
                        'name': planner_data.get('msdyn_subject', ''),
                        'description': planner_data.get('msdyn_description', ''),
                        'partner_id': False,
                        'microsoft_project_id': planner_data.get('msdyn_projectid','')
                    })

                    plan_vals['project_id'] = project.id
                except Exception as e:
                    raise UserError(_(f'Error creating project: {str(e)}'))
            if existing_plan:
                existing_plan.write(plan_vals)
                return existing_plan
            else:
                return self.create(plan_vals)

        except Exception as e:
            _logger.error(f'Error creating plan from planner data: {str(e)}')
            raise UserError(_(f'Error creating plan: {str(e)}'))

    def sync_plan_buckets(self):
        """Sync buckets (stages) for this plan"""
        try:
            # Get buckets for this plan using base module
            user_config = self.user_config_id
            buckets_response = user_config.credential_id.call_graph_api(f'/planner/plans/{self.planner_id}/buckets')
            
            if buckets_response:
                buckets_data = buckets_response.get('value', [])
                
                # Get or create project for this plan
                project = self.project_id
                if not project:
                    project = self.env['project.project'].create({
                        'name': self.title,
                        'description': self.description or '',
                        'user_id': user_config.user_id.id,
                    })
                    self.write({'project_id': project.id})
                
                # Import bucket model
                from .microsoft_planner_bucket import MicrosoftPlannerBucket
                
                # Create buckets using the new bucket model
                for bucket_data in buckets_data:
                    self.env[MicrosoftPlannerBucket].create_from_planner_data(bucket_data, self, user_config)
                
                # Update bucket count
                self.write({'bucket_count': len(buckets_data)})
                
                _logger.info(f'Synced {len(buckets_data)} buckets for plan {self.title}')
                return len(buckets_data)
            else:
                _logger.warning(f'No buckets found for plan {self.planner_id}')
                return 0
                
        except Exception as e:
            _logger.error(f'Error syncing buckets for plan {self.title}: {str(e)}')
            raise UserError(_(f'Error syncing buckets: {str(e)}'))

    def _create_stage_from_bucket(self, bucket_data, project):
        """Create project stage from Planner bucket"""
        try:
            bucket_name = bucket_data.get('name', 'Default Stage')
            bucket_id = bucket_data.get('id')
            
            # Check if stage already exists
            existing_stage = self.env['project.task.type'].search([
                ('name', '=', bucket_name),
                ('project_ids', 'in', project.id)
            ], limit=1)
            
            if not existing_stage:
                # Create new stage
                stage = self.env['project.task.type'].create({
                    'name': bucket_name,
                    'project_ids': [(6, 0, [project.id])],
                    'sequence': bucket_data.get('orderHint', '0'),
                })
                _logger.info(f'Created stage "{bucket_name}" for project {project.name}')
            else:
                _logger.info(f'Stage "{bucket_name}" already exists for project {project.name}')
                
        except Exception as e:
            _logger.error(f'Error creating stage from bucket {bucket_data.get("name")}: {str(e)}')

    def get_plan_details(self, user_config):
        """Get detailed information for this plan"""
        try:
            # Get plan details using base module
            details_response = user_config.credential_id.call_graph_api(f'/planner/plans/{self.planner_id}/details')
            
            if details_response:
                # Update plan with detailed information
                self.write({
                    'description': details_response.get('description', self.description),
                    'sync_status': 'synced',
                    'last_sync': fields.Datetime.now(),
                    'sync_error': False
                })
                
                # Handle category descriptions if available (placeholder for future implementation)
                if details_response.get('categoryDescriptions'):
                    _logger.info(f'Plan category sync not yet implemented for plan {self.title}')
                
                return details_response
            else:
                _logger.warning(f'No details found for plan {self.planner_id}')
                return None
                
        except Exception as e:
            _logger.error(f'Error getting plan details: {str(e)}')
            self.write({
                'sync_status': 'error',
                'sync_error': f'Failed to get details: {str(e)}'
            })
            return None

    def update_plan_details(self, details_data, user_config):
        """Update detailed information for this plan"""
        try:
            # Update plan details using base module
            response = user_config.credential_id.call_graph_api(
                f'/planner/plans/{self.planner_id}/details',
                method='PATCH',
                data=details_data
            )
            
            if response:
                # Update local plan record
                self.write({
                    'description': details_data.get('description', self.description),
                    'sync_status': 'synced',
                    'last_sync': fields.Datetime.now(),
                    'sync_error': False
                })
                
                return response
            else:
                raise UserError('Failed to update plan details: No response data returned')
                
        except Exception as e:
            _logger.error(f'Error updating plan details: {str(e)}')
            self.write({
                'sync_status': 'error',
                'sync_error': f'Failed to update details: {str(e)}'
            })
            raise UserError(_(f'Error updating plan details: {str(e)}'))

    def action_sync_buckets(self):
        """Action to sync buckets for this plan"""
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
            
            buckets_synced = self.sync_plan_buckets()
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Success'),
                    'message': _('Synced %d buckets successfully!') % buckets_synced,
                    'type': 'success',
                }
            }
            
        except Exception as e:
            raise UserError(_(f'Error syncing buckets: {str(e)}'))

    def action_get_plan_details(self):
        """Action to get plan details"""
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
            
            details = self.get_plan_details(user_config)
            
            if details:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Success'),
                        'message': _('Plan details synchronized successfully!'),
                        'type': 'success',
                    }
                }
            else:
                raise UserError(_('No plan details found'))
                
        except Exception as e:
            raise UserError(_(f'Error getting plan details: {str(e)}'))

    def _parse_iso_dt(self,value):
        """Parse ISO8601 (Graph) → datetime naive UTC (đúng chuẩn Odoo)."""
        if not value:
            return False
        s = str(value).strip()
        m = ISO_RE.match(s)
        if not m:
            return False

        main = m.group('main')
        frac = m.group('fraction') or ''
        tz = m.group('tz') or ''

        # Chuẩn hoá Z → +00:00
        if tz == 'Z':
            tz = '+00:00'

        # Cắt phần thập phân về 6 chữ số
        if frac:
            digits = frac[1:]  # bỏ dấu '.'
            digits = (digits + '000000')[:6]  # padding rồi cắt 6
            frac = '.' + digits

        norm = f"{main}{frac}{tz}"

        dt = datetime.fromisoformat(norm)
        # Đưa về UTC và bỏ tzinfo (Odoo lưu naive UTC)
        if dt.tzinfo:
            dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
        return dt