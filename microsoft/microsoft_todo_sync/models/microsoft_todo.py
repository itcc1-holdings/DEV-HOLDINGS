# -*- coding: utf-8 -*-
import logging
from enum import Enum
from datetime import datetime
from odoo import api, fields, models, _
from odoo.exceptions import UserError


_logger = logging.getLogger(__name__)


class MicrosoftTodoSyncStatus(Enum):
    never = "Never Synced"
    success = "Success"
    failed = "Failed"


class MicrosoftTodo(models.Model):
    _name = "microsoft.todo"
    _description = "Microsoft Todo"
    _order = "name, microsoft_todo_id"

    _sql_constraints = [
        (
            "unique_microsoft_todo_id",
            "UNIQUE(microsoft_todo_id)",
            "Microsoft Todo ID must be unique!",
        )
    ]

    name = fields.Char(string="Todo Title", required=True)
    user_id = fields.Many2one(
        "res.users",
        string="User",
        required=True,
        ondelete="cascade",
        default=lambda self: self.env.user,
    )

    task_ids = fields.One2many(
        "microsoft.todo.task", "todo_id", string="Tasks", readonly=True
    )
    task_count = fields.Integer(
        string="Task Count", compute="_compute_task_count", store=True
    )

    # Microsoft fields
    microsoft_todo_id = fields.Char(string="Microsoft Todo ID", index=True)
    microsoft_sync_date = fields.Datetime(string="Last Sync Date", readonly=True)
    microsoft_sync_status = fields.Selection(
        [(status.name, status.value) for status in MicrosoftTodoSyncStatus],
        string="Last Sync Status",
        default=MicrosoftTodoSyncStatus.never.name,
        readonly=True,
    )
    microsoft_sync_error = fields.Text(string="Last Sync Error", readonly=True)
    is_deleted = fields.Boolean(string="Is Deleted", default=False, readonly=True)

    microsoft_task_delta_link = fields.Char(
        string="Microsoft Task Delta Link", readonly=True
    )

    @api.depends("task_ids")
    def _compute_task_count(self):
        for todo in self:
            todo.task_count = len(todo.task_ids)

    def _mark_sync_tasks_success(self):
        self.write(
            {
                "microsoft_sync_date": fields.Datetime.now(),
                "microsoft_sync_status": MicrosoftTodoSyncStatus.success.name,
                "microsoft_sync_error": False,
            }
        )
