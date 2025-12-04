# Microsoft Contact Sync - Odoo Module

## 📋 Tổng quan

Microsoft Contact Sync là module Odoo cho phép đồng bộ hóa danh bạ giữa Odoo và Microsoft Contacts thông qua Microsoft Graph API. Module cung cấp khả năng đồng bộ hai chiều với các tính năng quản lý danh bạ thông minh.

## 🚀 Tính năng chính

- **Đồng bộ hai chiều**: Pull/Push danh bạ giữa Odoo và Microsoft
- **Delta Sync**: Chỉ đồng bộ những thay đổi để tối ưu hiệu suất
- **Cron Job tự động**: Đồng bộ theo lịch trình có thể cấu hình
- **Quản lý theo người dùng**: Chỉ đồng bộ cho những user được chọn
- **Xử lý tên tiếng Việt**: Tự động tách tên họ theo quy tắc Việt Nam
- **Theo dõi trạng thái**: Hiển thị trạng thái đồng bộ và thống kê chi tiết

## 📊 Bảng So Sánh Tính Năng Microsoft Graph API

| Chức năng | Endpoint | Mô tả | Trạng thái | Ghi chú |
|-----------|----------|-------|------------|---------|
| 📋 **Lấy danh sách contact** | `GET /users/{user-id}/contacts` | Truy xuất tất cả các contact trong thư mục mặc định | ✅ **Có** | Được sử dụng trong `_sync_contacts()` |
| 📄 **Lấy chi tiết contact** | `GET /users/{user-id}/contacts/{contact-id}` | Trả về thông tin chi tiết của một contact | ❌ **Không có** | Chưa implement |
| ➕ **Tạo contact mới** | `POST /users/{user-id}/contacts` | Tạo một contact mới trong thư mục mặc định | ✅ **Có** | Được sử dụng trong `_sync_user_contact_to_ms()` |
| ✏️ **Cập nhật contact** | `PATCH /users/{user-id}/contacts/{contact-id}` | Cập nhật thông tin contact | ✅ **Có** | Được sử dụng trong `_process_push_contact()` |
| ❌ **Xóa contact** | `DELETE /users/{user-id}/contacts/{contact-id}` | Xóa một contact | ✅ **Có** | Được sử dụng trong `_delete_contact_to_ms()` |
| 📁 **Lấy danh sách thư mục contact** | `GET /users/{user-id}/contactFolders` | Truy xuất các thư mục chứa contact | ❌ **Không có** | Chưa implement |
| 📋 **Lấy contact trong thư mục cụ thể** | `GET /users/{user-id}/contactFolders/{folder-id}/contacts` | Truy xuất contact trong một thư mục cụ thể | ❌ **Không có** | Chưa implement |
| ➕ **Tạo contact trong thư mục** | `POST /users/{user-id}/contactFolders/{folder-id}/contacts` | Tạo contact trong thư mục cụ thể | ❌ **Không có** | Chưa implement |
| 📷 **Lấy ảnh contact** | `GET /users/{user-id}/contacts/{contact-id}/photo/$value` | Truy xuất ảnh đại diện của contact | ❌ **Không có** | Chưa implement |
| 📌 **Gắn nhãn (category)** | `GET /users/{user-id}/outlook/masterCategories` | Truy xuất danh mục màu gắn vào contact | ❌ **Không có** | Chưa implement |
| 🔁 **Đồng bộ contact (delta)** | `GET /users/{user-id}/contacts/delta` | Truy xuất các contact đã thêm/sửa/xóa để đồng bộ hiệu quả | ✅ **Có** | Được sử dụng trong `_sync_user_contacts()` |

## 📈 Thống kê Implementation

- **✅ Đã implement**: 5/11 tính năng (45.5%)
- **❌ Chưa implement**: 6/11 tính năng (54.5%)

### 🎯 Tính năng đã hoàn thành
1. **Lấy danh sách contact** - Cơ bản cho việc đồng bộ
2. **Tạo contact mới** - Push danh bạ từ Odoo lên Microsoft
3. **Cập nhật contact** - Đồng bộ thay đổi
4. **Xóa contact** - Xóa đồng bộ
5. **Delta sync** - Tối ưu hiệu suất đồng bộ

### 🚧 Tính năng chưa implement
1. **Lấy chi tiết contact** - Có thể cần cho việc xử lý chi tiết
2. **Quản lý thư mục contact** - Tổ chức danh bạ theo thư mục
3. **Lấy ảnh contact** - Hiển thị ảnh đại diện
4. **Gắn nhãn category** - Phân loại danh bạ
5. **Tạo contact trong thư mục cụ thể** - Quản lý thư mục
6. **Lấy contact trong thư mục cụ thể** - Quản lý thư mục

