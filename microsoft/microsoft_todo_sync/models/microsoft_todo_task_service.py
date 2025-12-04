# -*- coding: utf-8 -*-
import logging
from .microsoft_todo_task import (
    MicrosoftTaskStatus,
    MicrosoftTaskImportance,
    MicrosoftTodoSyncStatus,
    MicrosoftTaskSensitivity,
)
from odoo import fields, models
from odoo.exceptions import UserError


_logger = logging.getLogger(__name__)


MS_STATUS_MAP = {
    "notStarted": MicrosoftTaskStatus.not_started.name,
    "inProgress": MicrosoftTaskStatus.in_progress.name,
    "completed": MicrosoftTaskStatus.completed.name,
}

MS_IMPORTANCE_MAP = {
    "low": MicrosoftTaskImportance.low.name,
    "normal": MicrosoftTaskImportance.normal.name,
    "high": MicrosoftTaskImportance.high.name,
}


class MicrosoftTodoTaskService(models.AbstractModel):
    _name = "microsoft.todo.task.service"
    _description = "Microsoft To Do Tasks Service"
    _inherit = "microsoft.graph.service"

    def _get_todo_list(self, user_config):
        return self.env["microsoft.todo"].search(
            [("user_id", "=", user_config.user_id.id)]
        )

    def sync_user_tasks(self, user_config):
        user_config.ensure_one()
        self.env["microsoft.todo.service"].sync_user_todo_list(user_config)
        todos = self._get_todo_list(user_config)
        for todo in todos:
            self._sync_tasks_in_todo_list(user_config, todo)

    def _sync_tasks_in_todo_list(self, user_config, todo):
        params = {}
        todo.ensure_one()
        delta_endpoint = f"todo/lists/{todo.microsoft_todo_id}/tasks/delta"
        _, user_identifier = user_config.get_user_configuration()
        delta_link = todo.microsoft_task_delta_link or ""

        response = (
            self._graph(delta_link, params=params, prebuilt_url=True)
            if delta_link and delta_link.startswith("http")
            else self._user_graph(user_identifier, delta_endpoint, params=params)
        )

        if not response:
            _logger.error("No response received for tasks sync.")
            return

        for task_value in response.get("value", []):
            if not task_value.get("id"):
                _logger.warning("Skipping task with no ID: %s", task_value)
                continue
            self._apply_task(user_config, todo, task_value)
        todo.microsoft_task_delta_link = response.get("@odata.deltaLink", False)
        todo._mark_sync_tasks_success()

    def _apply_task(self, user_config, todo, task_data):
        TASK_ENV = self.env["microsoft.todo.task"]
        vals = self._map_task_from_ms(todo, task_data)
        existing = TASK_ENV.search(
            [("microsoft_task_id", "=", task_data["id"]), ("todo_id", "=", todo.id)],
            limit=1,
        )
        if existing:
            _logger.debug(
                "Updating existing Task %s for user %s",
                existing.name,
                user_config.user_id.name,
            )
            existing.write(vals)
        else:
            _logger.debug(
                "Creating new Task %s for user %s",
                vals["name"],
                user_config.user_id.name,
            )
            TASK_ENV.create(vals)

    def _map_task_from_ms(self, todo, task_data):
        _logger.debug("Mapping Task data from MS: %s", task_data)
        return {
            "name": task_data.get("title", "Untitled"),
            "todo_id": todo.id,
            "microsoft_task_id": task_data.get("id"),
            "sensitivity": MicrosoftTaskSensitivity.normal.name,
            "status": MS_STATUS_MAP.get(
                task_data.get("status"), MicrosoftTaskStatus.not_started.name
            ),
            "importance": MS_IMPORTANCE_MAP.get(
                task_data.get("status"), MicrosoftTaskImportance.normal.name
            ),
            "due_date": super()._parse_ms_datetime(
                task_data.get("dueDateTime", {}).get("dateTime")
            ),
            "microsoft_creaeted_date": super()._parse_ms_datetime(
                task_data.get("createdDateTime")
            ),
            "microsoft_last_modified_date": super()._parse_ms_datetime(
                task_data.get("lastModifiedDateTime")
            ),
            "completed_date": super()._parse_ms_datetime(
                task_data.get("completedDateTime", {}).get("dateTime")
            ),
            "reminder_date": super()._parse_ms_datetime(
                task_data.get("reminderDateTime", {}).get("dateTime")
            ),
            "microsoft_sync_date": fields.Datetime.now(),
            "microsoft_sync_status": MicrosoftTodoSyncStatus.success.name,
            "microsoft_sync_error": False,
            "is_deleted": False,
        }

    def sync_task_to_ms(self, user_config, task_data):
        user_config.ensure_one()
        if not task_data.todo_id or not task_data.todo_id.microsoft_todo_id:
            _logger.error(
                "Task %s is not associated with a synced Todo list.", task_data.name
            )
            raise UserError(
                "The task must be associated with a Todo that is synced to Microsoft To Do."
            )

        _, user_identifier = user_config.get_user_configuration()
        endpoint = f"todo/lists/{task_data.todo_id.microsoft_todo_id}/tasks"

        data = {
            "title": task_data.name,
            "body": {"content": task_data.note or "", "contentType": "text"},
            "importance": (task_data.importance or MS_IMPORTANCE_MAP["normal"]).lower(),
        }
        if task_data.due_date:
            data["dueDateTime"] = super()._parse_ms_datetime(task_data.due_date)

        if task_data.microsoft_task_id:
            # Update existing task
            _logger.debug(
                "Updating Task in Microsoft To Do with ID: %s",
                data,
            )
            _logger.debug("Updating Task in Microsoft To Do: %s", data)
            self._user_graph(
                user_identifier,
                f"{endpoint}/{task_data.microsoft_task_id}",
                method="PATCH",
                data=data,
            )
        else:
            # Create new task
            _logger.debug("Creating new Task in Microsoft To Do: %s", data)
            _logger.debug(
                "Creating Task in Microsoft To Do with data: %s",
                data,
            )
            response = self._user_graph(
                user_identifier, endpoint, method="POST", data=data
            )
            if response and response.get("id"):
                task_data.microsoft_task_id = response["id"]

        task_data._mark_sync_success()

    def delete_task_in_ms(self, user_config, task_data):
        user_config.ensure_one()
        if not task_data.microsoft_task_id:
            _logger.warning(
                "Task %s has no Microsoft Task ID, skipping deletion in MS To Do.",
                task_data.name,
            )
            return

        if not task_data.todo_id or not task_data.todo_id.microsoft_todo_id:
            _logger.error(
                "Task %s is not associated with a synced Todo list.", task_data.name
            )

        _, user_identifier = user_config.get_user_configuration()
        endpoint = f"todo/lists/{task_data.todo_id.microsoft_todo_id}/tasks/{task_data.microsoft_task_id}"

        _logger.debug(
            "Deleting Task in Microsoft To Do with ID: %s",
            task_data.microsoft_task_id,
        )
        self._user_graph(user_identifier, endpoint, method="DELETE")
