# -*- coding: utf-8 -*-
import logging
from datetime import datetime
from .microsoft_todo import MicrosoftTodoSyncStatus
from odoo import fields, models
from odoo.exceptions import UserError


_logger = logging.getLogger(__name__)


class MicrosoftTodoService(models.AbstractModel):
    _name = "microsoft.todo.service"
    _description = "Microsoft To Do Service"
    _inherit = "microsoft.graph.service"

    def sync_user_todo_list(self, user_config):
        user_config.ensure_one()
        params = {}
        delta_endpoint = f"todo/lists/delta"
        _, user_identifier = user_config.get_user_configuration()

        delta_link = user_config.todo_delta_link or ""
        response = (
            self._graph(delta_link, params=params, prebuilt_url=True)
            if delta_link and delta_link.startswith("http")
            else self._user_graph(user_identifier, delta_endpoint, params=params)
        )
        if not response:
            _logger.error("No response received for todo list sync.")
            return

        for todo_value in response.get("value", []):
            if not todo_value.get("id"):
                _logger.warning("Skipping todo with no ID: %s", todo_value)
                continue
            self._apply_todo(user_config, todo_value)
        user_config.todo_delta_link = response.get("@odata.deltaLink", False)
        user_config._mark_sync_todo_success()

    def _apply_todo(self, user_config, todo_data):
        MS_TODO_ENV = self.env["microsoft.todo"]
        vals = self._map_todo_from_ms(user_config, todo_data)
        existing = MS_TODO_ENV.search(
            [("microsoft_todo_id", "=", todo_data["id"])], limit=1
        )
        if existing:
            _logger.debug(
                "Updating existing Todo %s for user %s",
                existing.name,
                user_config.user_id.name,
            )
            existing.write(vals)
        else:
            _logger.debug(
                "Creating new Todo %s for user %s",
                vals["name"],
                user_config.user_id.name,
            )
            MS_TODO_ENV.create(vals)

    def _map_todo_from_ms(self, user_config, todo_data):
        _logger.debug("Mapping Todo data from MS: %s", todo_data)
        return {
            "name": todo_data.get("displayName", "Untitled"),
            "user_id": user_config.user_id.id,
            "microsoft_todo_id": todo_data.get("id"),
            "microsoft_sync_date": fields.Datetime.now(),
            "microsoft_sync_status": MicrosoftTodoSyncStatus.success.name,
            "microsoft_sync_error": False,
            "microsoft_task_delta_link": False,
        }
