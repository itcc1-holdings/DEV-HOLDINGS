# -*- coding: utf-8 -*-

from odoo import api, Command, fields, models, _
import requests
import re
from datetime import datetime, timedelta, timezone

import logging
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)
ISO_RE = re.compile(
        r'^(?P<main>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})'
        r'(?P<fraction>\.\d+)?'
        r'(?P<tz>Z|[+\-]\d{2}:\d{2})?$'
    )

class MicrosoftUserConfig(models.Model):
    _inherit = 'microsoft.user.config'

    # Microsoft Planner integration fields
    sync_planner = fields.Boolean(
        string="Sync Planner", 
        default=False, 
        help="Enable Planner synchronization"
    )
    
    # Planner sync configuration
    planner_sync_direction = fields.Selection([
        ('bidirectional', 'Bidirectional'),
        ('odoo_to_planner', 'Odoo to Planner'),
        ('planner_to_odoo', 'Planner to Odoo')
    ], string='Planner Sync Direction', default='bidirectional')
    
    # Default mappings for Planner
    default_project_id = fields.Many2one('project.project', string='Default Project',
                                       help='Default Odoo project for new Planner tasks')
    
    # Planner sync status
    planner_last_sync = fields.Datetime(string="Last Planner Sync")
    planner_sync_status = fields.Selection([
        ('not_synced', 'Not Synced'),
        ('syncing', 'Syncing'),
        ('success', 'Success'),
        ('error', 'Error'),
    ], string="Planner Sync Status", default='not_synced')
    planner_sync_error = fields.Text(string="Planner Sync Error")
    
    # Planner statistics
    total_plans = fields.Integer(string="Total Plans", default=0)
    total_tasks = fields.Integer(
        string="Total Tasks",
        compute="_compute_total_tasks",
        store=True,
        help="Total number of tasks for this user on Odoo"
    )
    synced_tasks = fields.Integer(string="Synced Tasks", default=0)
    failed_tasks = fields.Integer(string="Failed Tasks", default=0)
    
    # Advanced Planner settings
    create_missing_users = fields.Boolean(
        string='Create Missing Users', 
        default=True,
        help='Create Odoo users for Planner users not found'
    )
    
    sync_comments = fields.Boolean(
        string='Sync Comments', 
        default=True,
        help='Synchronize task comments between systems'
    )
    
    sync_attachments = fields.Boolean(
        string='Sync Attachments', 
        default=True,
        help='Synchronize task attachments from Microsoft Planner'
    )
    
    sync_checklist = fields.Boolean(
        string='Sync Checklist', 
        default=True,
        help='Synchronize task checklist items from Microsoft Planner'
    )
    
    sync_references = fields.Boolean(
        string='Sync References', 
        default=True,
        help='Synchronize task references and links from Microsoft Planner'
    )

    @api.depends("user_id", "sync_planner")
    def _compute_total_tasks(self):
        """Compute total tasks count for this user"""
        for record in self:
            if record.sync_planner and record.user_id:
                record.total_tasks = self.env['project.task'].search_count([
                    ('user_ids', 'in', record.user_id.id)
                ])
            else:
                record.total_tasks = 0

    def get_user_groups(self):
        """Get Microsoft 365 groups that user is member of"""
        self.ensure_one()
        
        try:
            groups_data = self.call_user_graph_api('memberOf')
            groups = []
            if groups_data and 'value' in groups_data:
                for item in groups_data['value']:
                    # Check if it's a group (not directory role or other object types)
                    if item.get('@odata.type') == '#microsoft.graph.group':
                        groups.append({
                            'id': item.get('id'),
                            'display_name': item.get('displayName'),
                            'mail': item.get('mail'),
                            'description': item.get('description'),
                        })

                        try:
                            self.env['microsoft.planner.group'].create_from_planner_data(
                                item, 
                                self
                            )
                        except Exception as e:

                            continue
            
            _logger.info(f'Found {len(groups)} groups for user {self.email}')
            return groups
            
        except Exception as e:
            _logger.error(f'Failed to get user groups: {str(e)}')
            raise UserError(_('Failed to get user groups: %s') % str(e))

    def action_sync_planner(self):
        """Sync Planner data for this user"""
        self.ensure_one()
        
        try:
            if not self.sync_planner:
                raise UserError(_('Planner sync is not enabled for this user'))
            
            if not self.is_connected:
                raise UserError(_('Microsoft connection is not established'))
            
            self.write({'planner_sync_status': 'syncing'})

            user_groups = self.get_user_groups()
            total_plans_synced = 0
              
            for group in user_groups:
                group_id = group.get('id')
                group_name = group.get('display_name')
                
                _logger.info(f'Syncing plans for group: {group_name} ({group_id})')
                
                try:
                    group_record = self.env['microsoft.planner.group'].search([
                    ('group_id', '=', group_id)
                ], limit=1)
                    # Pass group_id to sync_plans
                    plans_synced = self.env["microsoft.planner.plan"].sync_plans(self, group_id, group_record)
                    total_plans_synced += plans_synced
                    if group_record:
                        group_record.write({
                            'plan_count': plans_synced,
                            'last_sync': fields.Datetime.now(),
                            'sync_status': 'synced',
                        })
                    _logger.info(f'Synced {plans_synced} plans for group {group_name}')
                except Exception as e:
                    _logger.error(f'Failed to sync plans for group {group_name}: {str(e)}')
                    # if group_record:
                    #     group_record.write({
                    #         'sync_status': 'error',
                    #         'sync_error': str(e),
                    #     })
                    continue

            sync_result = self.env["microsoft.planner.task"].sync_all_tasks_for_user(self)


            self.write({
                'planner_sync_status': 'success',
                'planner_last_sync': fields.Datetime.now(),
                'planner_sync_error': False,
                'synced_tasks': sync_result,
                'total_plans': total_plans_synced,
            })
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Success'),
                    'message': _('Planner synchronization completed successfully!'),
                    'type': 'success',
                }
            }
            
        except Exception as e:
            error_msg = f'Planner sync failed: {str(e)}'
            self.write({
                'planner_sync_status': 'error',
                'planner_sync_error': error_msg
            })
            raise UserError(_(error_msg))

    def action_sync_planner_premium(self):
        self.ensure_one()
        try:
            if not self.sync_planner:
                raise UserError(_('Planner sync is not enabled for this user'))

            if not self.is_connected:
                raise UserError(_('Microsoft connection is not established'))
            self.write({'planner_sync_status': 'syncing'})
            total_plans_synced = 0
            credential = self.env['microsoft.client.credentials'].search(
                [("is_active", "=", True), ('microsoft_api_type', '=', 'dataverse')], limit=1)
            if credential:
                plans_synced = self.env["microsoft.planner.plan"].sync_plan_premium(self, credential)
                total_plans_synced += plans_synced

                self.write({
                    'planner_sync_status': 'success',
                    'planner_last_sync': fields.Datetime.now(),
                    'planner_sync_error': False,
                    #'synced_tasks': sync_result,
                    'total_plans': total_plans_synced,
                })

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Success'),
                    'message': _('Planner synchronization completed successfully!'),
                    'type': 'success',
                }
            }

        except Exception as e:
            error_msg = f'Planner Premium sync failed: {str(e)}'
            self.write({
                'planner_sync_status': 'error',
                'planner_sync_error': error_msg
            })
            raise UserError(_(error_msg))

    def action_view_planner_tasks(self):
        """View Planner tasks for this user"""
        self.ensure_one()
        return {
            'name': _('Planner Tasks - %s') % self.user_id.name,
            'type': 'ir.actions.act_window',
            'res_model': 'project.task',
            'view_mode': 'tree,form',
            'domain': [('user_ids', 'in', self.user_id.id)],
            'context': {
                'default_user_id': self.user_id.id,
                'search_default_user_id': self.user_id.id,
            },
        }

    def action_view_planner_plans(self):
        """View Planner plans for this user"""
        self.ensure_one()
        return {
            'name': _('Planner Plans - %s') % self.user_id.name,
            'type': 'ir.actions.act_window',
            'res_model': 'microsoft.planner.plan',
            'view_mode': 'tree,form',
            'context': {},
        }

    @api.model
    def _cron_sync_planner_tasks(self):
        """Cron job for automatic synchronization of Planner tasks"""
        # Get all user configs with Planner sync enabled
        user_configs = self.search([
            ('sync_planner', '=', True),
            ('is_active', '=', True), 
            ('is_connected', '=', True),
        ])
        
        if not user_configs:
            _logger.warning('No active Microsoft Planner user configurations found')
            return
            
        total_synced = 0
        for user_config in user_configs:
            try:
                user_config.ensure_one()
                user_config.write({'planner_sync_status': 'syncing'})

                user_groups = user_config.get_user_groups()
                total_plans_synced = 0
                
                for group in user_groups:
                    group_id = group.get('id')
                    group_name = group.get('display_name')
                    
                    _logger.info(f'Syncing plans for group: {group_name} ({group_id})')
                    
                    try:
                        group_record = self.env['microsoft.planner.group'].search([
                            ('group_id', '=', group_id)
                        ], limit=1)
                        
                        # ✅ Pass user_config và group_record
                        plans_synced = self.env["microsoft.planner.plan"].sync_plans(
                            user_config, 
                            group_id, 
                            group_record
                        )
                        total_plans_synced += plans_synced
                        
                        if group_record:
                            group_record.write({
                                'plan_count': plans_synced,
                                'last_sync': fields.Datetime.now(),
                                'sync_status': 'synced',
                            })
                    except Exception as e:
                        _logger.error(f'Failed to sync plans for group {group_name}: {str(e)}')
                        continue
                sync_result = self.env["microsoft.planner.task"].sync_all_tasks_for_user(user_config)
                total_synced += sync_result
                
                user_config.write({
                    'planner_sync_status': 'success',
                    'planner_last_sync': fields.Datetime.now(),
                    'planner_sync_error': False,
                    'synced_tasks': sync_result,
                })
                
                _logger.info(f'Microsoft Planner sync completed for user {user_config.user_id.name}')
                
            except Exception as e:
                error_msg = f'Automatic sync failed for user {user_config.user_id.name}: {str(e)}'
                user_config.write({
                    'planner_sync_status': 'error',
                    'planner_sync_error': error_msg
                })
                _logger.error(error_msg)
        
        _logger.info(f'Microsoft Planner sync completed for {len(user_configs)} users, total tasks: {total_synced}')

    def action_sync_user_tasks(self):
        """Sync tasks assigned to current user"""
        self.ensure_one()
        
        try:
            if not self.sync_planner:
                raise UserError(_('Planner sync is not enabled for this user'))
            
            if not self.is_connected:
                raise UserError(_('Microsoft connection is not established'))
            
            self.write({'planner_sync_status': 'syncing'})

            sync_result = self.env["microsoft.planner.task"].sync_user_tasks(self)

            self.write({
                'planner_sync_status': 'success',
                'planner_last_sync': fields.Datetime.now(),
                'planner_sync_error': False,
                'synced_tasks': sync_result,
            })

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Success'),
                    'message': _('User tasks synchronization completed successfully! Synced %d tasks.') % sync_result,
                    'type': 'success',
                }
            }
            
        except Exception as e:
            error_msg = f'User tasks sync failed: {str(e)}'
            self.write({
                'planner_sync_status': 'error',
                'planner_sync_error': error_msg
            })
            raise UserError(_(error_msg))

    def action_sync_user_planner_premium_tasks(self):
        """Sync tasks assigned to current user"""
        self.ensure_one()

        try:
            if not self.sync_planner:
                raise UserError(_('Planner sync is not enabled for this user'))

            if not self.is_connected:
                raise UserError(_('Microsoft connection is not established'))

            self.write({'planner_sync_status': 'syncing'})

            credential = self.env['microsoft.client.credentials'].search(
                [("is_active", "=", True), ('microsoft_api_type', '=', 'dataverse')], limit=1)
            sync_result = 0
            if credential:
                sync_result = self.env["microsoft.planner.task"].sync_all_premium_tasks_for_user(self, credential)
                self.env.cr.commit()
                for task in self.env["microsoft.planner.task"].search([('plan_task_type', '=', 'premium')]):
                    if task:
                        parent_task = task.parent_task
                        parent = self.env["microsoft.planner.task"].search([('planner_id', '=', parent_task)], limit=1)
                        if parent:
                            task.parent_id = parent.id
                            task.odoo_task_id.parent_id = task.parent_id.odoo_task_id.id
                            # if len(task.odoo_task_id.user_ids) <= 0:
                        self._map_user_plan_premium(credential, task)

            self.write({
                'planner_sync_status': 'success',
                'planner_last_sync': fields.Datetime.now(),
                'planner_sync_error': False,
                'synced_tasks': sync_result,
            })

            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Success'),
                    'message': _('User tasks synchronization completed successfully! Synced %d tasks.') % sync_result,
                    'type': 'success',
                }
            }

        except Exception as e:
            error_msg = f'User tasks sync failed: {str(e)}'
            self.write({
                'planner_sync_status': 'error',
                'planner_sync_error': error_msg
            })
            raise UserError(_(error_msg))

    def _map_user_plan_premium(self, credential, task):
        filer_resource = f'$filter=_msdyn_taskid_value eq {task.planner_id}'
        _logger.info(f'Resourceassignment for {task.planner_id}:{task.title}')
        resource_assignment = credential.call_dataverse_api(
            f'/msdyn_resourceassignments?{filer_resource}')
        if resource_assignment:
            resource_data = resource_assignment.get('value', [])
            for resource in resource_data:
                taskid_value = resource.get('_msdyn_taskid_value')
                bookable_resource_id = resource.get('_msdyn_bookableresourceid_value')
                filter_block = f'$filter=bookableresourceid eq {bookable_resource_id}'
                bookable_resource_rp = credential.call_dataverse_api(
                    f'/bookableresources?{filter_block}')
                if bookable_resource_rp:
                    bookable_resource_data = bookable_resource_rp.get('value', [])
                    for bookable_resource in bookable_resource_data:
                        _userid_value = bookable_resource.get('_userid_value')
                        filter_users = f'$filter=systemuserid eq {_userid_value}'
                        user_rp = credential.call_dataverse_api(f'/systemusers?{filter_users}')
                        if user_rp:
                            user_data = user_rp.get('value', [])
                            for user in user_data:
                                email = user.get('internalemailaddress') or user_data.get(
                                    'domainname')
                                user_name = user.get('yomifullname', 'Unknown User')
                                if email:
                                    # Try to find Odoo user by email
                                    odoo_user = self.env['res.users'].search([
                                        ('email', '=', email)
                                    ], limit=1)

                                    if odoo_user:
                                        # Create user mapping using base module
                                        self.env['project.task'].browse(task.odoo_task_id.id).write(
                                            {'user_ids': [(6, 0, [odoo_user.id])]})
                                        # self.env['project.task.user.rel'].create({'user_id': odoo_user.id,'task_id': task.id})
                                        _logger.info(
                                            f'Found {task.odoo_task_id.name} for user {odoo_user.name, odoo_user.email}')

                                        # Create new Odoo user if configured
                                    else:
                                        new_odoo_user = self.env['res.users'].create({
                                            'name': user_name,
                                            'email': email,
                                            'login': email,
                                            'password': 'test123'  # Temporary password
                                        })
                                        # Create user mapping using base module
                                        self.env['project.task'].browse(task.odoo_task_id.id).write(
                                            {'user_ids': [(6, 0, [new_odoo_user.id])]})
                                        # task.odoo_task_id.user_ids = [new_odoo_user.id]
                                        # task.write({"user_ids": [Command.create({"user_id": new_odoo_user.id})]})
                                        _logger.info(f'Found {task.odoo_task_id.name} for user {new_odoo_user.email}')
                                    user_config = self.env['microsoft.user.config'].search([
                                        ('email', '=', email)
                                    ], limit=1)
                                    if len(user_config) == 0:
                                        new_config = self.env['microsoft.user.config'].create({
                                            'email': email,
                                            'name': user_name,
                                            'user_id': odoo_user.id,
                                            'credential_id': credential.id
                                        })


    def action_sync_project_bucket(self):
        """Sync this specific bucket"""
        self.ensure_one()
        try:
            # Get any active user config with credentials
            credential = self.env['microsoft.client.credentials'].search(
                [("is_active", "=", True), ('microsoft_api_type', '=', 'dataverse')], limit=1)
            bucket_rep = credential.call_dataverse_api(f'/msdyn_projectbuckets')
            if bucket_rep:
                bucket_data = bucket_rep.get('value', [])
                for bucket in bucket_data:
                    plan = self.env['microsoft.planner.plan'].search(
                        [('planner_id', '=', bucket.get('_msdyn_project_value'))])

                    bucket_vals = {
                        'planner_id': bucket.get('msdyn_projectbucketid'),
                        'name': bucket.get('msdyn_name', ''),
                        'plan_id': plan.id if plan else None,
                        'order_hint': bucket.get('msdyn_displayorder', ''),
                        'created_date': self._parse_iso_dt(bucket.get('createdDateTime')),
                        'last_modified_date': self._parse_iso_dt(bucket.get('modifiedon')),
                        'etag': bucket.get('@odata.etag'),
                        'sync_status': 'synced',
                        'last_sync': fields.Datetime.now(),
                        'sync_error': False
                    }
                    existing_bucket = self.env['microsoft.planner.bucket'].search([('planner_id', '=', bucket.get('msdyn_projectbucketid'))])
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
                self.env['microsoft.planner.bucket'].write({
                    'sync_status': 'error',
                    'sync_error': error_msg
                })
                raise UserError(_(error_msg))

        except Exception as e:
            error_msg = f'Sync failed: {str(e)}'
            self.env['microsoft.planner.bucket'].write({
                'sync_status': 'error',
                'sync_error': error_msg
            })
            raise UserError(_(error_msg))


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


# Legacy ResUsers class removed - all functionality moved to microsoft.user.config
