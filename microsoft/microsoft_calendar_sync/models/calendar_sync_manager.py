# -*- coding: utf-8 -*-
import logging
from datetime import datetime, timedelta, timezone
from odoo import api, fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class CalendarSyncManager(models.Model):
    _name = "microsoft.calendar.sync.manager"
    _description = "Microsoft Calendar Sync Manager"

    user_config_id = fields.Many2one("microsoft.user.config", required=True, ondelete="cascade")
    user_id = fields.Many2one(related="user_config_id.user_id", store=True)

    # ==== HELPERS DÙNG CHUNG ====
    def _get_window(self):
        """Chuẩn hóa & validate khoảng thời gian cho cả pull/push; mặc định 30 ngày."""
        config = self.user_config_id
        if config.calendar_sync_start and config.calendar_sync_end:
            start_dt = config.calendar_sync_start
            end_dt = config.calendar_sync_end
            if start_dt > end_dt:
                raise UserError(
                    _('Invalid time range: "Sync From" must be before "Sync To".')
                )
            if (end_dt - start_dt).days > 120:
                raise UserError(
                    _("Time range too large. Please choose a range within 120 days.")
                )
        else:
            start_dt = fields.Datetime.now()
            end_dt = start_dt + timedelta(days=30)
        return start_dt, end_dt

    def _graph(self):
        """Lấy (credentials, user_identifier) một lần cho mọi call Graph."""
        credentials = self.env[
            "microsoft.client.credentials"
        ].get_active_configuration()
        user_identifier = self.user_config_id.get_microsoft_user_identifier()
        if not user_identifier:
            raise UserError(_("No Microsoft user identifier configured"))
        return credentials, user_identifier

    def _list_ms_calendars(self, credentials, user_identifier):
        resp = credentials.call_graph_api(f"/users/{user_identifier}/calendars")
        return {c["id"]: c for c in (resp.get("value") or [])}

    def _list_ms_events(
        self, credentials, user_identifier, cal_ms_id, start_dt, end_dt
    ):
        start_iso = self._to_graph_iso(start_dt)
        end_iso = self._to_graph_iso(end_dt)
        resp = credentials.call_graph_api(
            f"/users/{user_identifier}/calendars/{cal_ms_id}/calendarView",
            params={"startDateTime": start_iso, "endDateTime": end_iso, "$top": 1000},
        )
        return resp.get("value") or []

    def list_ms_events_delta(
        self, credentials, user_identifier, start_dt, end_dt, sync_token=None
    ):
        """B1: gọi /calendarView/delta để lấy main-changes (single + seriesMaster), lọc bỏ occurrence.
        Trả về (events, next_delta_token)."""
        params = None
        if sync_token:
            params = {"$deltatoken": sync_token}
        else:
            params = {
                "startDateTime": self._to_graph_iso(start_dt),
                "endDateTime": self._to_graph_iso(end_dt),
            }
        # Lấy trang đầu
        data = (
            credentials.call_graph_api(
                f"/users/{user_identifier}/calendarView/delta", params=params
            )
            or {}
        )
        events = list(data.get("value") or [])
        next_link = data.get("@odata.nextLink")

        # Nối các trang còn lại
        while next_link:
            data = credentials.call_graph_api(next_link, prebuilt_url=True) or {}
            events += data.get("value") or []
            next_link = data.get("@odata.nextLink")

        # Lọc bỏ occurrence (đúng như Odoo 17 làm)
        events = [
            e for e in events
            if (e.get("type") or "").lower() not in ("occurrence", "exception")
        ]
        # Lấy deltToken cho lần sau
        delta_link = (data or {}).get("@odata.deltaLink")
        next_delta = None
        if delta_link and "?$deltatoken=" in delta_link:
            next_delta = delta_link.split("?$deltatoken=", 1)[-1]

        return events, next_delta

    def _odoo_events_in_window(self, cal, start_dt, end_dt):
        return self.env["calendar.event"].search(
            [
                ("microsoft_calendar_id", "=", cal.id),
                ("user_id", "=", self.user_id.id),
                ("start", ">=", start_dt),
                ("start", "<=", end_dt),
            ]
        )

    def _ms_event_payload_from_odoo(self, ev):
        start = ev.start
        stop = ev.stop or (ev.start + timedelta(hours=1))
        is_all_day = getattr(ev, "allday", False)
        user_tz = self.env.user.tz or "UTC"

        if is_all_day:
            start_date = fields.Datetime.context_timestamp(self, start).date()
            end_date = fields.Datetime.context_timestamp(self, stop).date()
            if end_date <= start_date:
                end_date = start_date + timedelta(days=1)
            return {
                "subject": ev.name or "No subject",
                "isAllDay": True,
                "start": {"dateTime": f"{start_date}T00:00:00", "timeZone": user_tz},
                "end": {"dateTime": f"{end_date}T00:00:00", "timeZone": user_tz},
                "body": {"contentType": "HTML", "content": ev.description or ""},
                "location": {"displayName": ev.location or ""},
            }

        if stop <= start:
            stop = start + timedelta(hours=1)

        return {
            "subject": ev.name or "No subject",
            "start": {"dateTime": self._to_graph_iso(start), "timeZone": "UTC"},
            "end": {"dateTime": self._to_graph_iso(stop), "timeZone": "UTC"},
            "body": {"contentType": "HTML", "content": ev.description or ""},
            "location": {"displayName": ev.location or ""},
        }

    # TIỆN ÍCH: chuẩn hoá ISO8601 của Graph (UTC Z)
    def _to_graph_iso(self, dt: datetime) -> str:
        # đảm bảo UTC
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        # Graph chấp nhận 'Z' suffix
        return dt.isoformat().replace("+00:00", "Z")

    def _is_local_empty_for_window(self, default_calendar, start_dt, end_dt):
        Event = self.env["calendar.event"]
        # Domain khung thời gian: giao nhau với [start_dt, end_dt]
        domain = [("start", "<", end_dt), ("stop", ">", start_dt)]

        # Nếu mô hình event của bạn có field 'calendar_id' (nhiều dự án có),
        # lọc theo calendar đồng bộ. Nếu không có, fallback theo user/owner.
        if "calendar_id" in Event._fields and default_calendar:
            domain = [("calendar_id", "=", default_calendar.id)] + domain
        elif "user_id" in Event._fields:
            domain = [("user_id", "=", self.user_id.id)] + domain

        # Nếu bạn có field mapping MS (vd: microsoft_event_id), có thể thêm vào:
        # if 'microsoft_event_id' in Event._fields:
        #     domain = [('microsoft_event_id', '!=', False)] + domain

        return Event.search_count(domain) == 0
    def _trim_occurrences_to_window(self, recurrence, start_dt, end_dt):
        Event = self.env['calendar.event']
        if not recurrence:
            return 0
        domain = [('recurrence_id', '=', recurrence.id)]
        # Loại trừ base và exception/occurrence đã map từ MS
        domain += ['|', ('microsoft_event_id', '=', False), ('microsoft_event_id', '=', None)]
        to_del = Event.search(domain + ['|', ('start', '<', start_dt), ('start', '>', end_dt)])
        count = len(to_del)
        if count:
            to_del.unlink()
        return count
    def reconcile_deleted_occurrences(self, recurrence, remote_all_slots, start_dt, end_dt):
        """
        Xoá các occurrence local thuộc recurrence trong [start_dt, end_dt]
        mà KHÔNG thấy xuất hiện trong kết quả /instances của Graph.

        - So khớp theo start (UTC ISO) của local với:
            + start của các instance còn tồn tại, hoặc
            + originalStart của exception isCancelled (nếu có).
        - Bỏ qua các bản ghi đã detach (có microsoft_event_id).
        """
        Event = self.env['calendar.event']
        if not recurrence:
            return 0

        domain = [
            ('recurrence_id', '=', recurrence.id),
            ('start', '>=', start_dt),
            ('start', '<=', end_dt),
        ]
        locals_in_window = Event.search(domain)

        from datetime import datetime as _dt, timedelta as _td
        tol = _td(minutes=1)

        # Chuẩn hoá remote slots → set(datetime)
        remote_dt = set()
        for s in (remote_all_slots or set()):
            try:
                remote_dt.add(_dt.fromisoformat(s))
            except Exception:
                pass

        deleted = 0
        for occ in locals_in_window:
            if not any(abs((occ.start - rdt)) <= tol for rdt in remote_dt):
                occ.unlink()
                deleted += 1
        return deleted


