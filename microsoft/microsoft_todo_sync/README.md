# Microsoft Todo Sync - Odoo Module

## 📋 Tổng quan

Microsoft Todo Sync là module Odoo cho phép đồng bộ hóa danh sách công việc và task giữa Odoo và Microsoft To Do thông qua Microsoft Graph API. Module cung cấp khả năng đồng bộ hai chiều với các tính năng quản lý todo list và task thông minh.

## 🚀 Tính năng chính

- **Đồng bộ hai chiều**: Pull/Push todo list và task giữa Odoo và Microsoft To Do
- **Delta Sync**: Chỉ đồng bộ những thay đổi để tối ưu hiệu suất
- **Cron Job tự động**: Đồng bộ theo lịch trình có thể cấu hình
- **Quản lý theo người dùng**: Chỉ đồng bộ cho những user được chọn
- **Quản lý Todo List**: Tạo, cập nhật, xóa danh sách công việc
- **Quản lý Task**: Tạo, cập nhật, xóa task trong danh sách
- **Theo dõi trạng thái**: Hiển thị trạng thái đồng bộ và thống kê chi tiết

## 📊 Bảng So Sánh Tính Năng Microsoft Graph API

### 📘 Các chức năng chính của Todo Task List

| Chức năng | Endpoint | Mô tả | Trạng thái | Ghi chú |
|-----------|----------|-------|------------|---------|
| 📁 **Lấy danh sách các task list** | `GET /users/{user-id}/todo/lists` | Truy xuất tất cả danh sách công việc của người dùng | ✅ **Có** | Được sử dụng trong `_list_ms_todos()` |
| 📄 **Lấy chi tiết một task list** | `GET /users/{user-id}/todo/lists/{list-id}` | Trả về thông tin chi tiết của một danh sách | ❌ **Không có** | Chưa implement |
| ➕ **Tạo task list mới** | `POST /users/{user-id}/todo/lists` | Tạo một danh sách công việc mới | ❌ **Không có** | Chưa implement |
| ✏️ **Cập nhật task list** | `PATCH /users/{user-id}/todo/lists/{list-id}` | Cập nhật tên hoặc mô tả danh sách | ❌ **Không có** | Chưa implement |
| ❌ **Xóa task list** | `DELETE /users/{user-id}/todo/lists/{list-id}` | Xóa một danh sách công việc | ❌ **Không có** | Chưa implement |
| 🔁 **Đồng bộ danh sách (delta)** | `GET /users/{user-id}/todo/lists/delta` | Truy xuất các danh sách đã thêm/sửa/xóa để đồng bộ hiệu quả | ✅ **Có** | Được sử dụng trong `sync_user_todo_list()` |

### 📋 Các chức năng liên quan đến Task trong List

| Chức năng | Endpoint | Mô tả | Trạng thái | Ghi chú |
|-----------|----------|-------|------------|---------|
| 📋 **Lấy danh sách task trong list** | `GET /users/{user-id}/todo/lists/{list-id}/tasks` | Truy xuất tất cả các task trong một danh sách | ✅ **Có** | Được sử dụng trong `_list_ms_tasks()` |
| 📄 **Lấy chi tiết một task** | `GET /users/{user-id}/todo/lists/{list-id}/tasks/{task-id}` | Trả về thông tin chi tiết của một task | ❌ **Không có** | Chưa implement |
| ➕ **Tạo task mới trong list** | `POST /users/{user-id}/todo/lists/{list-id}/tasks` | Tạo một task mới trong danh sách | ✅ **Có** | Được sử dụng trong `sync_task_to_ms()` |
| ✏️ **Cập nhật task** | `PATCH /users/{user-id}/todo/lists/{list-id}/tasks/{task-id}` | Cập nhật nội dung, trạng thái, hạn chót, v.v. | ✅ **Có** | Được sử dụng trong `sync_task_to_ms()` |
| ❌ **Xóa task** | `DELETE /users/{user-id}/todo/lists/{list-id}/tasks/{task-id}` | Xóa một task | ✅ **Có** | Được sử dụng trong `delete_task_in_ms()` |
| 🔁 **Đồng bộ task (delta)** | `GET /users/{user-id}/todo/lists/{list-id}/tasks/delta` | Truy xuất các task đã thêm/sửa/xóa để đồng bộ hiệu quả | ✅ **Có** | Được sử dụng trong `_sync_tasks_in_todo_list()` |

