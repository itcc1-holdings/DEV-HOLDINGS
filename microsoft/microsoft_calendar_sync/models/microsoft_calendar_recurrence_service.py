from datetime import datetime, timedelta, timezone, time
import logging
import re

from odoo import api, models, fields

_logger = logging.getLogger(__name__)

# Microsoft → iCal
DOW_MAP_MS_TO_ICAL = {
    'monday': 'MO', 'tuesday': 'TU', 'wednesday': 'WE',
    'thursday': 'TH', 'friday': 'FR', 'saturday': 'SA', 'sunday': 'SU',
}
INDEX_TO_BYSETPOS = {'first': 1, 'second': 2, 'third': 3, 'fourth': 4, 'last': -1}


class MicrosoftCalendarRecurrenceService(models.AbstractModel):
    _name = 'microsoft.calendar.recurrence.service'
    _description = 'Bridge Microsoft Graph recurrence → Odoo calendar.recurrence'

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    def process_series(
        self,
        master_event: dict,
        exceptions: list,
        calendar,
        user,
        window_end=None,
        instances=None,
    ):
        """Tạo/cập nhật base event + calendar.recurrence từ series master.
        Sau đó, gọi _apply_recurrence() để Odoo sinh occurrences;
        cuối cùng áp các exception (tách instance & cập nhật fields).
        Trả về (base_event, recurrence).
        """
        if not master_event:
            return None, None

        # Trích xuất endDate từ recurrence range trong master_event
        recurrence_range = (master_event.get("recurrence") or {}).get("range") or {}
        if recurrence_range.get("type") == "endDate" and recurrence_range.get("endDate"):
            # Sử dụng endDate từ API làm window_end nếu nó nhỏ hơn window_end hiện tại
            end_date_str = recurrence_range.get("endDate")
            try:

                y, m, d = map(int, end_date_str.split("-"))
                range_end = datetime.combine(datetime(y, m, d), time(23, 59, 59))

                if window_end is None or range_end < window_end:
                    _logger.info(f"Using recurrence endDate {end_date_str} as window_end")
                    window_end = range_end
            except Exception as e:
                _logger.warning(f"Failed to parse recurrence endDate: {str(e)}")

        base_event = self._ensure_base_event(master_event, calendar, user)
        recurrence = self._ensure_recurrence(
            master_event, base_event, window_end=window_end
        )

        # Cho Odoo tự expand occurrences (và thiết lập alarm)
        self._apply_recurrence_safe(recurrence)
        self._normalize_occurrence_flags(recurrence)

        # Map occurrences với instances từ API và gán microsoft_event_id
        if instances:
            self._map_occurrences_to_instances(recurrence, instances)

        # Áp dụng exceptions
        for ex in (exceptions or []):
            try:
                self._apply_exception(recurrence, ex, calendar)
            except Exception:
                _logger.exception("Failed to apply exception for series %s", master_event.get('id'))
        return base_event, recurrence

    # --- helpers (đặt trong class)

    def _safe_subject(self, ev: dict):
        subj = (ev.get("subject") or "").strip()
        if subj:
            return subj
        preview = (ev.get("bodyPreview") or "").strip()
        return preview or "No Subject"
    # ------------------------------------------------------------------ #
    # Base event & Recurrence
    # ------------------------------------------------------------------ #
    def _ensure_base_event(self, master_event: dict, calendar, user):
        """Tạo/cập nhật event gốc cho chuỗi (follow_recurrence=True)."""
        Event = self.env['calendar.event']
        start_dt = self._parse_ms_datetime(master_event.get('start')) or datetime.now(tz=timezone.utc)
        end_dt = self._parse_ms_datetime(master_event.get('end')) or (start_dt + timedelta(hours=1))
        master_id = (master_event.get("id") or "").strip()

        vals = {
            "name": master_event.get("subject"),
            "start": start_dt,
            "stop": end_dt,
            "user_id": user.id,
            "location": (master_event.get("location") or {}).get("displayName", ""),
            "description": master_event.get("bodyPreview") or "",
            "microsoft_web_link": master_event.get("webLink", ""),
            "follow_recurrence": True,
            "recurrency": True,
            "recurrence_id": False,
            "microsoft_event_id": master_id,  # << tránh lẫn với occurrence
        }

        vals.update(self._extract_teams_data(master_event))

        if calendar:
            vals["microsoft_calendar_id"] = calendar.id

        existing = Event.search(
            [
                ("microsoft_event_id", "=", master_id),
                ("user_id", "=", user.id),
                ("follow_recurrence", "=", True),
            ],
            limit=1,
        )
        if existing:
            existing.write(vals)
            base_event = existing
        else:
            base_event = Event.create(vals)
        return base_event

    def _ensure_recurrence(self, master_event: dict, base_event, *, window_end=None):
        """Tạo/cập nhật calendar.recurrence (RRULE + event_tz + base_event_id)."""
        Recurrence = self.env['calendar.recurrence']
        start_dt = self._parse_ms_datetime(master_event.get('start'))
        event_tz = (master_event.get('start') or {}).get('timeZone') \
                   or master_event.get('originalStartTimeZone') or 'UTC'
        rrule = self._ms_to_rrule(
            master_event.get("recurrence") or {},
            start_dt,
            event_tz,
            clamp_until=window_end,
        )
        master_id = master_event.get("id")
        vals = {
            "base_event_id": base_event.id,
            "event_tz": event_tz,
            "rrule": rrule,
            "name": rrule,  # hoặc tự format tên đẹp hơn
        }
        rec = Recurrence.search(
            [("base_event_id", "=", base_event.id)], limit=1
        ) or Recurrence.search(
            [("base_event_id.microsoft_event_id", "=", master_id)], limit=1
        )

        if rec:
            rec.write(vals)
        else:
            rec = Recurrence.create(vals)
        return rec

    def _apply_recurrence_safe(self, recurrence):
        if recurrence and hasattr(recurrence, '_apply_recurrence'):
            # Trước khi apply, tìm tất cả exceptions đã detach từ recurrence này
            base_event = recurrence.base_event_id
            if base_event and base_event.microsoft_event_id:
                # Tìm tất cả exceptions đã detach
                detached_exceptions = self.env['calendar.event'].search([
                    ('microsoft_event_id', '=', base_event.microsoft_event_id),
                    ('recurrence_id', '=', False),  # Đã detach
                    ('follow_recurrence', '=', False),  # Không phải event master
                    ('user_id', '=', base_event.user_id.id)
                ])

                if detached_exceptions:
                    _logger.info(f"Found {len(detached_exceptions)} detached exceptions for recurrence {recurrence.id}")

                    # Ghi nhớ start datetime của exceptions để không tạo lại
                    exception_starts = set(ex.start for ex in detached_exceptions)

                    # Gọi hàm gốc để tạo occurrences
                    recurrence._apply_recurrence()

                    # Tìm các event mới được tạo ra (có thể có duplicate với exception)
                    # Xóa các event trùng với exceptions
                    to_delete = self.env["calendar.event"].search(
                        [
                            ("recurrence_id", "=", recurrence.id),
                            ("start", "in", list(exception_starts)),
                        ]
                    )

                    if to_delete:
                        _logger.info(f"Removing {len(to_delete)} duplicate occurrences")
                        to_delete.unlink()
                    return

            # Nếu không có exceptions hoặc không thể áp dụng patch
            recurrence._apply_recurrence()
        else:
            _logger.warning('calendar.recurrence._apply_recurrence not found; occurrences may not be expanded.')

    def _normalize_occurrence_flags(self, recurrence):
        Event = self.env['calendar.event']
        if not recurrence:
            return
        # Occurrence phải follow_recurrence = False
        occs_wrong = Event.search([
            ('recurrence_id', '=', recurrence.id),
            ('follow_recurrence', '=', True),
        ])
        if occs_wrong:
            occs_wrong.write({'follow_recurrence': False})
        # Base luôn đúng chuẩn
        base = recurrence.base_event_id
        if base:
            base.write({'follow_recurrence': True, 'recurrence_id': False})

    # ------------------------------------------------------------------ #
    # Exceptions (detach 1 instance & update)
    # ------------------------------------------------------------------ #
    def _apply_exception(self, recurrence, ms_exception: dict, calendar):
        """Tách 1 occurrence khỏi chuỗi và cập nhật theo exception.
        - Xác định occurrence bằng originalStart (ưu tiên) hoặc start.
        - write({'recurrence_id': False, 'recurrency': True}) để detach.
        - Ghi các field đã thay đổi (name/time/location/description/id/link).
        """
        Event = self.env['calendar.event']
        exception_id = ms_exception.get("id")
        start_dt = self._parse_ms_datetime(ms_exception.get('start'))
        series_master_id = ms_exception.get("seriesMasterId")

        # ✅ CHECK: Kiểm tra đơn giản xem đây có phải là master exception
        is_master_exception = False
        base_event = recurrence.base_event_id if recurrence else None
        original_start = self._get_original_start_time(ms_exception, base_event)

        if (base_event and series_master_id and 
            base_event.microsoft_event_id == series_master_id):

            if original_start and base_event.start:
                time_diff = abs((original_start - base_event.start).total_seconds())
                # Nếu sai lệch ít hơn 24 giờ -> có thể là master exception
                # (vì occurrenceId chỉ có date, không có time chính xác)
                is_master_exception = time_diff < 86400  # 24 hours

            _logger.info(f"  Is master exception: {is_master_exception}")

        # ✅ UPDATE: Nếu là master exception, update base event
        if is_master_exception and base_event:
            _logger.info(
                f"Updating base event {base_event.id} from master exception {exception_id}"
            )

            base_values = {
                "name": ms_exception.get("subject") or base_event.name,
                "start": start_dt or base_event.start,
                "stop": (
                    self._parse_ms_datetime(ms_exception.get("end")) or base_event.stop
                ),
                "location": (ms_exception.get("location") or {}).get("displayName", "")
                or base_event.location,
                "description": ms_exception.get("bodyPreview") or base_event.description,
                "microsoft_web_link": ms_exception.get("webLink", "")
                or base_event.microsoft_web_link,
            }

            base_values.update(self._extract_teams_data(ms_exception))

            if calendar:
                base_values["microsoft_calendar_id"] = calendar.id

            base_event.write(base_values)
            _logger.info(f"Updated base event successfully")
            return

        occ = False

        # 1. Tìm theo microsoft_event_id và recurrence_id
        if exception_id:
            occ = Event.search(
                [
                    ("recurrence_id", "=", recurrence.id),
                    ("microsoft_event_id", "=", exception_id),
                ],
                limit=1,
            )

            if occ:
                _logger.info(
                    f"Found occurrence by microsoft_event_id and recurrence_id: {occ.id}"
                )

        # 2. Tìm theo microsoft_event_id (có thể đã detach)
        if not occ and exception_id:
            occ = Event.search(
                [
                    ("microsoft_event_id", "=", exception_id),
                    ("user_id", "=", recurrence.base_event_id.user_id.id),
                ],
                limit=1,
            )

            if occ:
                _logger.info(f"Found occurrence by microsoft_event_id only: {occ.id}")

        # 3. ✅ NEW: Nếu không tìm thấy và có đủ thông tin, tạo occurrence mới
        if not occ and original_start and series_master_id == base_event.microsoft_event_id:
            _logger.info(f"Creating new occurrence for exception {exception_id}")

            duration = base_event.stop - base_event.start

            occ_vals = {
                "name": base_event.name,
                "start": original_start,
                "stop": original_start + duration,
                "location": base_event.location,
                "description": base_event.description,
                "user_id": base_event.user_id.id,
                "recurrence_id": recurrence.id,
                "follow_recurrence": False,
                "recurrency": True,
                "microsoft_event_id": exception_id,
            }

            occ_vals.update(self._extract_teams_data(ms_exception))

            if calendar:
                occ_vals["microsoft_calendar_id"] = calendar.id

            try:
                occ = Event.create(occ_vals)
                _logger.info(f"Created new occurrence {occ.id}")
            except Exception as create_error:
                _logger.error(f"Failed to create occurrence: {create_error}")
                return

        if not occ:
            _logger.warning(
                f"Could not find or create occurrence for exception {exception_id}"
            )
            return

        if bool(ms_exception.get('isCancelled')):
            occ.unlink()
            return
        # 1) Detach
        occ.write(
            {"recurrence_id": False, "recurrency": True, "follow_recurrence": False}
        )

        # 2) Apply modified fields
        new_vals = {
            'name': ms_exception.get('subject') or occ.name,
            'start': start_dt or occ.start,
            'stop': (self._parse_ms_datetime(ms_exception.get('end'))
                     or (start_dt + (occ.stop - occ.start)) if start_dt else occ.stop),
            'location': (ms_exception.get('location') or {}).get('displayName', '') or occ.location,
            'description': ms_exception.get('bodyPreview') or occ.description,
            'microsoft_event_id': ms_exception.get('id') or occ.microsoft_event_id,
            'microsoft_web_link': ms_exception.get('webLink', '') or occ.microsoft_web_link,
        }

        new_vals.update(self._extract_teams_data(ms_exception))
        if calendar:
            new_vals['microsoft_calendar_id'] = calendar.id
        occ.write(new_vals)

    # ------------------------------------------------------------------ #
    # RRULE builder (Microsoft Graph → iCalendar RRULE)
    # ------------------------------------------------------------------ #
    def _ms_to_rrule(
        self,
        ms_recurrence: dict,
        start_dt: datetime,
        event_tz: str,
        clamp_until: datetime = None,
    ) -> str:
        """Sinh chuỗi RRULE chuẩn iCalendar. Ví dụ:
        RRULE:FREQ=WEEKLY;INTERVAL=1;BYDAY=MO,WE;COUNT=10;WKST=MO
        """
        if not ms_recurrence:
            # Fallback an toàn: 1 lần (Odoo vẫn expand = 1)
            return 'RRULE:FREQ=DAILY;COUNT=1'

        pattern = (ms_recurrence.get('pattern') or {})
        range_ = (ms_recurrence.get('range') or {})

        # FREQ
        ptype = (pattern.get('type') or '').lower()
        if ptype == 'daily':
            freq = 'DAILY'
        elif ptype == 'weekly':
            freq = 'WEEKLY'
        elif ptype in ('absolutemonthly', 'relativemonthly'):
            freq = 'MONTHLY'
        elif ptype in ('absoluteyearly', 'relativeyearly'):
            freq = 'YEARLY'
        else:
            freq = 'DAILY'

        parts = [f'FREQ={freq}']
        interval = int(pattern.get('interval') or 1)
        parts.append(f'INTERVAL={interval}')

        # WEEKLY → BYDAY
        if freq == 'WEEKLY':
            dows = [DOW_MAP_MS_TO_ICAL.get((d or '').lower()) for d in (pattern.get('daysOfWeek') or [])]
            dows = [d for d in dows if d]
            if dows:
                parts.append('BYDAY=' + ','.join(dows))

        # Absolute monthly / yearly
        if ptype in ('absolutemonthly', 'absoluteyearly') and pattern.get('dayOfMonth'):
            parts.append(f'BYMONTHDAY={int(pattern["dayOfMonth"]) }')
        if ptype == 'absoluteyearly' and pattern.get('month') is not None:
            parts.append(f'BYMONTH={int(pattern["month"]) }')

        # Relative monthly / yearly → BYDAY + BYSETPOS
        if ptype in ('relativemonthly', 'relativeyearly'):
            dows = (pattern.get('daysOfWeek') or [])
            ical_dow = DOW_MAP_MS_TO_ICAL.get((dows[0] or '').lower(), 'MO') if dows else 'MO'
            bysetpos = INDEX_TO_BYSETPOS.get((pattern.get('index') or '').lower(), 1)
            parts.append('BYDAY=' + ical_dow)
            parts.append(f'BYSETPOS={bysetpos}')
            if ptype == 'relativeyearly' and pattern.get('month') is not None:
                parts.append(f'BYMONTH={int(pattern["month"]) }')

        # Range → COUNT / UNTIL
        rtype = (range_.get('type') or '').lower()
        if rtype == 'numbered' and range_.get('numberOfOccurrences'):
            parts.append(f'COUNT={int(range_["numberOfOccurrences"]) }')
        elif rtype == 'enddate' and range_.get('endDate'):
            until = self._compose_until(range_['endDate'], start_dt)
            if until:
                parts.append('UNTIL=' + until)
        # else: open-ended; Odoo sẽ giới hạn expand nội bộ (ví dụ 720)

        # Tuỳ chọn: week start
        wkst_ms = (pattern.get('firstDayOfWeek') or '').lower()
        if wkst_ms in DOW_MAP_MS_TO_ICAL:
            parts.append('WKST=' + DOW_MAP_MS_TO_ICAL[wkst_ms])

        rrule = "RRULE:" + ";".join(parts)
        if clamp_until:
            # parse rrule đơn giản bằng string ops:
            body = rrule.split("RRULE:", 1)[-1]
            parts = dict(p.split("=") for p in body.split(";") if "=" in p)

            def to_until(dt: datetime, ref: datetime):
                # Giữ giờ/phút/giây từ start_dt để khớp iCal
                return self._compose_until(dt.date().isoformat(), ref)

            new_until = to_until(clamp_until, start_dt)
            if "UNTIL" in parts:
                # Lấy min giữa UNTIL gốc và clamp_until (so sánh chuỗi yyyymmddThhmmssZ an toàn theo thứ tự)
                parts["UNTIL"] = min(parts["UNTIL"], new_until)
            else:
                parts["UNTIL"] = new_until

            rrule = "RRULE:" + ";".join([f"{k}={v}" for k, v in parts.items()])
        return rrule

    # ------------------------------------------------------------------ #
    # Utils
    # ------------------------------------------------------------------ #
    def _parse_ms_original_start(self, ms_exception: dict):
        """Parse originalStart from exception data"""
        original = ms_exception.get('originalStartTime') or ms_exception.get('originalStart')
        if not original:
            return None

        return self._parse_ms_datetime(original)

    def _parse_ms_datetime(self, dt):
        """Nhận dict {'dateTime': '...','timeZone': '...'} hoặc str ISO.
        Trả datetime.fromisoformat (ưu tiên giữ offset); nếu thiếu, assume UTC.
        """
        if not dt:
            return None
        if isinstance(dt, dict):
            s = (dt.get('dateTime') or '').strip()
        else:
            s = str(dt).strip()
        if not s:
            return None
        s = self._fix_iso_microseconds(s)
        s = s.replace('Z', '+00:00')  # chuẩn hoá Z → +00:00
        try:
            return datetime.fromisoformat(s)
        except Exception:
            _logger.debug('Failed to parse datetime: %s', s)
            try:
                return datetime.fromisoformat(s.split('.')[0] + '+00:00')
            except Exception:
                return None

    def _fix_iso_microseconds(self, s: str) -> str:
        """Cắt microseconds về tối đa 6 chữ số để fromisoformat chấp nhận."""
        return re.sub(r"(\.\d{6})\d+", r"\1", s)

    def _compose_until(self, end_date_str: str, start_dt: datetime) -> str:
        """Tạo UNTIL theo chuẩn iCal: YYYYMMDDThhmmssZ.
        Chọn giờ từ start_dt nếu có; nếu không dùng 23:59:59.
        """
        try:
            y, m, d = [int(x) for x in end_date_str.split('-')]
        except Exception:
            return None
        hh = start_dt.hour if start_dt else 23
        mm = start_dt.minute if start_dt else 59
        ss = start_dt.second if start_dt else 59
        return f"{y:04d}{m:02d}{d:02d}T{hh:02d}{mm:02d}{ss:02d}Z"

    def _map_occurrences_to_instances(self, recurrence, ms_instances):
        """Map occurrences từ Odoo với instances từ Microsoft API"""
        if not recurrence or not ms_instances:
            return

        Event = self.env['calendar.event']
        occurrences = Event.search([('recurrence_id', '=', recurrence.id)])

        # Map bằng start time
        occ_by_start = {}
        for occ in occurrences:
            start_key = occ.start.strftime('%Y-%m-%dT%H:%M:%S')
            occ_by_start[start_key] = occ

        # Gán ID
        for instance in ms_instances:
            start_dt = self._parse_ms_datetime(instance.get('start'))
            ms_id = instance.get('id')
            if not start_dt or not ms_id:
                continue

            start_key = start_dt.strftime('%Y-%m-%dT%H:%M:%S')
            occurrence = occ_by_start.get(start_key)

            if occurrence:
                update_vals = {
                        "microsoft_event_id": ms_id,
                    }
                update_vals.update(self._extract_teams_data(instance))
                occurrence.write(update_vals)

    def _extract_teams_data(self, event_data: dict) -> dict:
        """Extract Microsoft Teams data from event data"""
        teams_vals = {}

        if (event_data.get('isOnlineMeeting') and 
            event_data.get('onlineMeetingProvider') == 'teamsForBusiness'):

            online_meeting = event_data.get('onlineMeeting') or {}
            join_url = online_meeting.get('joinUrl')

            if join_url:
                teams_vals.update({
                    'teams_join_url': join_url,
                    'is_teams_meeting': True,
                    'teams_meeting_id': event_data.get('id'),
                    'teams_last_sync': fields.Datetime.now(),
                })
        else:
            # Clear Teams data if no Teams meeting
            teams_vals.update({
                'teams_join_url': False,
                'is_teams_meeting': False,
                'teams_meeting_id': False,
            })

        # Organizer email
        org = event_data.get("organizer") or {}
        org_email = (org.get("emailAddress") or {}).get("address")
        if org_email:
            teams_vals["teams_organizer_email"] = org_email

        return teams_vals

    def _parse_original_start_from_occurrence_id(self, ms_exception: dict) -> datetime:
        """Extract original start time from occurrenceId field"""
        occurrence_id = ms_exception.get('occurrenceId', '')

        if not occurrence_id:
            return None

        # occurrenceId format: "OID.{masterId}.{date}"
        # Example: "OID.AAMkA...AAA=.2025-09-15"
        try:
            parts = occurrence_id.split('.')
            if len(parts) >= 2:
                date_part = parts[-1]  # Last part should be date

                # Parse date (format: YYYY-MM-DD)
                if len(date_part) == 10 and date_part.count('-') == 2:
                    year, month, day = date_part.split('-')

                    # Use original timezone if available
                    original_tz = ms_exception.get('originalStartTimeZone', 'UTC')

                    # Assume same time as base event (we'll get this from base_event)
                    # For now, use common business hours start time
                    original_date = datetime(int(year), int(month), int(day))

                    # Convert to UTC (simplified - in real world should handle timezone properly)
                    return original_date.replace(tzinfo=timezone.utc)

        except Exception as e:
            _logger.warning(f"Failed to parse occurrenceId {occurrence_id}: {e}")

        return None

    def _get_original_start_time(self, ms_exception: dict, base_event) -> datetime:
        """Get original start time from exception data using multiple methods"""

        # Method 1: Direct fields (not available in this case)
        original_start = ms_exception.get('originalStartTime') or ms_exception.get('originalStart')
        if original_start:
            return self._parse_ms_datetime(original_start)

        # Method 2: Extract from occurrenceId
        occurrence_original = self._parse_original_start_from_occurrence_id(ms_exception)
        if occurrence_original and base_event:
            # Use same time as base event, but date from occurrenceId
            base_time = base_event.start.time()
            combined_datetime = datetime.combine(occurrence_original.date(), base_time)
            return combined_datetime.replace(tzinfo=base_event.start.tzinfo)

        # Method 3: Fallback - assume it's close to current start
        current_start = self._parse_ms_datetime(ms_exception.get('start'))
        if current_start:
            return current_start

        return None
