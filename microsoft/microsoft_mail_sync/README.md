# Microsoft Mail Sync

Module đồng bộ email Microsoft Outlook với Odoo Mail.

## Mô tả

Module Microsoft Mail Sync cung cấp khả năng đồng bộ email giữa Microsoft Outlook và Odoo Mail, bao gồm:

- Đồng bộ email từ Outlook về Odoo
- Push email từ Odoo lên Outlook
- Quản lý trạng thái sync và error handling
- UI/UX với views, wizards, smart buttons
- Cron job tự động sync

## Cài đặt

1. Đảm bảo module `microsoft_office_base` đã được cài đặt
2. Cài đặt module `microsoft_mail_sync`
3. Cấu hình Microsoft Graph API credentials
4. Thiết lập user configurations cho sync

## Tính năng

### ✅ Đã có (3/12 chức năng - 25%)

| Chức năng | Endpoint | Trạng thái | Mô tả |
|-----------|----------|------------|-------|
| 📥 **Lấy danh sách email** | `GET /users/{user-id}/messages` | ✅ **CÓ** | `_sync_emails()` - Lấy 100 email gần nhất |
| 📝 **Tạo email nháp** | `POST /users/{user-id}/messages` | ✅ **CÓ** | `_handle_push_mail_ms()` - POST method |
| ✏️ **Cập nhật email nháp** | `PATCH /users/{user-id}/messages/{message-id}` | ✅ **CÓ** | `_handle_push_mail_ms()` - PATCH method |

### ❌ Chưa có (9/12 chức năng - 75%)

| Chức năng | Endpoint | Trạng thái | Ghi chú |
|-----------|----------|------------|---------|
| 📄 **Lấy chi tiết email** | `GET /users/{user-id}/messages/{message-id}` | ❌ **CHƯA CÓ** | Chưa có function riêng để lấy chi tiết email |
| ✉️ **Gửi email** | `POST /users/{user-id}/sendMail` | ❌ **CHƯA CÓ** | Chưa có function gửi email thực sự |
| ❌ **Xóa email** | `DELETE /users/{user-id}/messages/{message-id}` | ❌ **CHƯA CÓ** | Chưa có function xóa email |
| 📁 **Lấy danh sách thư mục email** | `GET /users/{user-id}/mailFolders` | ❌ **CHƯA CÓ** | Chưa có quản lý thư mục email |
| 📁 **Lấy email trong thư mục cụ thể** | `GET /users/{user-id}/mailFolders/{folder-id}/messages` | ❌ **CHƯA CÓ** | Chưa có quản lý thư mục email |
| 📁 **Tạo thư mục mới** | `POST /users/{user-id}/mailFolders` | ❌ **CHƯA CÓ** | Chưa có quản lý thư mục email |
| 📁 **Di chuyển email** | `POST /users/{user-id}/messages/{message-id}/move` | ❌ **CHƯA CÓ** | Chưa có quản lý thư mục email |
| 📁 **Sao chép email** | `POST /users/{user-id}/messages/{message-id}/copy` | ❌ **CHƯA CÓ** | Chưa có quản lý thư mục email |
| 📌 **Gắn cờ email** | `PATCH /users/{user-id}/messages/{message-id}` với flag | ❌ **CHƯA CÓ** | Chưa có quản lý flag |
| 🗂 **Gắn nhãn (category)** | `PATCH /users/{user-id}/messages/{message-id}` với categories | ❌ **CHƯA CÓ** | Chưa có quản lý category |
| 🔁 **Đồng bộ email (delta)** | `GET /users/{user-id}/messages/delta` | ❌ **CHƯA CÓ** | Chưa có delta sync |

## Tính năng đặc biệt

### 📊 Sync Statistics
- **Fields**: `total_emails`, `synced_emails`, `failed_emails`
- **Function**: Tự động cập nhật thống kê sau mỗi lần sync
- **UI**: Smart buttons hiển thị số lượng emails

### 🔄 Auto Sync
- **Cron Job**: `ir_cron_sync_mail_configurations`
- **Frequency**: Mỗi 15 phút
- **Function**: `sync_all_mail_configurations()`
- **Note**: Hiện tại đang hoạt động

