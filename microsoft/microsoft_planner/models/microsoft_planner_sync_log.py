# -*- coding: utf-8 -*-
import logging
import base64
from datetime import datetime, timedelta
from odoo import api, fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

class MicrosoftPlannerSyncLog(models.Model):
    _name = 'microsoft.planner.sync.log'
    _description = 'Microsoft Planner Sync Log'
    _order = 'create_date desc'

    name = fields.Char(string='Log Entry', compute='_compute_name', store=True)
    
    # Sync information
    sync_type = fields.Selection([
        ('plan', 'Plan Sync'),
        ('task', 'Task Sync'),
        ('full', 'Full Sync'),
        ('manual', 'Manual Sync'),
        ('automatic', 'Automatic Sync')
    ], string='Sync Type', required=True)
    
    sync_direction = fields.Selection([
        ('planner_to_odoo', 'Planner to Odoo'),
        ('odoo_to_planner', 'Odoo to Planner'),
        ('bidirectional', 'Bidirectional')
    ], string='Sync Direction', required=True)
    
    # Status
    status = fields.Selection([
        ('success', 'Success'),
        ('error', 'Error'),
        ('partial', 'Partial Success')
    ], string='Status', required=True)
    
    # Statistics
    items_processed = fields.Integer(string='Items Processed', default=0)
    items_synced = fields.Integer(string='Items Synced', default=0)
    items_failed = fields.Integer(string='Items Failed', default=0)
    
    # Error details
    error_message = fields.Text(string='Error Message')
    error_details = fields.Text(string='Error Details')
    
    # Related records
    plan_id = fields.Many2one('microsoft.planner.plan', string='Plan')
    task_id = fields.Many2one('microsoft.planner.task', string='Task')
    user_config_id = fields.Many2one('microsoft.user.config', string='User Configuration')
    
    # User and timing
    user_id = fields.Many2one('res.users', string='User', default=lambda self: self.env.user)
    start_time = fields.Datetime(string='Start Time', default=fields.Datetime.now)
    end_time = fields.Datetime(string='End Time')
    duration = fields.Float(string='Duration (seconds)', compute='_compute_duration', store=True)

    @api.depends('sync_type', 'plan_id', 'task_id', 'create_date')
    def _compute_name(self):
        """Compute log entry name"""
        for record in self:
            if record.sync_type == 'plan' and record.plan_id:
                record.name = f"Plan Sync: {record.plan_id.title}"
            elif record.sync_type == 'task' and record.task_id:
                record.name = f"Task Sync: {record.task_id.title}"
            elif record.sync_type == 'full':
                record.name = f"Full Sync: {record.create_date.strftime('%Y-%m-%d %H:%M')}"
            else:
                record.name = f"{record.sync_type.title()} Sync: {record.create_date.strftime('%Y-%m-%d %H:%M')}"

    @api.depends('start_time', 'end_time')
    def _compute_duration(self):
        """Compute sync duration"""
        for record in self:
            if record.start_time and record.end_time:
                duration = (record.end_time - record.start_time).total_seconds()
                record.duration = duration
            else:
                record.duration = 0.0

    @api.model
    def create_sync_log(self, sync_type, sync_direction, status, items_processed=0, 
                       items_synced=0, items_failed=0, error_message=None, 
                       plan_id=None, task_id=None, user_config_id=None):
        """Create a sync log entry"""
        vals = {
            'sync_type': sync_type,
            'sync_direction': sync_direction,
            'status': status,
            'items_processed': items_processed,
            'items_synced': items_synced,
            'items_failed': items_failed,
            'error_message': error_message,
            'plan_id': plan_id,
            'task_id': task_id,
            'user_config_id': user_config_id,
            'end_time': fields.Datetime.now(),
        }
        
        return self.create(vals)

    def action_view_details(self):
        """View sync log details"""
        self.ensure_one()
        
        return {
            'type': 'ir.actions.act_window',
            'name': f'Sync Log: {self.name}',
            'res_model': 'microsoft.planner.sync.log',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_retry_sync(self):
        """Retry failed sync"""
        self.ensure_one()
        
        if self.status != 'error':
            raise UserError(_('Only failed syncs can be retried'))
        
        try:
            if self.sync_type == 'plan' and self.plan_id:
                self.plan_id.action_sync_plan()
            elif self.sync_type == 'task' and self.task_id:
                self.task_id.action_sync_task()
            elif self.sync_type == 'full' and self.user_config_id:
                self.user_config_id.action_sync_planner()
            else:
                raise UserError(_('Cannot retry this sync type'))
                
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Success'),
                    'message': _('Sync retry initiated successfully!'),
                    'type': 'success',
                }
            }
            
        except Exception as e:
            raise UserError(_(f'Retry failed: {str(e)}'))

    @api.model
    def cleanup_old_logs(self, days=30):
        """Clean up old sync logs"""
        cutoff_date = fields.Datetime.now() - timedelta(days=days)
        old_logs = self.search([
            ('create_date', '<', cutoff_date),
            ('status', '=', 'success')  # Only delete successful logs
        ])
        
        deleted_count = len(old_logs)
        old_logs.unlink()
        
        _logger.info(f'Cleaned up {deleted_count} old sync logs')
        return deleted_count

    def action_export_logs(self):
        """Export sync logs to CSV"""
        try:
            # Generate CSV content
            csv_content = self._generate_logs_csv()
            
            # Create attachment
            attachment = self.env['ir.attachment'].create({
                'name': f'microsoft_planner_logs_{fields.Datetime.now().strftime("%Y%m%d_%H%M%S")}.csv',
                'type': 'binary',
                'datas': base64.b64encode(csv_content.encode('utf-8')),
                'mimetype': 'text/csv',
                'res_model': 'microsoft.planner.sync.log',
                'res_id': self.id if len(self) == 1 else False,
            })
            
            # Return download action
            return {
                'type': 'ir.actions.act_url',
                'url': f'/web/content/{attachment.id}?download=true',
                'target': 'self',
            }
            
        except Exception as e:
            _logger.error(f'Error exporting logs: {str(e)}')
            raise UserError(_(f'Error exporting logs: {str(e)}'))

    def _generate_logs_csv(self):
        """Generate CSV content for sync logs"""
        import csv
        import io
        import base64
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow([
            'Date', 'Sync Type', 'Direction', 'Status', 'Items Processed',
            'Items Synced', 'Items Failed', 'Duration', 'User', 'Error Message'
        ])
        
        # Get logs to export
        logs = self if self else self.search([])
        
        # Write data
        for log in logs:
            writer.writerow([
                log.create_date.strftime('%Y-%m-%d %H:%M:%S'),
                log.sync_type,
                log.sync_direction,
                log.status,
                log.items_processed,
                log.items_synced,
                log.items_failed,
                f'{log.duration:.2f}s',
                log.user_id.name,
                log.error_message or ''
            ])
        
        return output.getvalue()
