# -*- coding: utf-8 -*-
import logging
import re
from datetime import datetime, timedelta
from odoo import api, fields, models, _
from odoo.exceptions import UserError


_logger = logging.getLogger(__name__)


class CalendarPullSync(models.Model):
    _name = "microsoft.calendar.pull.sync"
    _description = "Microsoft Calendar Pull Sync (Outlook → Odoo)"

    user_config_id = fields.Many2one(
        "microsoft.user.config", required=True, ondelete="cascade"
    )
    user_id = fields.Many2one(related="user_config_id.user_id", store=True)

    def _map_ms_response_to_odoo_state(self, ms_status: str) -> str:
        mapping = {
            "accepted": "accepted",
            "declined": "declined",
            "tentativelyAccepted": "tentative",
            "tentative": "tentative",  # đề phòng biến thể
            "none": "needsAction",
            None: "needsAction",
            "notResponded": "needsAction",
        }
        return mapping.get((ms_status or "").strip(), "needsAction")

    def sync_from_outlook(self, start_dt: datetime, end_dt: datetime):
        """Sync calendar from Outlook to Odoo"""
        self.ensure_one()

        sync_manager = self.env["microsoft.calendar.sync.manager"].create(
            {"user_config_id": self.user_config_id.id}
        )

        credentials, user_identifier = sync_manager._graph()

        # Sync calendars
        self._sync_calendars(credentials, user_identifier, sync_manager)

        # Sync events
        self._sync_events(credentials, user_identifier, start_dt, end_dt, sync_manager)

    def _sync_calendars(self, credentials, user_identifier, sync_manager):
        """Sync calendars for the user"""
        try:
            # Get user calendars
            calendars_data = credentials.call_graph_api(
                f"/users/{user_identifier}/calendars"
            )

            if calendars_data and "value" in calendars_data:
                outlook_calendars = calendars_data["value"]
                self.user_config_id.total_calendars = len(outlook_calendars)

                # Lấy danh sách calendar IDs từ Outlook
                outlook_calendar_ids = {cal.get("id") for cal in outlook_calendars}

                # Lấy danh sách calendar IDs hiện có trong Odoo
                odoo_calendars = self.env["microsoft.calendar"].search(
                    [("owner_id", "=", self.user_id.id)]
                )
                odoo_calendar_ids = {
                    cal.microsoft_id for cal in odoo_calendars if cal.microsoft_id
                }

                # Xóa những calendar đã bị xóa từ Outlook
                deleted_calendar_ids = odoo_calendar_ids - outlook_calendar_ids
                if deleted_calendar_ids:
                    deleted_calendars = odoo_calendars.filtered(
                        lambda c: c.microsoft_id in deleted_calendar_ids
                    )
                    deleted_count = len(deleted_calendars)
                    deleted_calendars.unlink()
                    _logger.info(
                        f"Deleted {deleted_count} calendars that were removed from Outlook for user {self.user_id.name}"
                    )

                # Process each calendar from Outlook (create/update)
                for calendar_data in outlook_calendars:
                    self._process_calendar(calendar_data)

        except Exception as e:
            _logger.error(
                "Failed to sync calendars for user %s: %s", self.user_id.name, str(e)
            )
            raise

    def _process_calendar(self, calendar_data):
        """Process a single calendar from Microsoft Graph API"""
        calendar_id = calendar_data.get("id")
        calendar_name = calendar_data.get("name")
        is_primary = calendar_data.get("isDefaultCalendar", False)

        # Create or update calendar record
        calendar_vals = {
            "name": calendar_name,
            "microsoft_id": calendar_id,
            "owner_id": self.user_id.id,
            "is_primary": is_primary,
            "color": calendar_data.get("color", "#1f497d"),
            "can_share": calendar_data.get("canShare", True),
            "can_view_private_items": calendar_data.get("canViewPrivateItems", False),
            "can_edit": calendar_data.get("canEdit", True),
        }

        # Check if calendar exists
        existing_calendar = self.env["microsoft.calendar"].search(
            [("microsoft_id", "=", calendar_id)], limit=1
        )

        if existing_calendar:
            existing_calendar.write(calendar_vals)
        else:
            self.env["microsoft.calendar"].create(calendar_vals)

    def _sync_events(
        self,
        credentials,
        user_identifier,
        start_dt: datetime,
        end_dt: datetime,
        sync_manager,
    ):
        calendars = self.env["microsoft.calendar"].search(
            [("owner_id", "=", self.user_id.id)]
        )
        primary_cal = calendars.filtered(lambda c: c.is_primary)[:1] or calendars[:1]
        default_calendar = primary_cal and primary_cal[0] or False

        """Sync events for the user"""
        try:
            # --- A. Chọn URL bắt đầu: ưu tiên delta_link đã lưu ---
            delta_link = (self.user_config_id.calendar_delta_link or "").strip()
            reset_delta = False
            last_sync_start = self.user_config_id.last_sync_start_range
            last_sync_end = self.user_config_id.last_sync_end_range
            if delta_link and (last_sync_start or last_sync_end):
                if (last_sync_start and start_dt != last_sync_start) or (
                    last_sync_end and end_dt != last_sync_end
                ):
                    reset_delta = True

            if reset_delta:
                self.user_config_id.write(
                    {
                        "calendar_delta_link": False,
                        "calendar_delta_token": False,
                    }
                )
                delta_link = ""
            try:
                if delta_link and sync_manager._is_local_empty_for_window(
                    default_calendar, start_dt, end_dt
                ):
                    self.user_config_id.write(
                        {
                            "calendar_delta_link": False,
                            "calendar_delta_token": False,
                        }
                    )
                    delta_link = ""  # ép rơi vào nhánh "lần đầu" bên dưới
            except Exception as e:
                _logger.warning("Skip local-empty check due to: %s", e)
            events_payloads = []
            if delta_link:
                data = credentials.call_graph_api(delta_link, prebuilt_url=True) or {}
            else:
                params = {
                    "startDateTime": sync_manager._to_graph_iso(start_dt),
                    "endDateTime": sync_manager._to_graph_iso(end_dt),
                }
                data = (
                    credentials.call_graph_api(
                        f"/users/{user_identifier}/calendarView/delta", params=params
                    )
                    or {}
                )
            events_payloads.append(data)
            # --- B. Phân trang qua @odata.nextLink ---
            next_link = data.get("@odata.nextLink")
            while next_link:
                data = credentials.call_graph_api(next_link, prebuilt_url=True) or {}
                events_payloads.append(data)
                next_link = data.get("@odata.nextLink")

            # --- C. Gom events + phân loại ---
            delta_events = []
            for p in events_payloads:
                delta_events += p.get("value") or []

            singles, masters, removed = [], [], []
            for ev in delta_events:
                if ev.get("@removed"):
                    removed.append(ev)
                    continue
                t = (ev.get("type") or "").lower()
                if t == "seriesmaster":
                    masters.append(ev)
                elif t in ("", "singleinstance"):
                    singles.append(ev)
                else:
                    continue
                    # occurrence/exception bỏ qua ở bước delta
            masters = list({e.get("id"): e for e in masters if e.get("id")}.values())
            singles = list({e.get("id"): e for e in singles if e.get("id")}.values())
            # --- D. Áp removed ---
            self._apply_removed_from_delta(removed)

            synced_count = 0
            failed_count = 0
            service = self.env["microsoft.calendar.recurrence.service"]

            # Với mỗi master -> gọi instances
            for m in masters:
                master_id = m.get("id")
                try:
                    instances = (
                        credentials.call_graph_api(
                            f"/users/{user_identifier}/events/{master_id}/instances",
                            params={
                                "startDateTime": sync_manager._to_graph_iso(start_dt),
                                "endDateTime": sync_manager._to_graph_iso(end_dt),
                                "$top": 500,
                            },
                        )
                        or {}
                    )
                    occs = instances.get("value") or []

                    exceptions = [
                        x for x in occs if (x.get("type") or "").lower() == "exception"
                    ]
                    remote_existing_slots = set()
                    for it in occs or []:
                        s = ((it.get("start") or {}).get("dateTime") or "").strip()
                        if s:
                            remote_existing_slots.add(
                                self.fix_isoformat(s).replace("Z", "+00:00")
                            )


                    base, rec = service.process_series(
                        master_event=m,
                        exceptions=exceptions,
                        calendar=default_calendar,
                        user=self.user_id,
                        window_end=end_dt,  # <<< quan trọng để clamp
                        instances=occs,
                    )
                    try:
                        sync_manager._trim_occurrences_to_window(rec, start_dt, end_dt)
                    except Exception:
                        _logger.exception(
                            "Failed to trim occurrences for series %s", m.get("id")
                        )
                    synced_count += 1
                    try:
                        sync_manager.reconcile_deleted_occurrences(
                            rec, remote_existing_slots, start_dt, end_dt
                        )
                    except Exception:
                        _logger.exception(
                            "Failed to reconcile deletions for series %s", m.get("id")
                        )
                except Exception as e:
                    failed_count += 1
                    _logger.error(
                        "Failed to process series master %s: %s", master_id, str(e)
                    )
            # ---Event đơn lẻ
            for event_data in singles:
                try:
                    self._process_event(
                        event_data,
                        calendar=default_calendar,
                        credentials=credentials,
                        user_identifier=user_identifier,
                    )
                    synced_count += 1
                except Exception as e:
                    failed_count += 1
                    _logger.error("Failed to process single event: %s", str(e))

            self.user_config_id.synced_events = synced_count
            self.user_config_id.failed_events = failed_count

            # --- F. Cập nhật deltaLink (và optionally token) ---
            last_payload = events_payloads[-1] if events_payloads else {}
            new_delta_link = last_payload.get("@odata.deltaLink")
            if new_delta_link:
                self.user_config_id.write(
                    {
                        "calendar_delta_link": new_delta_link,
                        "calendar_delta_token": self._extract_deltatoken_from_link(
                            new_delta_link
                        ),
                        "delta_updated_at": fields.Datetime.now(),
                        "last_sync_start_range": start_dt,
                        "last_sync_end_range": end_dt,
                    }
                )
            # Sau khi hoàn thành đồng bộ, dọn dẹp các events trùng lặp
            try:
                cleaned_count = self._cleanup_duplicate_events(start_dt, end_dt)
                if cleaned_count > 0:
                    _logger.info(
                        f"Cleaned up {cleaned_count} duplicate events after sync"
                    )
            except Exception as e:
                _logger.error(f"Error cleaning up duplicate events: {str(e)}")

        except UserError as ue:
            # Nếu token delta invalid (410/fullSyncRequired/SyncStateNotFound) → reset & chạy lại full
            msg = (str(ue) or "").lower()
            if "410" in msg or "fullsyncrequired" in msg or "syncstatenotfound" in msg:
                _logger.warning(
                    "Delta token invalid; resetting and fallback to full window."
                )
                self.user_config_id.write(
                    {"calendar_delta_link": False, "calendar_delta_token": False}
                )
                # Gọi lại lần đầu (full window)
                return self._sync_events(
                    credentials, user_identifier, start_dt, end_dt, sync_manager
                )
            raise

    # NEW helper
    def _extract_deltatoken_from_link(self, link: str) -> str:
        # Rút gọn: tách phần sau $deltatoken= nếu cần debug/ghi log
        try:
            from urllib.parse import urlparse, parse_qs

            qs = parse_qs(urlparse(link).query)
            tok = qs.get("$deltatoken") or qs.get(
                "%24deltatoken"
            )  # đề phòng đã URL-encode
            if tok and len(tok):
                return tok[0]
        except Exception:
            pass
        return False

    def _apply_removed_from_delta(self, removed_items):
        """Xử lý các phần tử đã xóa/huỷ từ Outlook"""
        deleted_count = 0
        if not removed_items:
            return deleted_count

        for rem in removed_items:
            ms_id = rem.get("id")
            if not ms_id:
                continue

            # 1) Xóa event đơn lẻ theo microsoft_event_id
            events = self.env["calendar.event"].search(
                [("microsoft_event_id", "=", ms_id), ("user_id", "=", self.user_id.id)]
            )

            if events:
                # Kiểm tra xem có phải base event của recurrence không
                for event in events:
                    if event.follow_recurrence and not event.recurrence_id:
                        # Đây là base event của recurrence -> xóa toàn bộ series
                        _logger.info(f"Deleting recurrence series for master {ms_id}")
                        event.recurrence_id.unlink()  # Xóa recurrence sẽ xóa tất cả occurrences
                    else:
                        # Event đơn lẻ hoặc detached occurrence
                        event.unlink()
                    deleted_count += 1

        return deleted_count

    def fix_isoformat(self, dt_str):
        # Sửa phần microseconds về tối đa 6 chữ số
        return re.sub(r"(\.\d{6})\d+", r"\1", dt_str)

    def _process_event(
        self, event_data, calendar=None, credentials=None, user_identifier=None
    ):
        """Process a single event from Microsoft Graph API"""
        event_id = event_data.get("id")
        subject = event_data.get("subject", "No Subject")

        start_time = event_data.get("start", {}).get("dateTime")
        end_time = event_data.get("end", {}).get("dateTime")

        if start_time:
            fixed_start = self.fix_isoformat(start_time).replace("Z", "+00:00")
            start_datetime = datetime.fromisoformat(fixed_start)
        else:
            start_datetime = datetime.now()

        if end_time:
            fixed_end = self.fix_isoformat(end_time).replace("Z", "+00:00")
            end_datetime = datetime.fromisoformat(fixed_end)
        else:
            end_datetime = start_datetime + timedelta(hours=1)

        if not calendar:
            calendar_id = (
                (event_data.get("calendar") or {}).get("id")
                or event_data.get("calendarId")
                or event_data.get("parentFolderId")
            )
            if calendar_id:
                calendar = self.env["microsoft.calendar"].search(
                    [("microsoft_id", "=", calendar_id)], limit=1
                )
            if not calendar:
                calendar = self.env["microsoft.calendar"].search(
                    [("owner_id", "=", self.user_id.id), ("is_primary", "=", True)],
                    limit=1,
                ) or self.env["microsoft.calendar"].search(
                    [("owner_id", "=", self.user_id.id)], limit=1
                )

        base_vals = {
            "name": subject,
            "start": start_datetime,
            "stop": end_datetime,
            "description": event_data.get("bodyPreview", ""),
            "location": event_data.get("location", {}).get("displayName", ""),
            "user_id": self.user_id.id,
            "microsoft_event_id": event_id,
            "microsoft_web_link": event_data.get("webLink", ""),
        }

        if (
            event_data.get("isOnlineMeeting")
            and event_data.get("onlineMeetingProvider") == "teamsForBusiness"
        ):

            online_meeting = event_data.get("onlineMeeting") or {}
            join_url = online_meeting.get("joinUrl")

            if join_url:
                base_vals.update(
                    {
                        "teams_join_url": join_url,
                        "is_teams_meeting": True,
                        "teams_meeting_id": event_data.get("id"),
                        "teams_last_sync": fields.Datetime.now(),
                    }
                )

        if calendar:
            base_vals["microsoft_calendar_id"] = calendar.id

        org = event_data.get("organizer") or {}
        org_email = (org.get("emailAddress") or {}).get("address")
        if org_email:
            base_vals["teams_organizer_email"] = org_email

        current_mailbox_email = (self.user_config_id.email or "").lower().strip()

        is_organizer = bool(event_data.get("isOrganizer")) or (
            org_email and current_mailbox_email and org_email == current_mailbox_email
        )
        source_event = event_data
        if not is_organizer and event_id and org_email and credentials:
            try:
                source_event = (
                    credentials.call_graph_api(
                        f"/users/{org_email}/events/{event_id}",
                        params={
                            "$select": "id,subject,organizer,attendees,isOrganizer"
                        },
                    )
                    or event_data
                )
            except Exception:
                source_event = event_data

        ms_attendees = (source_event or {}).get("attendees") or []
        partner_ids, attendee_cmds = [], []
        for a in ms_attendees:
            email_info = a.get("emailAddress") or {}
            email = (email_info.get("address") or "").lower().strip()
            name = email_info.get("name") or email
            if not email:
                continue

            ms_resp = (a.get("status") or {}).get("response")
            odoo_state = self._map_ms_response_to_odoo_state(ms_resp)

            partner = self.env["res.partner"].search(
                [("email", "ilike", email)], limit=1
            )
            if not partner:
                partner = self.env["res.partner"].create(
                    {"name": name or email, "email": email, "is_company": False}
                )

            if partner.id not in partner_ids:
                partner_ids.append(partner.id)
                attendee_cmds.append(
                    (
                        0,
                        0,
                        {
                            "partner_id": partner.id,
                            "email": partner.email or email,
                            "state": odoo_state,
                        },
                    )
                )

        if self.user_id.partner_id and self.user_id.partner_id.id not in partner_ids:
            user_partner = self.user_id.partner_id
            partner_ids.append(user_partner.id)
            attendee_cmds.append(
                (
                    0,
                    0,
                    {
                        "partner_id": user_partner.id,
                        "email": user_partner.email or current_mailbox_email,
                        "state": "accepted",
                    },
                )
            )

        relation_vals = {
            "attendee_ids": [(5, 0, 0)] + attendee_cmds,
            "partner_ids": [(6, 0, partner_ids)],
        }
        vals = {**base_vals, **relation_vals}

        existing_event = self.env["calendar.event"].search(
            [
                "|",
                ("microsoft_event_id", "=", event_id),
                "&",
                "&",
                ("name", "=", subject),
                ("start", "=", start_datetime),
                ("user_id", "=", self.user_id.id),
            ],
            limit=1,
        )

        if existing_event:
            existing_event.write(vals)
        else:
            self.env["calendar.event"].create(vals)

    def _cleanup_duplicate_events(self, start_dt, end_dt):
        """Xóa các event trùng lặp sau khi đồng bộ recurrence bị tách"""
        Event = self.env["calendar.event"]

        # Bước 1: Tìm tất cả các event trong khoảng thời gian đã đồng bộ
        all_events = Event.search(
            [
                ("user_id", "=", self.user_id.id),
                ("start", ">=", start_dt),
                ("start", "<=", end_dt),
            ]
        )

        # Bước 2: Nhóm events theo thời gian bắt đầu
        events_by_start = {}
        for event in all_events:
            start_key = event.start.strftime("%Y-%m-%dT%H:%M:%S")
            if start_key not in events_by_start:
                events_by_start[start_key] = []
            events_by_start[start_key].append(event)

        # Bước 3: Xử lý các nhóm có nhiều hơn 1 event (trùng lặp)
        deleted_count = 0
        for start_time, events in events_by_start.items():
            if len(events) <= 1:
                continue

            # Ưu tiên giữ lại event theo thứ tự:
            # 1. Event có microsoft_event_id (đã được map với Microsoft)
            # 2. Event thuộc recurrence có endDate cao nhất (recurrence mới nhất)
            # 3. Event có ID cao nhất (được tạo sau)

            events_with_ms_id = [e for e in events if e.microsoft_event_id]
            if events_with_ms_id:
                # Nếu có nhiều event có microsoft_event_id, ưu tiên theo recurrence mới
                events_with_recurrence = [
                    e for e in events_with_ms_id if e.recurrence_id
                ]
                if events_with_recurrence:
                    # Sắp xếp theo ID của recurrence (cao nhất là mới nhất)
                    sorted_events = sorted(
                        events_with_recurrence,
                        key=lambda e: e.recurrence_id.id,
                        reverse=True,
                    )
                    keep_event = sorted_events[0]
                else:
                    # Nếu không có event nào thuộc recurrence, giữ event mới nhất
                    sorted_events = sorted(
                        events_with_ms_id, key=lambda e: e.id, reverse=True
                    )
                    keep_event = sorted_events[0]
            else:
                # Nếu không có event nào có microsoft_event_id, ưu tiên theo recurrence
                events_with_recurrence = [e for e in events if e.recurrence_id]
                if events_with_recurrence:
                    # Sắp xếp theo ID của recurrence (cao nhất là mới nhất)
                    sorted_events = sorted(
                        events_with_recurrence,
                        key=lambda e: e.recurrence_id.id,
                        reverse=True,
                    )
                    keep_event = sorted_events[0]
                else:
                    # Nếu không có event nào thuộc recurrence, giữ event mới nhất
                    sorted_events = sorted(events, key=lambda e: e.id, reverse=True)
                    keep_event = sorted_events[0]

            # Xóa các event còn lại (ngoại trừ event được giữ lại)
            events_to_delete = [e for e in events if e.id != keep_event.id]
            if events_to_delete:
                _logger.info(
                    f"Cleaning up {len(events_to_delete)} duplicate events at {start_time}"
                )
                for event in events_to_delete:
                    event.unlink()
                    deleted_count += 1

        if deleted_count > 0:
            _logger.info(f"Cleaned up total {deleted_count} duplicate events")

        return deleted_count
