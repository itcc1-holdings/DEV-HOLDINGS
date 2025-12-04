# -*- coding: utf-8 -*-
import logging
import re
import requests
import json
from datetime import datetime, timedelta, timezone

from reportlab.lib.colors import limegreen

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools import date_utils

_logger = logging.getLogger(__name__)
ISO_RE = re.compile(
        r'^(?P<main>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})'
        r'(?P<fraction>\.\d+)?'
        r'(?P<tz>Z|[+\-]\d{2}:\d{2})?$'
    )

class MicrosoftPlannerTask(models.Model):
    _name = 'microsoft.planner.task'
    _description = 'Microsoft Planner Task'
    _rec_name = 'title'
    _order = 'due_date, priority desc, create_date'

    # Microsoft Planner fields
    planner_id = fields.Char(string='Planner Task ID', required=True, help='Microsoft Planner Task ID')
    title = fields.Char(string='Task Title', required=True)
    description = fields.Text(string='Description')
    
    user_config_id = fields.Many2one(
        "microsoft.user.config", required=True, ondelete="cascade"
    )
    # Plan relationship
    plan_id = fields.Many2one('microsoft.planner.plan', string='Plan', required=True,
                            ondelete='cascade')
    
    
    # Odoo mapping
    odoo_task_id = fields.Many2one('project.task', string='Odoo Task',
                                 help='Mapped Odoo task for this planner task')
    
    # Task details
    due_date = fields.Datetime(string='Due Date')
    start_date = fields.Datetime(string='Start Date')
    completed_date = fields.Datetime(string='Completed Date', readonly=True)
    
    # Assignments
    assigned_to = fields.Char(string='Assigned To ID', help='Microsoft user ID of assignee')
    assigned_to_name = fields.Char(string='Assigned To Name', help='Display name of assignee')
    odoo_user_id = fields.Many2one('res.users', string='Odoo User',
                                 help='Mapped Odoo user for this task')
    
    # Task status and progress
    percent_complete = fields.Integer(string='Progress (%)', default=0,
                                    help='Task completion percentage (0-100)')
    
    priority = fields.Selection([
        ('urgent', 'Urgent'),
        ('important', 'Important'),
        ('medium', 'Medium'),
        ('low', 'Low')
    ], string='Priority', default='medium')
    
    # Task categories
    category_id = fields.Char(string='Category ID', help='Microsoft Planner category ID')
    category_name = fields.Char(string='Category Name', help='Microsoft Planner category name')
    
    # Task details (checklist, references, attachments)
    checklist = fields.Text(string='Checklist', help='Task checklist items (JSON format)')
    references = fields.Text(string='References', help='Task references and links (JSON format)')
    attachments = fields.Text(string='Attachments', help='Task attachments (JSON format)')
    conversation_thread_id = fields.Char(string='Conversation Thread ID', 
                                       help='Microsoft Teams conversation thread ID')
    preview_type = fields.Selection([
        ('automatic', 'Automatic'),
        ('noPreview', 'No Preview'),
        ('checklist', 'Checklist'),
        ('description', 'Description'),
        ('reference', 'Reference')
    ], string='Preview Type', default='automatic', 
       help='Type of content to show as task preview')
    
    # Computed fields for display
    checklist_display = fields.Text(string='Checklist Display', compute='_compute_checklist_display')
    references_display = fields.Text(string='References Display', compute='_compute_references_display')
    attachments_display = fields.Text(string='Attachments Display', compute='_compute_attachments_display')
    
    # Sync information
    sync_status = fields.Selection([
        ('synced', 'Synced'),
        ('pending', 'Pending'),
        ('error', 'Error'),
        ('not_synced', 'Not Synced')
    ], string='Sync Status', default='not_synced')
    
    last_sync = fields.Datetime(string='Last Sync', readonly=True)
    sync_error = fields.Text(string='Sync Error', readonly=True)
    
    # Microsoft Graph API fields
    etag = fields.Char(string='ETag', readonly=True, help='Microsoft Graph API ETag for concurrency control')
    created_date = fields.Datetime(string='Created Date', readonly=True)
    last_modified_date = fields.Datetime(string='Last Modified', readonly=True)

    parent_id = fields.Many2one('microsoft.planner.task', string='Parent Task ID')
    parent_task = fields.Char(string='Parent Task')
    outline_level = fields.Integer(string='Outline Level')
    plan_task_type = fields.Selection(related='plan_id.plan_type', string='Plan Task Type', store=True)

    _sql_constraints = [
        ('unique_planner_task_id', 'UNIQUE(planner_id)', 
         'Planner Task ID must be unique!')
    ]

    @api.depends('checklist')
    def _compute_checklist_display(self):
        """Compute checklist display"""
        for record in self:
            record.checklist_display = record.get_checklist_display()

    @api.depends('references')
    def _compute_references_display(self):
        """Compute references display"""
        for record in self:
            record.references_display = record.get_references_display()

    @api.depends('attachments')
    def _compute_attachments_display(self):
        """Compute attachments display"""
        for record in self:
            record.attachments_display = record.get_attachments_display()

    @api.model
    def create_from_planner_data_for_user(self, task_data, user_config, plan=None):
        """Unified method to create or update task from Microsoft Planner data"""
        try:
            # Check if task already exists
            existing_task = self.search([('planner_id', '=', task_data.get('id'))])
            
            # Get plan if not provided
            if not plan:
                plan = self.env['microsoft.planner.plan'].search([
                    ('planner_id', '=', task_data.get('planId')),
                    ('user_config_id', '=', user_config.id)
                ], limit=1)
            
            if not plan:
                _logger.warning(f'Plan not found for task {task_data.get("id")}')
                return False
            
            task_vals = {
                'planner_id': task_data.get('id'),
                'title': task_data.get('title', ''),
                'description': task_data.get('description', ''),
                'plan_id': plan.id,
                'due_date': self._parse_iso_dt(task_data.get('dueDateTime')),
                'start_date': self._parse_iso_dt(task_data.get('startDateTime')),
                'completed_date': self._parse_iso_dt(task_data.get('completedDateTime')),
                'assigned_to': task_data.get('assignedTo'),
                'percent_complete': task_data.get('percentComplete', 0),
                'priority': self._map_priority(task_data.get('priority', 'medium')),
                'category_id': task_data.get('bucketId'),
                'created_date': self._parse_iso_dt(task_data.get('createdDateTime')),
                'last_modified_date': self._parse_iso_dt(task_data.get('lastModifiedDateTime')),
                'etag': task_data.get('@odata.etag'),
                'sync_status': 'synced',
                'last_sync': fields.Datetime.now(),
                'sync_error': False,
                'user_config_id': user_config.id,
            }
            
            # Map assigned user using user config
            if task_data.get('assignedTo'):
                odoo_user = self._map_microsoft_user_to_odoo_for_user(task_data.get('assignedTo'), user_config)
                if odoo_user:
                    task_vals['odoo_user_id'] = odoo_user.id
                    task_vals['assigned_to_name'] = odoo_user.name
            
            if existing_task:
                existing_task.write(task_vals)
                return existing_task
            else:
                # Create Odoo task if auto-sync is enabled
                if user_config.planner_sync_direction in ['bidirectional', 'planner_to_odoo']:
                    odoo_task = self._create_odoo_task_for_user(task_vals, user_config)
                    if odoo_task:
                        task_vals['odoo_task_id'] = odoo_task.id
                
                return self.create(task_vals)
                
        except Exception as e:
            _logger.error(f'Error creating task from planner data: {str(e)}')
            raise UserError(_(f'Error creating task: {str(e)}'))

    @api.model
    def create_from_planner_premium_data_for_user(self, task_data, user_config, plan=None):
        """Unified method to create or update task from Microsoft Planner data"""
        try:
            # Check if task already exists
            existing_task = self.search([('planner_id', '=', task_data.get('msdyn_projecttaskid'))])
            # Get plan if not provided
            if not plan:
                plan = self.env['microsoft.planner.plan'].search([
                    ('planner_id', '=', task_data.get('_msdyn_project_value')),
                    ('user_config_id', '=', user_config.id)
                ], limit=1)

            if not plan:
                _logger.warning(f'Plan not found for task {task_data.get("id")}')
                return False

            task_vals = {
                'planner_id': task_data.get('msdyn_projecttaskid'),
                'title': task_data.get('msdyn_subject', ''),
                'description': task_data.get('msdyn_description', ''),
                'plan_id': plan.id,
                'parent_task': task_data.get('_msdyn_parenttask_value'),
                'outline_level': task_data.get('msdyn_outlinelevel'),
                'due_date': self._parse_iso_dt(task_data.get('msdyn_scheduledend')),
                'start_date': self._parse_iso_dt(task_data.get('msdyn_start')),
                'completed_date': self._parse_iso_dt(task_data.get('msdyn_finish')),
                #'assigned_to': task_data.get('assignedTo'),
                'percent_complete': task_data.get('msdyn_progress', 0),
                'priority': self._map_priority(task_data.get('msdyn_priority', 'medium')),
                'category_id': task_data.get('_msdyn_projectbucket_value'),
                'created_date': self._parse_iso_dt(task_data.get('createdon')),
                'last_modified_date': self._parse_iso_dt(task_data.get('modifiedon')),
                'etag': task_data.get('@odata.etag'),
                'sync_status': 'synced',
                'last_sync': fields.Datetime.now(),
                'sync_error': False,
                'user_config_id': user_config.id,
            }

            # Map assigned user using user config
            # if task_data.get('assignedTo'):
            #     odoo_user = self._map_premium_microsoft_user_to_odoo(task_data.get('assignedTo'), user_config)
            #     if odoo_user:
            #         task_vals['odoo_user_id'] = odoo_user.id
            #         task_vals['assigned_to_name'] = odoo_user.name

            if existing_task:
                existing_task.write(task_vals)
                return existing_task
            else:
                # Create Odoo task if auto-sync is enabled
                odoo_task = self._create_odoo_task_premium_for_user(task_vals, user_config)
                if odoo_task:
                    task_vals['odoo_task_id'] = odoo_task.id

                return self.create(task_vals)

        except Exception as e:
            _logger.error(f'Error creating task from planner data: {str(e)}')
            raise UserError(_(f'Error creating task: {str(e)}'))

    def _create_odoo_task_premium_for_user(self, task_vals, user_config):
        """Create Odoo task from planner task data using user configuration"""
        try:
            plan = self.env["microsoft.planner.plan"].browse(task_vals['plan_id'])
            project = plan.project_id or user_config.default_project_id
            task = self.env['project.task'].search([('microsoft_project_task_id','=',task_vals['planner_id'])], limit=1)
            if not project:
                _logger.warning('No project available for task creation')
                return False

            odoo_task_vals = {
                'name': task_vals['title'],
                'description': task_vals['description'] or '',
                'project_id': project.id,
                'microsoft_project_task_id': task_vals['planner_id'],
                # 'user_id': task_vals.get('odoo_user_id', user_config.user_id.id),
                'date_end': task_vals.get('due_date'),
                'microsoft_wbs_no': task_vals.get('outline_level'),
                'date_finished': task_vals.get('completed_date'),
                'planned_date_begin': task_vals.get('start_date'),
                'planned_date_end' : task_vals.get('due_date')
                # 'priority': self._map_priority_to_odoo(task_vals.get('priority', 'medium')),
                # 'kanban_state': 'normal',
            }

            # Set task state based on completion
            if task_vals.get('percent_complete', 0) == 100:
                odoo_task_vals['stage_id'] = self._get_completed_stage_id(project)
            else:
                odoo_task_vals['stage_id'] = self._get_default_stage_id(project)
            if not task:
                return self.env['project.task'].create(odoo_task_vals)
            else:
                task.write({
                'name': task_vals['title'],
                'description': task_vals['description'] or '',
                'date_deadline': task_vals.get('due_date'),
                'microsoft_wbs_no': task_vals.get('outline_level'),
                'date_assign': task_vals.get('start_date'),
                # 'priority': self._map_priority_to_odoo(task_vals.get('priority', 'medium')),
                # 'kanban_state': 'normal',
            })

        except Exception as e:
            _logger.error(f'Error creating Odoo task for user: {str(e)}')
            return False

    def _map_priority(self, planner_priority):
        """Map Microsoft Planner priority to Odoo priority"""
        priority_mapping = {
            'urgent': 'urgent',
            'important': 'important',
            'medium': 'medium',
            'low': 'low'
        }
        return priority_mapping.get(planner_priority, 'medium')

    def _map_microsoft_user_to_odoo(self, microsoft_user_id, config):
        """Map Microsoft user ID to Odoo user"""
        try:
            # Sử dụng user config từ base module
            # Check if user mapping exists
            user_config = self.env['microsoft.user.config'].search([
                ('microsoft_user_id', '=', microsoft_user_id)
            ], limit=1)
            
            if user_config and user_config.user_id:
                return user_config.user_id
            
            # Try to find by email if available
            if config.create_missing_users:
                # Sử dụng method từ base module để gọi API
                # Get user details from Microsoft Graph API using base module
                user_data = config.credential_id.call_graph_api(f'/users/{microsoft_user_id}')
                
                if user_data:
                    email = user_data.get('mail') or user_data.get('userPrincipalName')
                    
                    if email:
                        # Try to find Odoo user by email
                        odoo_user = self.env['res.users'].search([
                            ('email', '=', email)
                        ], limit=1)
                        
                        if odoo_user:
                            # Create user mapping using base module
                            self.env['microsoft.user.config'].create({
                                'microsoft_user_id': microsoft_user_id,
                                'email': email,
                                'name': user_data.get('displayName', ''),
                                'user_id': odoo_user.id,
                                'credential_id': config.credential_id.id
                            })
                            return odoo_user
                        
                        # Create new Odoo user if configured
                        if config.create_missing_users:
                            odoo_user = self.env['res.users'].create({
                                'name': user_data.get('displayName', 'Unknown User'),
                                'email': email,
                                'login': email,
                                'password': 'changeme123'  # Temporary password
                            })
                            
                            # Create user mapping using base module
                            self.env['microsoft.user.config'].create({
                                'microsoft_user_id': microsoft_user_id,
                                'email': email,
                                'name': user_data.get('displayName', ''),
                                'user_id': odoo_user.id,
                                'credential_id': config.credential_id.id
                            })
                            return odoo_user
            
            return False
            
        except Exception as e:
            _logger.error(f'Error mapping Microsoft user {microsoft_user_id}: {str(e)}')
            return False

    def _map_microsoft_user_to_odoo_for_user(self, microsoft_user_id, user_config):
        """Map Microsoft user ID to Odoo user using user configuration"""
        try:
            # Check if user mapping exists
            target_user_config = self.env['microsoft.user.config'].search([
                ('microsoft_user_id', '=', microsoft_user_id)
            ], limit=1)
            
            if target_user_config and target_user_config.user_id:
                return target_user_config.user_id
            
            # Try to find by email if available
            if user_config.create_missing_users:
                # Get user details from Microsoft Graph API using user config
                user_data = user_config.credential_id.call_graph_api(f'/users/{microsoft_user_id}')
                
                if user_data:
                    email = user_data.get('mail') or user_data.get('userPrincipalName')
                    
                    if email:
                        # Try to find Odoo user by email
                        odoo_user = self.env['res.users'].search([
                            ('email', '=', email)
                        ], limit=1)
                        
                        if odoo_user:
                            # Create user mapping using base module
                            self.env['microsoft.user.config'].create({
                                'microsoft_user_id': microsoft_user_id,
                                'email': email,
                                'name': user_data.get('displayName', ''),
                                'user_id': odoo_user.id,
                                'credential_id': user_config.credential_id.id
                            })
                            return odoo_user
                        
                        # Create new Odoo user if configured
                        if user_config.create_missing_users:
                            odoo_user = self.env['res.users'].create({
                                'name': user_data.get('displayName', 'Unknown User'),
                                'email': email,
                                'login': email,
                                'password': 'changeme123'  # Temporary password
                            })
                            
                            # Create user mapping using base module
                            self.env['microsoft.user.config'].create({
                                'microsoft_user_id': microsoft_user_id,
                                'email': email,
                                'name': user_data.get('displayName', ''),
                                'user_id': odoo_user.id,
                                'credential_id': user_config.credential_id.id
                            })
                            return odoo_user
            
            return False
            
        except Exception as e:
            _logger.error(f'Error mapping Microsoft user {microsoft_user_id} for user config: {str(e)}')
            return False

    def _create_odoo_task(self, task_vals, config):
        """Create Odoo task from planner task data"""
        try:
            plan = self.env["microsoft.planner.plan"].browse(task_vals['plan_id'].id)
            project = plan.project_id or config.default_project_id
            if not project:
                _logger.warning('No project available for task creation')
                return False
            
            odoo_task_vals = {
                'name': task_vals['title'],
                'description': task_vals['description'] or '',
                'project_id': project.id,
                'user_id': task_vals.get('odoo_user_id', config.default_user_id.id if config.default_user_id else False),
                'date_deadline': self._parse_iso_dt(task_vals.get('due_date')),
                'date_assign': self._parse_iso_dt(task_vals.get('start_date')),
                'priority': self._map_priority_to_odoo(task_vals.get('priority', 'medium')),
                'kanban_state': 'normal',
            }
            
            # Set task state based on completion
            if task_vals.get('percent_complete', 0) == 100:
                odoo_task_vals['stage_id'] = self._get_completed_stage_id(project)
            else:
                odoo_task_vals['stage_id'] = self._get_default_stage_id(project)
            
            return self.env['project.task'].create(odoo_task_vals)
            
        except Exception as e:
            _logger.error(f'Error creating Odoo task: {str(e)}')
            return False

    def _create_odoo_task_for_user(self, task_vals, user_config):
        """Create Odoo task from planner task data using user configuration"""
        try:
            plan = self.env["microsoft.planner.plan"].browse(task_vals['plan_id'].id)
            project = plan.project_id or user_config.default_project_id
            if not project:
                _logger.warning('No project available for task creation')
                return False
            
            odoo_task_vals = {
                'name': task_vals['title'],
                'description': task_vals['description'] or '',
                'project_id': project.id,
                'user_id': task_vals.get('odoo_user_id', user_config.user_id.id),
                'date_deadline': task_vals.get('due_date'),
                'date_assign': task_vals.get('start_date'),
                'priority': self._map_priority_to_odoo(task_vals.get('priority', 'medium')),
                'kanban_state': 'normal',
            }
            
            # Set task state based on completion
            if task_vals.get('percent_complete', 0) == 100:
                odoo_task_vals['stage_id'] = self._get_completed_stage_id(project)
            else:
                odoo_task_vals['stage_id'] = self._get_default_stage_id(project)
            
            return self.env['project.task'].create(odoo_task_vals)
            
        except Exception as e:
            _logger.error(f'Error creating Odoo task for user: {str(e)}')
            return False

    def _map_priority_to_odoo(self, planner_priority):
        """Map planner priority to Odoo task priority"""
        priority_mapping = {
            'urgent': '1',
            'important': '2',
            'medium': '3',
            'low': '4'
        }
        return priority_mapping.get(planner_priority, '3')

    def _get_default_stage_id(self, project):
        """Get default stage for project"""
        return project.type_ids and project.type_ids[0].id or False

    def _get_completed_stage_id(self, project):
        """Get completed stage for project"""
        completed_stage = project.type_ids.filtered(lambda s: s.name.lower() in ['done', 'completed', 'finished'])
        return completed_stage and completed_stage[0].id or self._get_default_stage_id(project)

    def action_sync_task(self):
        """Sync this specific task"""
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
            # Get task details from Microsoft using base module
            task_data = user_config.credential_id.call_graph_api(f'/planner/tasks/{self.planner_id}')
            
            if task_data:
                
                # Update task
                self.create_from_planner_data_for_user(task_data, user_config, self.plan_id)
                
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Success'),
                        'message': _('Task synchronized successfully!'),
                        'type': 'success',
                    }
                }
            else:
                error_msg = 'Failed to sync task: No task data returned'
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

    def action_create_odoo_task(self):
        """Create Odoo task for this planner task"""
        self.ensure_one()
        
        if self.odoo_task_id:
            raise UserError(_('This task already has a mapped Odoo task'))
        
        try:
            # Get any active user config with credentials
            user_config = self.env['microsoft.user.config'].search([
                ('sync_planner', '=', True),
                ('is_connected', '=', True),
                ('credential_id', '!=', False)
            ], limit=1)
            
            if not user_config:
                raise UserError(_('No active Microsoft Planner configuration found'))
                
            odoo_task = self._create_odoo_task_for_user({
                'title': self.title,
                'description': self.description,
                'plan_id': self.plan_id,
                'due_date': self.due_date,
                'start_date': self.start_date,
                'odoo_user_id': self.odoo_user_id,
                'priority': self.priority
            }, user_config)
            
            if odoo_task:
                self.write({'odoo_task_id': odoo_task.id})
                
                return {
                    'type': 'ir.actions.act_window',
                    'res_model': 'project.task',
                    'res_id': odoo_task.id,
                    'view_mode': 'form',
                    'target': 'current',
                }
            else:
                raise UserError(_('Failed to create Odoo task'))
                
        except Exception as e:
            raise UserError(_(f'Error creating Odoo task: {str(e)}'))

    @api.model
    def sync_all_tasks(self, config):
        """Sync all tasks from Microsoft Planner"""
        try:
            # First sync all plans
            plan_model = self.env['microsoft.planner.plan']
            plans_synced = plan_model.sync_plans(config)
            
            # Then sync tasks for each plan
            plans = plan_model.search([('is_active', '=', True)])
            total_tasks_synced = 0
            
            for plan in plans:
                if plan.auto_sync:
                    try:
                        plan._sync_plan_tasks(config)
                        total_tasks_synced += plan.task_count
                    except Exception as e:
                        _logger.error(f'Error syncing tasks for plan {plan.title}: {str(e)}')
            
            _logger.info(f'Synced {total_tasks_synced} tasks from Microsoft Planner')
            return total_tasks_synced
            
        except Exception as e:
            _logger.error(f'Error syncing all tasks: {str(e)}')
            raise UserError(_(f'Error syncing tasks: {str(e)}'))

    @api.model
    def sync_all_tasks_for_user(self, user_config):
        """Sync all tasks for a specific user configuration"""
        try:
            if not user_config.sync_planner:
                raise UserError(_('Planner sync is not enabled for this user'))
            
            # First sync all plans
            plan_model = self.env['microsoft.planner.plan']
            # plans_synced = plan_model.sync_plans(user_config)
            
            # Then sync tasks for each plan
            plans = plan_model.search([('is_active', '=', True)])
            total_tasks_synced = 0
            
            for plan in plans:
                if plan.auto_sync:
                    try:
                        plan._sync_plan_tasks(user_config)
                        total_tasks_synced += plan.task_count
                    except Exception as e:
                        _logger.error(f'Error syncing tasks for plan {plan.title}: {str(e)}')
            
            _logger.info(f'Synced {total_tasks_synced} tasks for user {user_config.user_id.name}')
            return total_tasks_synced
            
        except Exception as e:
            _logger.error(f'Error syncing tasks for user: {str(e)}')
            raise UserError(_(f'Error syncing tasks for user: {str(e)}'))

    @api.model
    def sync_user_tasks(self, user_config):
        """Sync tasks assigned to current user"""
        try:
            if not user_config.sync_planner:
                raise UserError(_('Planner sync is not enabled for this user'))
            
            # Get tasks assigned to current user using base module
            tasks_response = user_config.credential_id.call_graph_api(f'/users/{user_config.microsoft_user_id}/planner/tasks')
            if tasks_response:
                tasks_data = tasks_response.get('value', [])
                
                synced_count = 0
                for task_data in tasks_data:
                    try:
                        # Get plan for this task
                        plan = self.env['microsoft.planner.plan'].search([
                            ('planner_id', '=', task_data.get('planId'))
                        ], limit=1)
                        
                        if plan:
                            self.create_from_planner_data_for_user(task_data, user_config, plan)
                            synced_count += 1
                        else:
                            _logger.warning(f'Plan not found for user task {task_data.get("id")}')
                    except Exception as e:
                        _logger.error(f'Error syncing user task {task_data.get("id")}: {str(e)}')
                _logger.info(f'Synced {synced_count} user tasks for {user_config.user_id.name}')
                return synced_count
            else:
                _logger.info(f'No tasks found for user {user_config.user_id.name}')
                return 0
                
        except Exception as e:
            _logger.error(f'Error syncing user tasks: {str(e)}')
            raise UserError(_(f'Error syncing user tasks: {str(e)}'))

    @api.model
    def sync_all_premium_tasks_for_user(self, user_config, credential):
        try:
            if credential:
                tasks_premium_response = credential.call_dataverse_api(f'/msdyn_projecttasks',delegated=False)
                if tasks_premium_response:
                    tasks_premium_data = tasks_premium_response.get('value', [])
                    synced_count = 0
                    for task in tasks_premium_data:
                        try:
                            # Get plan for this task
                            plan_premium = self.env['microsoft.planner.plan'].search([
                                ('planner_id', '=', task.get('_msdyn_project_value'))
                            ], limit=1)
                            if plan_premium:
                                self.create_from_planner_premium_data_for_user(task, user_config, plan_premium)
                                synced_count += 1
                            else:
                                _logger.warning(f'Plan not found task {task.get("id")}')
                        except Exception as e:
                            _logger.error(f'Error syncing task {task.get("id")}: {str(e)}')

                    _logger.info(f'Synced {synced_count}')
                    return synced_count
                else:
                    _logger.info(f'No tasks found')
                    return 0

        except Exception as e:
            _logger.error(f'Error syncing tasks: {str(e)}')
            raise UserError(_(f'Error syncing user tasks: {str(e)}'))

    def get_task_details(self, user_config):
        """Get detailed information for this task"""
        try:
            # Get task details using base module
            details_response = user_config.credential_id.call_graph_api(f'/planner/tasks/{self.planner_id}/details')
            
            if details_response:
                # Prepare task details data
                task_details = {
                    'description': details_response.get('description', self.description),
                    'sync_status': 'synced',
                    'last_sync': fields.Datetime.now(),
                    'sync_error': False
                }
                
                # Handle checklist if available and enabled
                if details_response.get('checklist') and user_config.sync_checklist:
                    checklist_data = details_response.get('checklist', {})
                    task_details['checklist'] = json.dumps(checklist_data) if checklist_data else ''
                    _logger.info(f'Updated checklist for task {self.title}: {len(checklist_data)} items')
                
                # Handle references if available and enabled
                if details_response.get('references') and user_config.sync_references:
                    references_data = details_response.get('references', {})
                    task_details['references'] = json.dumps(references_data) if references_data else ''
                    _logger.info(f'Updated references for task {self.title}: {len(references_data)} items')
                
                # Handle attachments if available and enabled
                if details_response.get('attachments') and user_config.sync_attachments:
                    attachments_data = details_response.get('attachments', {})
                    task_details['attachments'] = json.dumps(attachments_data) if attachments_data else ''
                    _logger.info(f'Updated attachments for task {self.title}: {len(attachments_data)} items')
                
                # Handle conversation thread ID
                if details_response.get('conversationThreadId'):
                    task_details['conversation_thread_id'] = details_response.get('conversationThreadId')
                    _logger.info(f'Updated conversation thread for task {self.title}')
                
                # Handle preview type
                if details_response.get('previewType'):
                    task_details['preview_type'] = details_response.get('previewType')
                
                # Update task with all details
                self.write(task_details)
                
                return details_response
            else:
                _logger.warning(f'No details found for task {self.planner_id}')
                return None
                
        except Exception as e:
            _logger.error(f'Error getting task details: {str(e)}')
            self.write({
                'sync_status': 'error',
                'sync_error': f'Failed to get details: {str(e)}'
            })
            return None

    def update_task_details(self, details_data, user_config):
        """Update detailed information for this task"""
        try:
            # Update task details using base module
            response = user_config.credential_id.call_graph_api(
                f'/planner/tasks/{self.planner_id}/details',
                method='PATCH',
                data=details_data
            )
            
            if response:
                # Prepare update data
                update_data = {
                    'description': details_data.get('description', self.description),
                    'sync_status': 'synced',
                    'last_sync': fields.Datetime.now(),
                    'sync_error': False
                }
                
                # Update checklist if provided
                if 'checklist' in details_data:
                    checklist_data = details_data.get('checklist', {})
                    update_data['checklist'] = json.dumps(checklist_data) if checklist_data else ''
                
                # Update references if provided
                if 'references' in details_data:
                    references_data = details_data.get('references', {})
                    update_data['references'] = json.dumps(references_data) if references_data else ''
                
                # Update attachments if provided
                if 'attachments' in details_data:
                    attachments_data = details_data.get('attachments', {})
                    update_data['attachments'] = json.dumps(attachments_data) if attachments_data else ''
                
                # Update conversation thread ID if provided
                if 'conversationThreadId' in details_data:
                    update_data['conversation_thread_id'] = details_data.get('conversationThreadId')
                
                # Update preview type if provided
                if 'previewType' in details_data:
                    update_data['preview_type'] = details_data.get('previewType')
                
                # Update local task record
                self.write(update_data)
                
                return response
            else:
                raise UserError('Failed to update task details: No response data returned')
                
        except Exception as e:
            _logger.error(f'Error updating task details: {str(e)}')
            self.write({
                'sync_status': 'error',
                'sync_error': f'Failed to update details: {str(e)}'
            })
            raise UserError(_(f'Error updating task details: {str(e)}'))

    def delete_planner_task(self, user_config):
        """Delete this task from Microsoft Planner"""
        try:
            # Delete task from Microsoft Planner using base module
            response = user_config.credential_id.call_graph_api(
                f'/planner/tasks/{self.planner_id}',
                method='DELETE'
            )
            
            if response is not None:  # DELETE returns 204 No Content, so None is success
                # Mark as deleted in Odoo
                self.write({
                    'sync_status': 'deleted',
                    'last_sync': fields.Datetime.now(),
                    'sync_error': False
                })
                
                _logger.info(f'Successfully deleted task {self.title} from Microsoft Planner')
                return True
            else:
                raise UserError('Failed to delete task: No response data returned')
                
        except Exception as e:
            _logger.error(f'Error deleting task: {str(e)}')
            self.write({
                'sync_status': 'error',
                'sync_error': f'Failed to delete: {str(e)}'
            })
            raise UserError(_(f'Error deleting task: {str(e)}'))

    def get_checklist_items(self):
        """Get checklist items as a list"""
        try:
            if self.checklist:
                return json.loads(self.checklist)
            return []
        except (json.JSONDecodeError, TypeError):
            _logger.warning(f'Invalid checklist JSON for task {self.title}')
            return []

    def get_references(self):
        """Get references as a list"""
        try:
            if self.references:
                return json.loads(self.references)
            return []
        except (json.JSONDecodeError, TypeError):
            _logger.warning(f'Invalid references JSON for task {self.title}')
            return []

    def get_attachments(self):
        """Get attachments as a list"""
        try:
            if self.attachments:
                return json.loads(self.attachments)
            return []
        except (json.JSONDecodeError, TypeError):
            _logger.warning(f'Invalid attachments JSON for task {self.title}')
            return []

    def get_checklist_display(self):
        """Get formatted checklist for display"""
        try:
            checklist_items = self.get_checklist_items()
            if not checklist_items:
                return "No checklist items"
            
            formatted_items = []
            for item in checklist_items:
                if isinstance(item, dict):
                    title = item.get('title', 'Untitled')
                    is_completed = item.get('isChecked', False)
                    status = "✓" if is_completed else "○"
                    formatted_items.append(f"{status} {title}")
                else:
                    formatted_items.append(f"○ {item}")
            
            return "\n".join(formatted_items)
        except Exception as e:
            _logger.warning(f'Error formatting checklist for task {self.title}: {str(e)}')
            return "Error displaying checklist"

    def get_references_display(self):
        """Get formatted references for display"""
        try:
            references = self.get_references()
            if not references:
                return "No references"
            
            formatted_refs = []
            for ref in references:
                if isinstance(ref, dict):
                    title = ref.get('title', 'Untitled')
                    url = ref.get('url', '')
                    if url:
                        formatted_refs.append(f"• {title}: {url}")
                    else:
                        formatted_refs.append(f"• {title}")
                else:
                    formatted_refs.append(f"• {ref}")
            
            return "\n".join(formatted_refs)
        except Exception as e:
            _logger.warning(f'Error formatting references for task {self.title}: {str(e)}')
            return "Error displaying references"

    def get_attachments_display(self):
        """Get formatted attachments for display"""
        try:
            attachments = self.get_attachments()
            if not attachments:
                return "No attachments"
            
            formatted_attachments = []
            for attachment in attachments:
                if isinstance(attachment, dict):
                    name = attachment.get('name', 'Unknown file')
                    size = attachment.get('size', 0)
                    if size:
                        size_str = f" ({size} bytes)"
                    else:
                        size_str = ""
                    formatted_attachments.append(f"📎 {name}{size_str}")
                else:
                    formatted_attachments.append(f"📎 {attachment}")
            
            return "\n".join(formatted_attachments)
        except Exception as e:
            _logger.warning(f'Error formatting attachments for task {self.title}: {str(e)}')
            return "Error displaying attachments"

    def action_get_task_details(self):
        """Action to get task details"""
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
            
            details = self.get_task_details(user_config)
            
            if details:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Success'),
                        'message': _('Task details synchronized successfully!'),
                        'type': 'success',
                    }
                }
            else:
                raise UserError(_('No task details found'))
                
        except Exception as e:
            raise UserError(_(f'Error getting task details: {str(e)}'))

    def action_delete_planner_task(self):
        """Action to delete task from Microsoft Planner"""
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
            
            success = self.delete_planner_task(user_config)
            
            if success:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'title': _('Success'),
                        'message': _('Task deleted from Microsoft Planner successfully!'),
                        'type': 'success',
                    }
                }
            else:
                raise UserError(_('Failed to delete task from Microsoft Planner'))
                
        except Exception as e:
            raise UserError(_(f'Error deleting task: {str(e)}'))
        
    def _parse_iso_dt(self, value):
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
