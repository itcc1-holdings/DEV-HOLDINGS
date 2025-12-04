# -*- coding: utf-8 -*-
import logging
from odoo import api, fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

class Project(models.Model):
    _inherit = 'project.project'

    microsoft_project_id = fields.Char('Microsoft Project ID', readonly=True)


class ProjectTask(models.Model):
    _inherit = 'project.task'

    # Microsoft Planner integration fields
    planner_task_id = fields.Many2one('microsoft.planner.task', string='Planner Task',
                                    help='Linked Microsoft Planner task')
    
    planner_sync_enabled = fields.Boolean(string='Enable Planner Sync', default=True,
                                        help='Enable synchronization with Microsoft Planner')
    
    planner_sync_status = fields.Selection([
        ('synced', 'Synced'),
        ('pending', 'Pending'),
        ('error', 'Error'),
        ('not_synced', 'Not Synced')
    ], string='Planner Sync Status', default='not_synced', readonly=True)
    
    planner_last_sync = fields.Datetime(string='Last Planner Sync', readonly=True)
    planner_sync_error = fields.Text(string='Planner Sync Error', readonly=True)
    microsoft_wbs_no = fields.Char(string='Microsoft WBS')
    microsoft_project_task_id = fields.Char('Microsoft Project Task ID', readonly=True)
    # wbs_no = fields.Char(string='WBS', compute='_compute_wbs', store=True, readonly=True)

    @api.model
    def create(self, vals):
        """Override create to handle Microsoft Planner sync"""
        task = super(ProjectTask, self).create(vals)
        
        # Sync to Microsoft Planner if enabled
        # if task.planner_sync_enabled:
        #     task._sync_to_planner()
        
        return task

    def write(self, vals):
        """Override write to handle Microsoft Planner sync"""
        result = super(ProjectTask, self).write(vals)
        
        # Sync to Microsoft Planner if relevant fields changed
        # if self.planner_sync_enabled and self._should_sync_to_planner(vals):
        #     self._sync_to_planner()
        
        return result

    # @api.depends('parent_id.microsoft_wbs_no')
    # def _compute_wbs(self):
    #     no = -1
    #     for task in self:
    #         if task.parent_id and task.parent_id.microsoft_wbs_no:
    #             microsoft_wbs_no = task.parent_id.microsoft_wbs_no
    #             tmp = int(task.parent_id.microsoft_wbs_no) + no
    #             line_tmp = microsoft_wbs_no + '.' + str(tmp)
    #             task.write({'wbs_no': line_tmp})
    #             no = no + 1


    def _should_sync_to_planner(self, vals):
        """Check if task should be synced to Planner based on changed fields"""
        sync_fields = ['name', 'description', 'user_id', 'date_deadline', 'priority', 'stage_id']
        return any(field in vals for field in sync_fields)

    def _sync_to_planner(self):
        """Sync task to Microsoft Planner"""
        try:
            # Check if user has planner sync enabled
            user_config = self.env['microsoft.user.config'].search([
                ('user_id', '=', self.user_id.id),
                ('sync_planner', '=', True),
                ('is_connected', '=', True)
            ], limit=1)
            
            if not user_config or user_config.planner_sync_direction not in ['bidirectional', 'odoo_to_planner']:
                return
            
            # Sử dụng method từ base module để gọi API
            # Prepare task data for Microsoft Planner
            task_data = self._prepare_planner_task_data()
            
            if self.planner_task_id:
                # Update existing task
                response = self._update_planner_task(task_data, user_config)
            else:
                # Create new task
                response = self._create_planner_task(task_data, user_config)
            
            if response:
                self.write({
                    'planner_sync_status': 'synced',
                    'planner_last_sync': fields.Datetime.now(),
                    'planner_sync_error': False
                })
                
        except Exception as e:
            error_msg = f'Planner sync failed: {str(e)}'
            self.write({
                'planner_sync_status': 'error',
                'planner_sync_error': error_msg
            })
            _logger.error(error_msg)

    def _prepare_planner_task_data(self):
        """Prepare task data for Microsoft Planner API"""
        return {
            'title': self.name,
            'description': self.description or '',
            'dueDateTime': self.date_deadline.isoformat() if self.date_deadline else None,
            'priority': self._map_priority_to_planner(self.priority),
            'percentComplete': 100 if self.stage_id and self.stage_id.name.lower() in ['done', 'completed', 'finished'] else 0
        }

    def _map_priority_to_planner(self, odoo_priority):
        """Map Odoo priority to Microsoft Planner priority"""
        priority_mapping = {
            '0': 'urgent',    # Very High
            '1': 'important', # High
            '2': 'medium',    # Normal
            '3': 'low',       # Low
        }
        return priority_mapping.get(str(odoo_priority), 'medium')

    def _create_planner_task(self, task_data, user_config):
        """Create new task in Microsoft Planner"""
        try:
            # Get plan for this project
            plan = self._get_planner_plan()
            if not plan:
                raise UserError(_('No Microsoft Planner plan found for this project'))
            
            # Sử dụng method từ base module để tạo task
            # Create task in Microsoft Planner using base module
            planner_task_data = user_config.credential_id.call_graph_api(
                '/planner/tasks', 
                method='POST', 
                data=task_data
            )
            
            if planner_task_data:
                
                # Create planner task record
                planner_task = self.env['microsoft.planner.task'].create({
                    'planner_id': planner_task_data.get('id'),
                    'title': self.name,
                    'description': self.description or '',
                    'plan_id': plan.id,
                    'odoo_task_id': self.id,
                    'due_date': self.date_deadline,
                    'priority': self._map_priority_to_planner(self.priority),
                    'percent_complete': 100 if self.stage_id and self.stage_id.name.lower() in ['done', 'completed', 'finished'] else 0,
                    'sync_status': 'synced',
                    'last_sync': fields.Datetime.now()
                })
                
                self.write({'planner_task_id': planner_task.id})
                return True
            else:
                raise UserError('Failed to create Planner task: No task data returned')
                
        except Exception as e:
            _logger.error(f'Error creating Planner task: {str(e)}')
            raise

    def _update_planner_task(self, task_data, user_config):
        """Update existing task in Microsoft Planner"""
        try:
            # Sử dụng method từ base module để update task
            # Update task in Microsoft Planner using base module
            response = user_config.credential_id.call_graph_api(
                f'/planner/tasks/{self.planner_task_id.planner_id}',
                method='PATCH',
                data=task_data
            )
            
            if response:
                # Update local planner task record
                self.planner_task_id.write({
                    'title': self.name,
                    'description': self.description or '',
                    'due_date': self.date_deadline,
                    'priority': self._map_priority_to_planner(self.priority),
                    'percent_complete': 100 if self.stage_id and self.stage_id.name.lower() in ['done', 'completed', 'finished'] else 0,
                    'sync_status': 'synced',
                    'last_sync': fields.Datetime.now()
                })
                return True
            else:
                raise UserError('Failed to update Planner task: No response data returned')
                
        except Exception as e:
            _logger.error(f'Error updating Planner task: {str(e)}')
            raise

    def _get_planner_plan(self):
        """Get Microsoft Planner plan for this project"""
        return self.env['microsoft.planner.plan'].search([
            ('project_id', '=', self.project_id.id)
        ], limit=1)

    def action_sync_to_planner(self):
        """Manual sync to Microsoft Planner"""
        self.ensure_one()
        
        if not self.planner_sync_enabled:
            raise UserError(_('Planner sync is not enabled for this task'))
        
        try:
            self._sync_to_planner()
            
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Success'),
                    'message': _('Task synchronized to Microsoft Planner successfully!'),
                    'type': 'success',
                }
            }
            
        except Exception as e:
            raise UserError(_(f'Sync failed: {str(e)}'))

    def action_view_planner_task(self):
        """View linked Microsoft Planner task"""
        self.ensure_one()
        
        if not self.planner_task_id:
            raise UserError(_('No Microsoft Planner task linked to this task'))
        
        return {
            'type': 'ir.actions.act_window',
            'name': f'Planner Task: {self.planner_task_id.title}',
            'res_model': 'microsoft.planner.task',
            'res_id': self.planner_task_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_link_planner_task(self):
        """Link to existing Microsoft Planner task"""
        self.ensure_one()
        
        if self.planner_task_id:
            raise UserError(_('This task is already linked to a Microsoft Planner task'))
        
        return {
            'type': 'ir.actions.act_window',
            'name': _('Link to Microsoft Planner Task'),
            'res_model': 'microsoft.planner.task',
            'view_mode': 'tree,form',
            'domain': [('odoo_task_id', '=', False)],
            'context': {
                'default_odoo_task_id': self.id,
                'default_title': self.name,
                'default_description': self.description,
            },
            'target': 'new',
        }