### 🧩 Các chức năng mở rộng

| Chức năng | Endpoint | Mô tả | Trạng thái | Ghi chú |
|-----------|----------|-------|------------|---------|
| 📌 **Checklist item** | `GET /users/{user-id}/todo/lists/{list-id}/tasks/{task-id}/checklistItems` | Truy xuất các mục con trong một task | ❌ **Không có** | Chưa implement |
| 🔗 **Linked resource** | `GET /users/{user-id}/todo/lists/{list-id}/tasks/{task-id}/linkedResources` | Truy xuất liên kết đến nguồn gốc của task (ví dụ: email, Teams) | ❌ **Không có** | Chưa implement |

## 📈 Thống kê Implementation

- **✅ Đã implement**: 6/12 tính năng (50%)
- **❌ Chưa implement**: 6/12 tính năng (50%)

### 🎯 Tính năng đã hoàn thành
1. **Lấy danh sách task list** - Cơ bản cho việc đồng bộ
2. **Lấy danh sách task trong list** - Truy xuất task từ list
3. **Tạo task mới trong list** - Push task từ Odoo lên Microsoft
4. **Cập nhật task** - Đồng bộ thay đổi task
5. **Xóa task** - Xóa đồng bộ task
6. **Delta sync cho task** - Tối ưu hiệu suất đồng bộ task
7. **Delta sync cho list** - Tối ưu hiệu suất đồng bộ list

### 🚧 Tính năng chưa implement
1. **Lấy chi tiết task list** - Có thể cần cho việc xử lý chi tiết
2. **Tạo task list mới** - Tạo danh sách mới từ Odoo
3. **Cập nhật task list** - Cập nhật thông tin danh sách
4. **Xóa task list** - Xóa danh sách đồng bộ
5. **Lấy chi tiết task** - Xử lý chi tiết task
6. **Checklist items** - Quản lý mục con trong task
7. **Linked resources** - Liên kết với email, Teams

## 🛠️ Cài đặt và Cấu hình

### Yêu cầu hệ thống
- Odoo 17.0+
- Module `microsoft_office_base` (phụ thuộc)
- Module `mail` (phụ thuộc)
- Python package: `requests`

### Cài đặt
1. Copy module vào thư mục addons
2. Cập nhật danh sách module: `Apps > Update Apps List`
3. Tìm và cài đặt "Microsoft Todo Sync"

### Cấu hình
1. **Cấu hình Microsoft Office Base** với Client Credentials
2. **Tạo User Configuration** và bật "Sync Todo"
3. **Chọn tần suất đồng bộ** (15 phút đến hàng ngày)
4. **Test đồng bộ** bằng nút "Pull Todo"

## 📋 Cấu trúc Module

```
microsoft_todo_sync/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   ├── microsoft_user_config.py    # Cấu hình user và sync logic
│   ├── microsoft_todo.py           # Model cho todo list
│   ├── microsoft_todo_task.py      # Model cho task
│   ├── microsoft_todo_service.py   # Service cho todo list
│   └── microsoft_todo_task_service.py # Service cho task
├── views/
│   ├── microsoft_user_config_views.xml
│   ├── microsoft_todo_views.xml
│   └── microsoft_todo_task_views.xml
├── data/
│   └── cron_data.xml               # Cron job cho auto sync (đã comment)
└── security/
    └── ir.model.access.csv
```