### 🎯 Push Wizard
- **Wizard**: `MicrosoftMailWizard`
- **Features**:
  - Chọn emails để push
  - Filter theo sync type (all, unread, important, date range)
  - Batch push với error handling

### 📧 Email Mapping
- **Function**: `_map_to_mail_ms()`
- **Features**:
  - Map Odoo mail fields sang Microsoft format
  - Hỗ trợ HTML content
  - Recipients mapping

## Cấu trúc Module

```
microsoft_mail_sync/
├── models/
│   ├── microsoft_user_config.py          # Cấu hình user sync
│   └── mail_message.py                   # Extend mail.message
├── wizards/
│   └── microsoft_mail_wizard.py          # Wizard push emails
├── views/
│   ├── microsoft_user_config_views.xml   # Views cho user config
│   └── mail_message_views.xml            # Views cho mail messages
├── security/
│   └── ir.model.access.csv              # Quyền truy cập
└── data/
    └── cron_data.xml                    # Cron job (đang hoạt động)
```

## Sử dụng

### 1. Cấu hình User Sync
1. Vào **Microsoft Office Base > User Configurations**
2. Tạo hoặc chỉnh sửa user configuration
3. Bật **Sync Mail**
4. Thiết lập **Mail Sync Frequency** (15 phút, 30 phút, 1 giờ, v.v.)

### 2. Sync từ Outlook về Odoo
1. Trong user configuration, click **Pull Mail**
2. Module sẽ tự động:
   - Lấy 100 email gần nhất từ Outlook
   - Tạo/update mail messages trong Odoo
   - Cập nhật sync statistics
   - Xử lý lỗi và ghi log

### 3. Push Emails lên Outlook
1. Click **Push Mail** trong user configuration
2. Chọn sync type:
   - **Sync All Available Emails**: Tất cả emails
   - **Sync Only Unread Emails**: Chỉ emails chưa đọc
   - **Sync Only Important Emails**: Chỉ emails quan trọng
   - **Sync All Emails In Time Range**: Theo khoảng thời gian
3. Chọn emails muốn push
4. Click **Push Selected Emails**

### 4. Xem Emails đã Sync
- **Smart Button "Emails"**: Xem tất cả emails của user
- **Mail Message Views**: Xem emails với Microsoft fields
- **Filters**: Microsoft Synced, Not Synced, Sync Error

## Lưu ý

### ⚠️ Hạn chế hiện tại
- **Chỉ sync 100 email gần nhất**: Không có pagination
- **Thiếu quản lý thư mục**: Không có Inbox, Sent, Drafts, etc.
- **Thiếu gửi email thực sự**: Chỉ tạo draft, không gửi
- **Thiếu delta sync**: Không có incremental sync
- **Thiếu quản lý flag/category**: Không có tính năng nâng cao

### 🔧 Cần cải thiện
1. **Thêm quản lý thư mục email**:
   - Lấy danh sách folders
   - Sync theo folder cụ thể
   - Tạo/move/copy emails giữa folders
2. **Thêm gửi email thực sự**:
   - Function gửi email
   - Template support
3. **Thêm delta sync**:
   - Incremental sync
   - Chỉ sync thay đổi
4. **Thêm quản lý nâng cao**:
   - Flag emails
   - Categories
   - Delete emails
5. **Cải thiện pagination**:
   - Sync nhiều hơn 100 emails
   - Skip token support

## Dependencies

- `microsoft_office_base`: Module base cho Microsoft integration
- `mail`: Odoo mail module
- `requests`: Python library cho HTTP requests

## License

LGPL-3

## Version

17.0.1.0.0

## Tác giả

Microsoft Office Integration Team

## Roadmap

### Phase 1: Core Features (Hiện tại)
- ✅ Basic email sync (pull/push)
- ✅ Auto sync với cron job
- ✅ UI/UX cơ bản

### Phase 2: Folder Management
- 📁 Mail folder management
- 📁 Folder-specific sync
- 📁 Move/copy emails

### Phase 3: Advanced Features
- ✉️ Send emails
- 🔁 Delta sync
- 📌 Flag/category management
- ❌ Delete emails

### Phase 4: Performance & UX
- 📄 Pagination support
- 🎯 Advanced filtering
- 📊 Better statistics
- 🔧 Error recovery
