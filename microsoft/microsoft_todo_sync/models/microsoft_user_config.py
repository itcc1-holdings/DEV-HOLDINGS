# -*- coding: utf-8 -*-
import logging
import requests
import json
from time import sleep
from datetime import datetime, timedelta
from odoo import api, fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class MicrosoftUserConfig(models.Model):
    _inherit = "microsoft.user.config"

    # Todo sync fields
    sync_todo = fields.Boolean(
        string="Sync Todo", default=False, help="Enable todo synchronization"
    )
    sync_frequency_todo = fields.Selection(
        [
            ("15", "Every 15 minutes"),
            ("30", "Every 30 minutes"),
            ("60", "Every hour"),
            ("120", "Every 2 hours"),
            ("240", "Every 4 hours"),
            ("480", "Every 8 hours"),
            ("1440", "Daily"),
        ],
        string="Todo Sync Frequency",
        default="30",
        help="How often to sync todos",
    )

    # Todo sync status
    todo_last_sync = fields.Datetime(string="Last Todo Sync")
    todo_sync_status = fields.Selection(
        [
            ("not_synced", "Not Synced"),
            ("syncing", "Syncing"),
            ("success", "Success"),
            ("error", "Error"),
        ],
        string="Todo Sync Status",
        default="not_synced",
    )
    todo_sync_error = fields.Text(string="Todo Sync Error")

    # Todo statistics
    total_todos = fields.Integer(
        string="Total Todos",
        readonly=True,
        help="Total number of todos synced",
    )
    synced_todos = fields.Integer(string="Synced Todos", default=0)
    failed_todos = fields.Integer(string="Failed Todos", default=0)

    # Delta sync fields
    todo_delta_link = fields.Text(
        string="Todo Delta Link", help="Microsoft Graph delta link for incremental sync"
    )
    todo_skip_token = fields.Text(
        string="Todo Skip Token", help="Microsoft Graph skip token for pagination"
    )
    todo_last_delta_sync = fields.Datetime(string="Last Delta Sync")

    def action_pull_todo(self):
        """Pull todos for this user"""
        self.ensure_one()

        if not self.sync_todo:
            raise UserError("Todo pull is not enabled for this user")

        self.todo_sync_status = "syncing"
        try:
            self.env["microsoft.todo.task.service"].sync_user_tasks(self)
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": "Success",
                    "message": "Todo pull completed successfully!",
                    "type": "success",
                },
            }

        except Exception as e:
            self.todo_sync_status = "error"
            self.todo_sync_error = str(e)
            _logger.error(f"Todo sync failed for user {self.user_id.name}: {str(e)}")
            raise

    def action_push_todo(self):
        """Push todos for this user"""
        self.ensure_one()

        if not self.sync_todo:
            raise UserError(_("Todo push is not enabled for this user"))

        return {
            "name": _("Push Task to Microsoft"),
            "type": "ir.actions.act_window",
            "res_model": "microsoft.todo.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"active_id": self.id},
        }

    def action_view_todos(self):
        """View synced todos for this user"""
        self.ensure_one()

        return {
            "name": _("Microsoft Todos - %s") % self.user_id.name,
            "type": "ir.actions.act_window",
            "res_model": "microsoft.todo",
            "view_mode": "tree,form",
            "domain": [("user_id", "=", self.user_id.id)],
            "context": {
                "default_user_id": self.user_id.id,
                "search_default_user_id": self.user_id.id,
            },
        }

    def action_sync_all(self):
        """Override to include todo sync"""
        self.ensure_one()

        if self.sync_todo:
            return self.action_pull_todo()
        else:
            return super(MicrosoftUserConfig, self).action_sync_all()

    @api.model
    def sync_all_todo_configurations(self):
        """Sync all active todo configurations"""
        configs = self.search(
            [
                ("is_active", "=", True),
                ("sync_todo", "=", True),
                "|",
                (
                    "todo_last_sync",
                    "<=",
                    fields.Datetime.now()
                    - timedelta(minutes=int(self.sync_frequency_todo)),
                ),
                ("todo_last_sync", "=", False),
            ]
        )

        for config in configs:
            try:
                config.action_pull_todo()
            except Exception as e:
                _logger.error(
                    "Failed to sync todos for configuration %s: %s", config.name, str(e)
                )

    def _compute_total_todos(self):
        """Compute total todos for the user"""
        for record in self:
            if record.user_id and record.sync_todo:
                record.total_todos = self.env["microsoft.todo"].search_count(
                    [("user_id", "=", record.user_id.id)]
                )
            else:
                record.total_todos = 0

    def _call_todo_api(self, endpoint, method="GET", data=None, params=None):
        """Call Microsoft Graph API for todo operations"""
        try:
            credentials, user_identifier = self._get_graph_info()
            url = f"/users/{user_identifier}/todo/{endpoint}"

            return credentials.call_graph_api(
                url, method=method, data=data, params=params
            )

        except Exception as e:
            error_msg = str(e)
            if "401" in error_msg:
                _logger.warning(
                    f"Token expired for user {self.user_id.name}, refreshing..."
                )
                # Token might be expired, try to refresh
                credentials._get_valid_access_token(force_refresh=True)
                # Retry once
                return credentials.call_graph_api(
                    url, method=method, data=data, params=params
                )
            elif "410" in error_msg:
                _logger.warning(
                    f"Delta token expired for user {self.user_id.name}, resetting delta sync..."
                )
                # Delta token expired, reset delta sync state
                self._reset_delta_sync_state()
                raise UserError(
                    _(
                        "Delta sync token expired. Please try again to perform a full sync."
                    )
                )
            elif "404" in error_msg:
                _logger.error(
                    f"Todo list not found for user {self.user_id.name}: {error_msg}"
                )
                raise UserError(
                    _(
                        "Todo list not found. Please check your Microsoft To Do configuration."
                    )
                )
            elif "429" in error_msg:
                _logger.warning(
                    f"Rate limited for user {self.user_id.name}, waiting..."
                )

                sleep(2)
                return credentials.call_graph_api(
                    url, method=method, data=data, params=params
                )
            else:
                raise

    def _reset_delta_sync_state(self):
        """Reset delta sync state when tokens expire"""
        self.ensure_one()
        self.write(
            {
                "todo_delta_link": False,
                "todo_skip_token": False,
                "todo_last_delta_sync": False,
            }
        )
        _logger.info(f"Reset delta sync state for user {self.user_id.name}")

    def _list_ms_todos(self):
        """List all Microsoft To Do tasks"""
        self.ensure_one()
        response = self._call_todo_api("lists")
        if not response or "value" not in response:
            return []

        return response["value"]

    def _list_ms_tasks(self, todo_list):
        self.ensure_one()
        tasks_response = self._call_todo_api(f"lists/{todo_list['id']}/tasks")
        if not tasks_response or "value" not in tasks_response:
            return []

        return tasks_response["value"]

    def _fetch_ms(self):
        """Fetch todos from Microsoft To Do"""
        self.ensure_one()
        todo_list = self._list_ms_todos()
        all_remote_ids = []
        for todo in todo_list:
            tasks = self._list_ms_tasks(todo)
            for task in tasks:
                self._process_todo(task, todo["displayName"], todo["id"])
            all_remote_ids.extend([task["id"] for task in tasks])

            # remove only tasks that are not present in ANY remote list
            if all_remote_ids:
                self.env["microsoft.todo"].search(
                    [
                        ("microsoft_todo_id", "!=", False),
                        ("microsoft_todo_id", "not in", all_remote_ids),
                    ]
                ).unlink()
                self._compute_total_todos()

    def _get_local_tasks(self):
        """Get all local tasks for the user"""
        self.ensure_one()
        return self.env["microsoft.todo"].search([("user_id", "=", self.user_id.id)])

    def _push_ms(self):
        """Push local tasks to Microsoft To Do"""
        self.ensure_one()
        tasks = self._get_local_tasks()
        microsoft_list_id = (
            self._list_ms_todos()[0]["id"] if self._list_ms_todos() else None
        )
        for task in tasks:
            self._process_push_ms(task, microsoft_list_id)

    def _process_push_ms(self, task, microsoft_list_id):
        """Process pushing a local task to Microsoft To Do"""
        self.ensure_one()
        task.write(
            {
                "sync_status": "pending",
                "last_sync_date": fields.Datetime.now(),
                "sync_error": False,
            }
        )
        try:
            todo_data = {
                "title": task.name,
                "body": {"content": task.description or "", "contentType": "text"},
                "importance": task.importance,
                "status": task.status,
            }
            if task.due_date:
                todo_data["dueDateTime"] = {
                    "dateTime": task.due_date.isoformat(),
                    "timeZone": "UTC",
                }

            if task.microsoft_todo_id:
                self._call_todo_api(
                    f"lists/{microsoft_list_id}/tasks/{task.microsoft_todo_id}",
                    method="PATCH",
                    data=todo_data,
                )
                task.write(
                    {
                        "sync_status": "success",
                        "last_sync_date": fields.Datetime.now(),
                        "sync_error": False,
                    }
                )
                self._compute_total_todos()
                return

            response = self._call_todo_api(
                f"lists/{microsoft_list_id}/tasks",
                method="POST",
                data=todo_data,
            )
            if response and "id" in response:
                task.write(
                    {
                        "microsoft_todo_id": response["id"],
                        "sync_status": "success",
                        "last_sync_date": fields.Datetime.now(),
                        "sync_error": False,
                    }
                )
            self._compute_total_todos()
        except Exception as e:
            _logger.error("Failed to sync todo %s: %s", task.name, str(e))
            task.write(
                {
                    "sync_status": "error",
                    "last_sync_date": fields.Datetime.now(),
                    "sync_error": str(e),
                }
            )

    def _sync_microsoft_todo_with_delta_test(self):
        """Sync Microsoft To Do with delta"""
        self.ensure_one()
        todo_lists_response = self._call_todo_api("lists")
        if not todo_lists_response or "value" not in todo_lists_response:
            _logger.warning(f"No todo lists found for user {self.user_id.name}")
            return

        for todo_list in todo_lists_response["value"]:
            list_id = todo_list["id"]
            list_name = todo_list.get("displayName", "Unknown List")

            try:
                self._sync_tasks_with_delta({"id": list_id, "name": list_name})
            except UserError as e:
                if "Delta sync token expired" in str(e):
                    _logger.info(f"Falling back to full sync for list {list_name}")
                    # self._sync_list_full(list_id, list_name, all_remote_task_ids)
                else:
                    raise

    def _sync_tasks_with_delta(self, list_data):
        """Sync a specific todo list using delta query"""
        self.ensure_one()

        list_id = list_data["id"]
        list_name = list_data["name"]
        # Build delta query URL
        delta_url = f"lists/{list_id}/tasks/delta"
        params = {}

        # Use stored delta link if available
        if self.todo_delta_link and list_id in self.todo_delta_link:
            # Extract delta link for this specific list from stored delta link
            # This is a simplified approach - in practice, you might want to store per-list delta links
            delta_url = self.todo_delta_link
        elif self.todo_skip_token:
            params["$skiptoken"] = self.todo_skip_token
        delta_url = f"lists/{list_id}/tasks/delta"

        try:
            response = self._call_todo_api(delta_url, params=params)
            if not response:
                return

            # Process tasks from delta response
            tasks = response.get("value", [])
            for task_data in tasks:
                self._handle_sync_tasks(list_data, task_data)

            # Store delta link for next sync
            delta_link = response.get("@odata.deltaLink", "")
            if delta_link:
                self.todo_delta_link = delta_link
                self.todo_last_delta_sync = fields.Datetime.now()

            # Handle pagination with skip token
            skip_token = response.get("@odata.nextLink")
            if skip_token and "$skiptoken=" in skip_token:
                # Extract skip token from nextLink
                import urllib.parse

                parsed_url = urllib.parse.urlparse(skip_token)
                query_params = urllib.parse.parse_qs(parsed_url.query)
                if "$skiptoken" in query_params:
                    self.todo_skip_token = query_params["$skiptoken"][0]
                    # Continue with next page
                    self._sync_tasks_with_delta(list_data)

        except Exception as e:
            _logger.error(
                f"Failed to sync list {list_name} for user {self.user_id.name}: {e}"
            )
            raise

    """
    Handle
    """

    def _handle_sync_tasks(self, list_data, task_data):
        """Process a single todo from Microsoft Graph API"""
        self.ensure_one()
        existing_todo = self.env["microsoft.todo"].search(
            [("microsoft_todo_id", "=", task_data["id"])], limit=1
        )
        if existing_todo:
            existing_todo._mark_waiting_sync()

        try:
            task_id = task_data["id"]
            if not task_id:
                _logger.warning("Skip MS Todo without ID: %s", task_data)
                return

            todo_vals = self._map_from_microsoft_task(list_data, task_data)

            if existing_todo:
                existing_todo.write(todo_vals)
            else:
                self.env["microsoft.todo"].create(todo_vals)

        except Exception as e:
            _logger.error("Failed to process todo %s: %s", task_id, str(e))
            if existing_todo:
                existing_todo._mark_error(str(e))

    def _create_microsoft_todo(self, todo):
        """Create a new todo in Microsoft To Do"""
        self.ensure_one()

        # Get default list or first available list
        lists_response = self._call_todo_api("lists")
        if not lists_response or "value" not in lists_response:
            raise UserError(_("No todo lists found in Microsoft To Do"))

        list_id = lists_response["value"][0]["id"]  # Use first list

        # Prepare todo data
        todo_data = {
            "title": todo.name,
            "body": {"content": todo.description or "", "contentType": "text"},
            "importance": todo.importance,
            "status": todo.status,
        }

        # Add due date if present
        if todo.due_date:
            todo_data["dueDateTime"] = {
                "dateTime": todo.due_date.isoformat(),
                "timeZone": "UTC",
            }

        # Create todo in Microsoft
        response = self._call_todo_api(
            f"lists/{list_id}/tasks", method="POST", data=todo_data
        )

        if response and "id" in response:
            todo.write(
                {
                    "microsoft_todo_id": response["id"],
                    "microsoft_list_id": list_id,
                    "microsoft_list_name": lists_response["value"][0].get(
                        "displayName", "Unknown List"
                    ),
                    "microsoft_etag": response.get("@odata.etag"),
                }
            )

    def _update_microsoft_todo(self, todo):
        """Update an existing todo in Microsoft To Do"""
        self.ensure_one()

        if not todo.microsoft_todo_id or not todo.microsoft_list_id:
            raise UserError(_("Cannot update todo without Microsoft ID"))

        # Prepare update data
        update_data = {
            "title": todo.name,
            "body": {"content": todo.description or "", "contentType": "text"},
            "importance": todo.importance,
            "status": todo.status,
        }

        # Add due date if present
        if todo.due_date:
            update_data["dueDateTime"] = {
                "dateTime": todo.due_date.isoformat(),
                "timeZone": "UTC",
            }
        else:
            update_data["dueDateTime"] = None

        # Update todo in Microsoft
        self._call_todo_api(
            f"lists/{todo.microsoft_list_id}/tasks/{todo.microsoft_todo_id}",
            method="PATCH",
            data=update_data,
        )

    def _delete_microsoft_todo(self, todo):
        """Delete a todo from Microsoft To Do"""
        self.ensure_one()

        if not todo.microsoft_todo_id or not todo.microsoft_list_id:
            return

        self._call_todo_api(
            f"lists/{todo.microsoft_list_id}/tasks/{todo.microsoft_todo_id}",
            method="DELETE",
        )

    def _update_sync_statistics(self):
        """Update sync statistics"""
        self.ensure_one()

        total_todos = self.env["microsoft.todo"].search_count(
            [("user_id", "=", self.user_id.id), ("is_deleted", "=", False)]
        )

        synced_todos = self.env["microsoft.todo"].search_count(
            [
                ("user_id", "=", self.user_id.id),
                ("sync_status", "=", "success"),
                ("is_deleted", "=", False),
            ]
        )

        failed_todos = self.env["microsoft.todo"].search_count(
            [
                ("user_id", "=", self.user_id.id),
                ("sync_status", "=", "error"),
                ("is_deleted", "=", False),
            ]
        )

        self.write(
            {
                "total_todos": total_todos,
                "synced_todos": synced_todos,
                "failed_todos": failed_todos,
            }
        )

    """
        Maping
    """

    def _map_from_microsoft_task(self, todo_list_data, task_data):
        task_id = task_data["id"]
        title = (task_data.get("title") or "").strip() or "No Title"
        # Get task details
        body = (task_data.get("body", {}).get("content") or "").strip()
        importance = task_data.get("importance", "normal")
        status = task_data.get("status", "notStarted")
        due_date = task_data.get("dueDateTime", {}).get("dateTime")
        completed_date = task_data.get("completedDateTime", {}).get("dateTime")
        # Parse due date
        due_datetime = (
            datetime.fromisoformat(due_date.replace("Z", "+00:00"))
            if due_date
            else None
        )
        completed_datetime = (
            datetime.fromisoformat(completed_date.replace("Z", "+00:00"))
            if completed_date
            else None
        )

        return {
            "name": title,
            "description": body,
            "user_id": self.user_id.id,
            "microsoft_todo_id": task_id,
            "microsoft_list_id": todo_list_data["id"],
            "microsoft_list_name": todo_list_data["name"],
            "due_date": due_datetime,
            "importance": importance,
            "status": status,
            "completed_date": completed_datetime,
            "sync_status": "success",
            "last_sync_date": fields.Datetime.now(),
            "sync_error": False,
        }

    def _mark_sync_todo_success(self):
        """Mark todo as successfully synced"""
        self.ensure_one()
        self.write(
            {
                "todo_sync_status": "success",
                "todo_last_sync": fields.Datetime.now(),
                "todo_sync_error": False,
            }
        )
