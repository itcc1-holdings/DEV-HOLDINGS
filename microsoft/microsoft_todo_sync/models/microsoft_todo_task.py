# -*- coding: utf-8 -*-
import logging

from enum import Enum
from odoo import api, fields, models


_logger = logging.getLogger(__name__)


class MicrosoftTaskStatus(Enum):
    not_started = "Not Started"
    in_progress = "In Progress"
    completed = "Completed"


class MicrosoftTaskImportance(Enum):
    low = "Low"
    normal = "Normal"
    high = "High"


class MicrosoftTaskSensitivity(Enum):
    normal = "Normal"
    personal = "Personal"
    private = "Private"
    confidential = "Confidential"


class MicrosoftTodoSyncStatus(Enum):
    never = "Never Synced"
    success = "Success"
    failed = "Failed"


class MicrosoftTodoTask(models.Model):
    _name = "microsoft.todo.task"

    name = fields.Char(string="Task Name", required=True)
    note = fields.Text(string="Note")
    due_date = fields.Datetime(string="Due Date")
    reminder_date = fields.Datetime(string="Reminder Date")
    is_completed = fields.Boolean(string="Completed", compute="_compute_completed")
    completed_date = fields.Datetime(string="Completed Date")
    microsoft_task_id = fields.Char(string="Microsoft Task ID", index=True)
    status = fields.Selection(
        [(status.name, status.value) for status in MicrosoftTaskStatus],
        string="Status",
        default=MicrosoftTaskStatus.not_started.name,
    )
    importance = fields.Selection(
        [(imp.name, imp.value) for imp in MicrosoftTaskImportance],
        string="Importance",
        default=MicrosoftTaskImportance.normal.name,
    )
    sensitivity = fields.Selection(
        [(sens.name, sens.value) for sens in MicrosoftTaskSensitivity],
        string="Sensitivity",
        default=MicrosoftTaskSensitivity.normal.name,
    )
    microsoft_sync_date = fields.Datetime(string="Last Sync Date", readonly=True)
    microsoft_sync_status = fields.Selection(
        [(status.name, status.value) for status in MicrosoftTodoSyncStatus],
        string="Last Sync Status",
        default=MicrosoftTodoSyncStatus.never.name,
        readonly=True,
    )
    microsoft_creaeted_date = fields.Datetime(string="Created Date", readonly=True)
    microsoft_last_modified_date = fields.Datetime(
        string="Last Modified Date", readonly=True
    )
    microsoft_sync_error = fields.Text(string="Last Sync Error", readonly=True)
    todo_id = fields.Many2one(
        "microsoft.todo", string="Todo", ondelete="cascade", required=True
    )
    is_deleted = fields.Boolean(string="Is Deleted", default=False, readonly=True)

    @api.depends("completed_date", "status")
    def _compute_completed(self):
        for task in self:
            task.is_completed = task.status == MicrosoftTaskStatus.completed.name
            if task.is_completed and not task.completed_date:
                task.completed_date = fields.Datetime.now()
            elif not task.is_completed:
                task.completed_date = False

    def create(self, vals_list):
        if isinstance(vals_list, dict):
            vals_list = [vals_list]

        records = super().create(vals_list)
        for task in records:
            config = task._get_user_config()
            if config and config.sync_todo:
                _logger.debug(
                    "Syncing newly created Task %s to Microsoft To Do", task.name
                )
                try:
                    self.env["microsoft.todo.task.service"].sync_task_to_ms(
                        config, task
                    )
                except Exception as e:
                    _logger.error(
                        "Failed to sync new Task %s to Microsoft To Do: %s",
                        task.name,
                        e,
                    )
                    task._mark_sync_failed(str(e))
        return records

    def write(self, vals):
        self.ensure_one()
        _logger.debug("Write called on Task %s with vals: %s", self.name, vals)

        res = super().write(vals)
        for task in self:
            try:
                config = self._get_user_config()
                if config and config.sync_todo:
                    _logger.debug("Syncing Task %s to Microsoft To Do", self.name)
                    self.env["microsoft.todo.task.service"].sync_task_to_ms(
                        config, self
                    )
            except Exception as e:
                _logger.error(
                    "Failed to sync Task %s (MS ID %s) to Microsoft To Do: %s",
                    task.name,
                    task.microsoft_task_id,
                    e,
                )
                task._mark_sync_failed(str(e))
        return res

    def unlink(self):
        for task in self:
            try:
                config = task._get_user_config()
                if task.microsoft_task_id and config and config.sync_todo:
                    _logger.debug(
                        "Deleting Task %s (MS ID %s) from Microsoft To Do",
                        task.name,
                        task.microsoft_task_id,
                    )
                    self.env["microsoft.todo.task.service"].delete_task_in_ms(
                        config, task
                    )
            except Exception as e:
                _logger.error(
                    "Failed to delete Task %s (MS ID %s) from Microsoft To Do: %s",
                    task.name,
                    task.microsoft_task_id,
                    e,
                )
                task._mark_sync_failed(str(e))
        return super().unlink()

    def _get_user_config(self):
        self.ensure_one()
        if not self.todo_id.user_id:
            _logger.debug("Task %s has no associated user.", self.name)
            return False

        return self.env["microsoft.user.config"].search(
            [("user_id", "=", self.todo_id.user_id.id), ("sync_todo", "=", True)],
            limit=1,
        )

    def _mark_sync_success(self):
        super().write(
            {
                "microsoft_sync_date": fields.Datetime.now(),
                "microsoft_sync_status": MicrosoftTodoSyncStatus.success.name,
                "microsoft_sync_error": False,
            }
        )

    def _mark_sync_failed(self, error_message):
        super().write(
            {
                "microsoft_sync_date": fields.Datetime.now(),
                "microsoft_sync_status": MicrosoftTodoSyncStatus.failed.name,
                "microsoft_sync_error": error_message,
            }
        )