## 🔧 API Implementation Details

### Đã implement
```python
# Lấy danh sách task list
GET /users/{user-id}/todo/lists
# Sử dụng trong: microsoft_user_config._list_ms_todos()

# Lấy danh sách task trong list
GET /users/{user-id}/todo/lists/{list-id}/tasks
# Sử dụng trong: microsoft_user_config._list_ms_tasks()

# Tạo task mới trong list
POST /users/{user-id}/todo/lists/{list-id}/tasks
# Sử dụng trong: microsoft_todo_task_service.sync_task_to_ms()

# Cập nhật task
PATCH /users/{user-id}/todo/lists/{list-id}/tasks/{task-id}
# Sử dụng trong: microsoft_todo_task_service.sync_task_to_ms()

# Xóa task
DELETE /users/{user-id}/todo/lists/{list-id}/tasks/{task-id}
# Sử dụng trong: microsoft_todo_task_service.delete_task_in_ms()

# Delta sync cho list
GET /users/{user-id}/todo/lists/delta
# Sử dụng trong: microsoft_todo_service.sync_user_todo_list()

# Delta sync cho task
GET /users/{user-id}/todo/lists/{list-id}/tasks/delta
# Sử dụng trong: microsoft_todo_task_service._sync_tasks_in_todo_list()
```

### Chưa implement
```python
# Lấy chi tiết task list
GET /users/{user-id}/todo/lists/{list-id}
# Có thể cần cho việc xử lý chi tiết

# Tạo task list mới
POST /users/{user-id}/todo/lists
# Tạo danh sách mới từ Odoo

# Cập nhật task list
PATCH /users/{user-id}/todo/lists/{list-id}
# Cập nhật thông tin danh sách

# Xóa task list
DELETE /users/{user-id}/todo/lists/{list-id}
# Xóa danh sách đồng bộ

# Lấy chi tiết task
GET /users/{user-id}/todo/lists/{list-id}/tasks/{task-id}
# Xử lý chi tiết task

# Checklist items
GET /users/{user-id}/todo/lists/{list-id}/tasks/{task-id}/checklistItems
# Quản lý mục con trong task

# Linked resources
GET /users/{user-id}/todo/lists/{list-id}/tasks/{task-id}/linkedResources
# Liên kết với email, Teams
```

## 🎯 Roadmap và Cải tiến

### Ưu tiên cao
- [ ] **Tạo task list mới** - Tạo danh sách từ Odoo
- [ ] **Cập nhật task list** - Quản lý thông tin danh sách
- [ ] **Xóa task list** - Xóa danh sách đồng bộ

### Ưu tiên trung bình
- [ ] **Lấy chi tiết task list** - Xử lý chi tiết danh sách
- [ ] **Lấy chi tiết task** - Xử lý chi tiết task
- [ ] **Checklist items** - Quản lý mục con trong task

### Ưu tiên thấp
- [ ] **Linked resources** - Liên kết với email, Teams

## 🐛 Troubleshooting

### Lỗi thường gặp
1. **"Todo pull is not enabled"** - Kiểm tra cấu hình sync_todo
2. **"No Microsoft user identifier configured"** - Cấu hình user identifier
3. **"Delta sync token expired"** - Reset delta sync state
4. **"Todo list not found"** - Kiểm tra cấu hình Microsoft To Do

### Debug
- Kiểm tra log Odoo để xem chi tiết lỗi
- Sử dụng developer tools để kiểm tra API calls
- Xem trạng thái đồng bộ trong User Configuration

## 📝 Thông tin Module

- **Version**: 17.0.1.0.0
- **License**: LGPL-3
- **Dependencies**: microsoft_office_base, mail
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

*Module được phát triển để tích hợp Odoo với Microsoft To Do một cách mượt mà và hiệu quả. Hiện tại đã implement 50% các tính năng Microsoft Graph API cho todo management.*
