# Microsoft Calendar Sync

Module đồng bộ lịch Microsoft Outlook với Odoo Calendar.

## Mô tả

Module Microsoft Calendar Sync cung cấp khả năng đồng bộ hai chiều giữa Microsoft Outlook và Odoo Calendar, bao gồm:

- Đồng bộ calendars và events từ Outlook về Odoo
- Push events từ Odoo lên Outlook
- Hỗ trợ delta sync (chỉ sync thay đổi)
- Xử lý recurrence events và exceptions
- Tích hợp Microsoft Teams meetings
- UI/UX đầy đủ với views, wizards, smart buttons

## Cài đặt

1. Đảm bảo module `microsoft_office_base` đã được cài đặt
2. Cài đặt module `microsoft_calendar_sync`
3. Cấu hình Microsoft Graph API credentials
4. Thiết lập user configurations cho sync

## Tính năng

### ✅ Đã có (4/12 chức năng - 33%)

| Chức năng | Endpoint | Trạng thái | Mô tả |
|-----------|----------|------------|-------|
| 📁 **Lấy danh sách lịch** | `GET /users/{user-id}/calendars` | ✅ **CÓ** | `_sync_calendars()` - Lấy tất cả calendars |
| 📋 **Lấy danh sách sự kiện trong lịch** | `GET /users/{user-id}/calendar/events` | ✅ **CÓ** | `_sync_events()` - Lấy events với calendarView/delta |
| 📅 **Tạo sự kiện mới** | `POST /users/{user-id}/events` | ✅ **CÓ** | `action_push_selected_events()` - POST method |
| ✏️ **Cập nhật sự kiện** | `PATCH /users/{user-id}/events/{event-id}` | ✅ **CÓ** | `action_push_selected_events()` - PATCH method |

### ❌ Chưa có (8/12 chức năng - 67%)

| Chức năng | Endpoint | Trạng thái | Ghi chú |
|-----------|----------|------------|---------|
| 📅 **Lấy lịch mặc định của người dùng** | `GET /users/{user-id}/calendar` | ❌ **CHƯA CÓ** | Chưa có function riêng để lấy default calendar |
| 📄 **Lấy chi tiết một lịch** | `GET /users/{user-id}/calendars/{calendar-id}` | ❌ **CHƯA CÓ** | Chưa có function lấy chi tiết calendar riêng lẻ |
| ❌ **Xóa sự kiện** | `DELETE /users/{user-id}/events/{event-id}` | ❌ **CHƯA CÓ** | Chưa có function xóa event |
| 🚫 **Hủy sự kiện** | `POST /users/{user-id}/events/{event-id}/cancel` | ❌ **CHƯA CÓ** | Chưa có function cancel event |
| ✅ **Chấp nhận sự kiện** | `POST /users/{user-id}/events/{event-id}/accept` | ❌ **CHƯA CÓ** | Chưa có function accept event |
| 🤔 **Chấp nhận tạm thời** | `POST /users/{user-id}/events/{event-id}/tentativelyAccept` | ❌ **CHƯA CÓ** | Chưa có function tentative accept |
| ❌ **Từ chối sự kiện** | `POST /users/{user-id}/events/{event-id}/decline` | ❌ **CHƯA CÓ** | Chưa có function decline event |
| 📆 **Lấy lịch biểu (free/busy)** | `POST /users/{user-id}/calendar/getSchedule` | ❌ **CHƯA CÓ** | Chưa có function get schedule |

## Tính năng đặc biệt

### 🔄 Delta Sync
- **Endpoint**: `GET /users/{user-id}/calendarView/delta`
- **Function**: `_sync_events()` với delta link management
- **Lợi ích**: Chỉ sync thay đổi, không phải full sync, tiết kiệm băng thông

### 🔁 Recurrence Support
- **Service**: `microsoft_calendar_recurrence_service.py`
- **Tính năng**:
  - Xử lý series master events
  - Apply exceptions (detach occurrences)
  - Map occurrences với instances
  - RRULE conversion từ Microsoft format

### 💻 Teams Integration
- **Function**: `_extract_teams_data()`
- **Tính năng**:
  - Teams meeting join URL
  - Online meeting detection
  - Organizer email tracking

### 🧹 Duplicate Cleanup
- **Function**: `_cleanup_duplicate_events()`
- **Lợi ích**: Tự động xóa events trùng lặp sau sync

## Cấu trúc Module

```
microsoft_calendar_sync/
├── models/
│   ├── microsoft_user_config.py          # Cấu hình user sync
│   ├── microsoft_calendar.py             # Model Microsoft Calendar
│   ├── calendar_event.py                 # Extend calendar.event
│   ├── calendar_pull_sync.py             # Pull sync từ Outlook
│   ├── calendar_sync_manager.py          # Quản lý sync operations
│   └── microsoft_calendar_recurrence_service.py  # Xử lý recurrence
├── wizards/
│   └── calendar_event_push_wizard.py     # Wizard push events
├── views/
│   ├── microsoft_user_config_views.xml   # Views cho user config
│   ├── calendar_event_views.xml          # Views cho calendar events
│   └── microsoft_calendar_views.xml      # Views cho Microsoft calendars
├── security/
│   ├── ir.model.access.csv              # Quyền truy cập
│   └── calendar_security.xml            # Security rules
└── data/
    └── cron_data.xml                    # Cron job (hiện tại bị tắt)
```

## Sử dụng

### 1. Cấu hình User Sync
1. Vào **Microsoft Office Base > User Configurations**
2. Tạo hoặc chỉnh sửa user configuration
3. Bật **Sync Calendar**
4. Thiết lập **Sync Frequency** (15 phút, 30 phút, 1 giờ, v.v.)
5. Cấu hình **Sync From** và **Sync To** (khoảng thời gian sync)

### 2. Sync từ Outlook về Odoo
1. Trong user configuration, click **Sync Calendar from Outlook**
2. Module sẽ tự động:
   - Lấy danh sách calendars
   - Sync events trong khoảng thời gian đã chọn
   - Xử lý recurrence và exceptions
   - Cập nhật sync status

### 3. Push Events lên Outlook
1. Click **Sync to Outlook** trong user configuration
2. Chọn events muốn push
3. Click **Push Selected Events**
4. Module sẽ tạo/cập nhật events trên Outlook

### 4. Xem Events đã Sync
- **Smart Button "Events"**: Xem tất cả events của user
- **Smart Button "Calendars"**: Xem Microsoft calendars
- **Calendar Events Menu**: Xem events với filters Microsoft

## Lưu ý

### ⚠️ Hạn chế hiện tại
- **Cron job bị tắt**: Không có auto sync theo lịch
- **Thiếu event management**: Không có delete, cancel, accept/decline
- **Thiếu calendar details**: Không lấy được chi tiết calendar
- **Thiếu schedule checking**: Không check availability

### 🔧 Cần cải thiện
1. **Bật cron job** để auto sync
2. **Thêm event management functions**:
   - Delete event
   - Cancel event
   - Accept/Decline/Tentative accept
3. **Thêm calendar details API**
4. **Thêm schedule checking**
5. **Cải thiện error handling**

## Dependencies

- `microsoft_office_base`: Module base cho Microsoft integration
- `calendar`: Odoo calendar module
- `requests`: Python library cho HTTP requests

## License

LGPL-3

## Version

17.0.1.0.0

## Tác giả

Microsoft Office Integration Team