## 🛠️ Cài đặt và Cấu hình

### Yêu cầu hệ thống
- Odoo 17.0+
- Module `microsoft_office_base` (phụ thuộc)
- Module `contacts` (phụ thuộc)
- Python package: `requests`

### Cài đặt
1. Copy module vào thư mục addons
2. Cập nhật danh sách module: `Apps > Update Apps List`
3. Tìm và cài đặt "Microsoft Contact Sync"

### Cấu hình
1. **Cấu hình Microsoft Office Base** với Client Credentials
2. **Tạo User Configuration** và bật "Sync Contact"
3. **Chọn tần suất đồng bộ** (15 phút đến hàng ngày)
4. **Test đồng bộ** bằng nút "Pull Contact"

## 📋 Cấu trúc Module

```
microsoft_contact_sync/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   ├── microsoft_user_config.py    # Cấu hình user và sync logic
│   ├── res_partner.py              # Extend partner model
│   └── res_partner_service.py      # Service layer cho API calls
├── views/
│   ├── microsoft_user_config_views.xml
│   └── res_partner_views.xml
├── wizards/
│   ├── __init__.py
│   ├── microsoft_contact_wizard.py
│   └── microsoft_contact_wizard.xml
├── data/
│   └── cron_data.xml               # Cron job cho auto sync
└── security/
    └── ir.model.access.csv
```

## 🔧 API Implementation Details

### Đã implement
```python
# Lấy danh sách contact
GET /users/{user-id}/contacts
# Sử dụng trong: microsoft_user_config._sync_contacts()

# Tạo contact mới
POST /users/{user-id}/contacts
# Sử dụng trong: res_partner_service._sync_user_contact_to_ms()

# Cập nhật contact
PATCH /users/{user-id}/contacts/{contact-id}
# Sử dụng trong: microsoft_user_config._process_push_contact()

# Xóa contact
DELETE /users/{user-id}/contacts/{contact-id}
# Sử dụng trong: res_partner_service._delete_contact_to_ms()

# Delta sync
GET /users/{user-id}/contacts/delta
# Sử dụng trong: res_partner_service._sync_user_contacts()
```

### Chưa implement
```python
# Lấy chi tiết contact
GET /users/{user-id}/contacts/{contact-id}
# Có thể cần cho việc xử lý chi tiết hơn

# Quản lý thư mục
GET /users/{user-id}/contactFolders
GET /users/{user-id}/contactFolders/{folder-id}/contacts
POST /users/{user-id}/contactFolders/{folder-id}/contacts

# Ảnh contact
GET /users/{user-id}/contacts/{contact-id}/photo/$value

# Categories
GET /users/{user-id}/outlook/masterCategories
```

## 🎯 Roadmap và Cải tiến

### Ưu tiên cao
- [ ] **Lấy chi tiết contact** - Cải thiện xử lý dữ liệu
- [ ] **Quản lý thư mục contact** - Tổ chức danh bạ tốt hơn

### Ưu tiên trung bình
- [ ] **Lấy ảnh contact** - Hiển thị ảnh đại diện
- [ ] **Gắn nhãn category** - Phân loại danh bạ

### Ưu tiên thấp
- [ ] **Tạo contact trong thư mục cụ thể** - Quản lý thư mục nâng cao
- [ ] **Lấy contact trong thư mục cụ thể** - Quản lý thư mục nâng cao

## 🐛 Troubleshooting

### Lỗi thường gặp
1. **"Contact pull is not enabled"** - Kiểm tra cấu hình sync_contact
2. **"No Microsoft user identifier configured"** - Cấu hình user identifier
3. **API errors** - Kiểm tra quyền truy cập Microsoft Graph API

### Debug
- Kiểm tra log Odoo để xem chi tiết lỗi
- Sử dụng developer tools để kiểm tra API calls
- Xem trạng thái đồng bộ trong User Configuration

## 📝 Thông tin Module

- **Version**: 17.0.1.0.0
- **License**: LGPL-3
- **Dependencies**: microsoft_office_base, contacts
- **External Dependencies**: requests

## 🤝 Đóng góp

Để đóng góp vào việc phát triển module:
1. Fork repository
2. Tạo feature branch
3. Implement tính năng mới
4. Tạo pull request

## 📞 Hỗ trợ

Để được hỗ trợ, vui lòng:
1. Kiểm tra log lỗi trong Odoo
2. Xem trạng thái đồng bộ trong User Configuration
3. Liên hệ team phát triển với thông tin lỗi chi tiết

---

*Module được phát triển để tích hợp Odoo với Microsoft Contacts một cách mượt mà và hiệu quả. Hiện tại đã implement 45.5% các tính năng Microsoft Graph API cho contact management.*