# -*- coding: utf-8 -*-
import logging
from datetime import datetime, timedelta
from odoo import api, fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class MicrosoftUserConfig(models.Model):
    _inherit = "microsoft.user.config"

    calendar_delta_link = fields.Text("Calendar Delta Link")      
    calendar_delta_token = fields.Char("Calendar Delta Token")    
    delta_updated_at = fields.Datetime("Delta Updated At")
    last_sync_start_range = fields.Datetime("Last Sync Start Range")
    last_sync_end_range = fields.Datetime("Last Sync End Range")

    # Calendar sync fields
    sync_calendar = fields.Boolean(
        string="Sync Calendar", default=False, help="Enable calendar synchronization"
    )
    sync_frequency = fields.Selection(
        [
            ("15", "Every 15 minutes"),
            ("30", "Every 30 minutes"),
            ("60", "Every hour"),
            ("120", "Every 2 hours"),
            ("240", "Every 4 hours"),
            ("480", "Every 8 hours"),
            ("1440", "Daily"),
        ],
        string="Calendar Sync Frequency",
        default="30",
        help="How often to sync calendar",
    )

    # Calendar sync status
    calendar_last_sync = fields.Datetime(string="Last Calendar Sync")
    calendar_sync_status = fields.Selection(
        [
            ("not_synced", "Not Synced"),
            ("syncing", "Syncing"),
            ("success", "Success"),
            ("error", "Error"),
        ],
        string="Calendar Sync Status",
        default="not_synced",
    )
    calendar_sync_error = fields.Text(string="Calendar Sync Error")

    # Calendar statistics
    total_calendars = fields.Integer(string="Total Calendars", default=0)
    total_events = fields.Integer(
        string="Total Events",
        compute="_compute_total_events",
        store=True,
        help="Total number of events for this user on Odoo",
    )
    synced_events = fields.Integer(string="Synced Events", default=0)
    failed_events = fields.Integer(string="Failed Events", default=0)

    # Time sync calendar
    calendar_sync_start = fields.Datetime(string="Sync From")
    calendar_sync_end = fields.Datetime(string="Sync To")

    @api.depends("user_id", "sync_calendar")
    def _compute_total_events(self):
        """Tự động tính toán total_events dựa trên user_id"""
        for record in self:
            if record.sync_calendar and record.user_id:
                # Đếm tất cả events của user (không giới hạn thời gian)
                total_count = self.env["calendar.event"].search_count(
                    [("user_id", "=", record.user_id.id)]
                )
                record.total_events = total_count
            else:
                record.total_events = 0

    def _update_total_calendars_count(self):
        self.ensure_one()
        count = self.env["microsoft.calendar"].search_count(
            [("owner_id", "=", self.user_id.id)]
        )
        self.total_calendars = count

    def _update_total_events_count(self):
        """Cập nhật tổng số events của user trên Odoo"""
        self.ensure_one()
        self.invalidate_recordset(["total_events"])
        self._compute_total_events()

    def action_sync_calendar(self):
        """Sync calendar for this user"""
        self.ensure_one()

        if not self.sync_calendar:
            raise UserError(_("Calendar sync is not enabled for this user"))

        # Tạo sync manager để lấy window
        sync_manager = self.env["microsoft.calendar.sync.manager"].create({
            "user_config_id": self.id
        })
        start_dt, end_dt = sync_manager._get_window()

        try:
            self.calendar_sync_status = "syncing"

            # Sử dụng pull sync để đồng bộ từ Outlook về Odoo
            pull_sync = self.env["microsoft.calendar.pull.sync"].create({
                "user_config_id": self.id
            })
            pull_sync.sync_from_outlook(start_dt, end_dt)

            self.calendar_sync_status = "success"
            self.calendar_last_sync = fields.Datetime.now()
            self.calendar_sync_error = False

            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": _("Success"),
                    "message": _("Calendar sync completed successfully!"),
                    "type": "success",
                },
            }

        except Exception as e:
            self.calendar_sync_status = "error"
            self.calendar_sync_error = str(e)
            _logger.error(
                "Calendar sync failed for user %s: %s", self.user_id.name, str(e)
            )
            raise UserError(_("Calendar sync failed: %s") % str(e))

    def action_open_push_wizard(self):
        self.ensure_one()
        # Lấy các event chưa đồng bộ hoặc đã đồng bộ nhưng muốn cho phép chọn lại
        # events = self.env['calendar.event'].search([
        #     ('user_id', '=', self.user_id.id),
        # ])
        return {
            'type': 'ir.actions.act_window',
            'name': _('Push Events to Outlook'),
            'res_model': 'calendar.event.push.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_user_config_id': self.id,
                # 'default_event_ids': [(6, 0, events.ids)],
            }
        }

    def action_view_calendars(self):
        """View synced calendars for this user"""
        self.ensure_one()

        return {
            "name": _("Microsoft Calendars - %s") % self.user_id.name,
            "type": "ir.actions.act_window",
            "res_model": "microsoft.calendar",
            "view_mode": "tree,form",
            "domain": [("owner_id", "=", self.user_id.id)],
            "context": {
                "default_owner_id": self.user_id.id,
                "search_default_owner_id": self.user_id.id,
            },
        }

    def action_view_events(self):
        """View synced calendar events for this user"""
        self.ensure_one()

        start_dt = self.calendar_sync_start or fields.Datetime.now()
        end_dt = self.calendar_sync_end or (start_dt + timedelta(days=30))
        domain = [
            ("user_id", "=", self.user_id.id),
            ("start", ">=", start_dt),
            ("start", "<=", end_dt)
        ]

        return {
            "name": _("Calendar Events - %s") % self.user_id.name,
            "type": "ir.actions.act_window",
            "res_model": "calendar.event",
            "view_mode": "calendar,tree,form",
            "domain": domain,
            "context": {
                "default_user_id": self.user_id.id,
                "search_default_user_id": self.user_id.id,
            },
        }

    def action_sync_all(self):
        """Override to include calendar sync"""
        self.ensure_one()

        if self.sync_calendar:
            return self.action_sync_calendar()
        else:
            return super(MicrosoftUserConfig, self).action_sync_all()

    @api.model
    def sync_all_calendar_configurations(self):
        """Sync all active calendar configurations"""
        configs = self.search(
            [
                ("is_active", "=", True),
                ("sync_calendar", "=", True),
                "|",
                (
                    "calendar_last_sync",
                    "<=",
                    fields.Datetime.now() - timedelta(minutes=int(self.sync_frequency)),
                ),
                ("calendar_last_sync", "=", False),
            ]
        )

        for config in configs:
            try:
                config.action_sync_calendar()
            except Exception as e:
                _logger.error(
                    "Failed to sync calendar for configuration %s: %s",
                    config.name,
                    str(e),
                )
