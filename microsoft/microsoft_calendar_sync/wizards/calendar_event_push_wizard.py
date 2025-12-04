from odoo import models, fields, api, _

class CalendarEventPushWizard(models.TransientModel):
    _name = 'calendar.event.push.wizard'
    _description = 'Wizard chọn sự kiện để đồng bộ lên Outlook'

    user_config_id = fields.Many2one('microsoft.user.config', required=True)
    event_ids = fields.Many2many('calendar.event', string='Events to Sync')

    def action_push_selected_events(self):
        self.ensure_one()
        sync_manager = self.env["microsoft.calendar.sync.manager"].create({
            "user_config_id": self.user_config_id.id
        })
        credentials, user_identifier = sync_manager._graph()
        for event in self.event_ids:
            payload = sync_manager._ms_event_payload_from_odoo(event)
            cal = event.microsoft_calendar_id
            if not cal or not cal.microsoft_id:
                continue
            # Nếu event đã có microsoft_event_id thì cập nhật, chưa có thì tạo mới
            if event.microsoft_event_id:
                updated = credentials.call_graph_api(
                    f"/users/{user_identifier}/events/{event.microsoft_event_id}",
                    method="PATCH",
                    data=payload,
                )
                if updated and updated.get("id"):
                    event.microsoft_last_sync = fields.Datetime.now()
                    event.microsoft_sync_status = 'synced'
                    event.microsoft_sync_error = False
                else:
                    event.microsoft_sync_status = 'sync_error'
                    event.microsoft_sync_error = "Failed to update event on Outlook"
            else:
                created = credentials.call_graph_api(
                    f"/users/{user_identifier}/calendars/{cal.microsoft_id}/events",
                    method="POST",
                    data=payload,
                )
                if created and created.get("id"):
                    event.microsoft_event_id = created["id"]
                    event.microsoft_web_link = created.get("webLink", "")
                    event.microsoft_last_sync = fields.Datetime.now()
                    event.microsoft_sync_status = 'synced'
                    event.microsoft_sync_error = False
                else:
                    event.microsoft_sync_status = 'sync_error'
                    event.microsoft_sync_error = "Failed to create event on Outlook"

        return {
            "type": "ir.actions.act_window_close",
            "effect": {
                "fadeout": "slow",
                "message": _("Calendar push completed successfully!"),
                "type": "rainbow_man",
            },
        }

    