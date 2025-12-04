# Microsoft Planner Sync Module

## 📋 Tổng quan

Module Microsoft Planner Sync cung cấp khả năng đồng bộ hóa hai chiều hoàn toàn giữa Microsoft Planner và Odoo. Module này cho phép quản lý tasks, projects, buckets (stages), và groups một cách hiệu quả thông qua việc tích hợp sâu với Microsoft Planner API.

## 🚀 Tính năng chính

### 🔄 Đồng bộ hóa hai chiều
- **Planner → Odoo**: Tự động đồng bộ tasks, plans, buckets từ Microsoft Planner sang Odoo
- **Odoo → Planner**: Đồng bộ tasks từ Odoo sang Microsoft Planner
- **Bidirectional**: Đồng bộ hai chiều hoàn toàn với conflict resolution

### 📋 Quản lý Tasks (100% Complete)
- ✅ **Basic Task Info**: Title, description, due dates, priority, progress
- ✅ **Assignment**: User mapping giữa Microsoft và Odoo users
- ✅ **Status Tracking**: Progress percentage, completion status
- ✅ **Categories**: Bucket mapping và stage management
- ✅ **Checklist**: Danh sách công việc con với trạng thái hoàn thành
- ✅ **References**: Liên kết và tài liệu tham khảo
- ✅ **Attachments**: Tệp đính kèm với thông tin chi tiết
- ✅ **Conversation Thread**: Microsoft Teams integration
- ✅ **Preview Type**: Cấu hình hiển thị task preview

### 📊 Quản lý Plans/Projects
- ✅ **Plan Sync**: Đồng bộ Microsoft Planner plans với Odoo projects
- ✅ **Auto Project Creation**: Tự động tạo projects cho plans mới
- ✅ **Plan Mapping**: Quản lý mapping giữa plans và projects
- ✅ **Group Integration**: Đồng bộ plans theo Microsoft 365 Groups
- ✅ **Plan Details**: Description, categories, owner information
- ✅ **Statistics**: Task count, completion rates, bucket count

### 🗂️ Quản lý Buckets (Stages)
- ✅ **Dedicated Model**: `microsoft.planner.bucket` để quản lý buckets
- ✅ **Auto Sync**: Buckets từ Microsoft Planner sang Odoo stages
- ✅ **Smart Mapping**: Bucket → Project Stage với order hint
- ✅ **UI Management**: Tree/Form views cho bucket management
- ✅ **Sync Actions**: Sync individual buckets hoặc tất cả buckets của plan
- ✅ **Statistics**: Task count, completed tasks per bucket
- ✅ **Stage Creation**: Tự động tạo Odoo stages từ buckets

### 👥 Quản lý Microsoft 365 Groups
- ✅ **Dedicated Model**: `microsoft.planner.group` để quản lý groups
- ✅ **Group Sync**: Từ Microsoft 365 với filter theo Team groups
- ✅ **Group Details**: Display name, email, type, visibility
- ✅ **Member Management**: Get group members và owners
- ✅ **Plan Association**: Link plans với groups
- ✅ **UI Management**: Tree/Form views cho group management
- ✅ **Statistics**: Plan count, member count

### 👤 Quản lý Users
- ✅ **User Mapping**: Mapping users giữa Microsoft và Odoo
- ✅ **Auto User Creation**: Tự động tạo Odoo users cho Microsoft users
- ✅ **Profile Sync**: Đồng bộ thông tin profile
- ✅ **Configurable Sync**: Enable/disable sync cho từng user
- ✅ **Sync Preferences**: Configurable sync options per user

### 📈 Monitoring và Logging
- ✅ **Sync Logs**: Theo dõi lịch sử đồng bộ chi tiết
- ✅ **Error Reporting**: Báo cáo lỗi và thống kê
- ✅ **Performance Tracking**: Duration, success rates
- ✅ **Retry Mechanism**: Retry failed syncs
- ✅ **Log Export**: Export logs to CSV

## 🛠️ Cài đặt

### 1. Yêu cầu hệ thống
- **Odoo**: 17.0+
- **Dependencies**: 
  - `microsoft_office_base` (base module)
  - `project`, `hr`, `mail`
- **Azure App Registration**: Với Microsoft Graph API permissions

### 2. Cài đặt module
```bash
# Copy module vào thư mục addons
cp -r microsoft_planner /path/to/odoo/addons/

# Update addons list trong Odoo
# Cài đặt module "Microsoft Planner Sync"
```

### 3. Cấu hình Azure App Registration
1. Tạo Azure App Registration trong Azure Portal
2. Cấu hình Microsoft Graph API permissions:
   - `Group.ReadWrite.All`
   - `User.Read.All`
   - `Tasks.ReadWrite`
   - `Planner.ReadWrite.All`
3. Tạo Client Secret
4. Ghi lại Client ID, Client Secret, và Tenant ID

## ⚙️ Cấu hình

### 1. Cấu hình Microsoft Client Credentials
1. Vào **Settings** → **Microsoft Office Base** → **Client Credentials**
2. Tạo configuration mới với thông tin Azure App Registration
3. Test connection để đảm bảo hoạt động

### 2. Cấu hình Microsoft Planner
1. Vào **Microsoft Planner** → **Configuration**
2. Tạo configuration mới:
   - Chọn Client Credentials
   - Cấu hình sync direction (bidirectional/odoo_to_planner/planner_to_odoo)
   - Đặt sync interval
   - Chọn default project và user

### 3. User Mapping
1. Vào **Users** → Chọn user
2. Nhập Microsoft User ID và Email
3. Enable Planner sync cho user
4. Cấu hình sync preferences:
   - Sync Checklist
   - Sync References
   - Sync Attachments
   - Sync Comments

## 📱 Sử dụng

### Đồng bộ Plans
1. Vào **Microsoft Planner** → **Plans**
2. Xem danh sách plans đã đồng bộ từ Microsoft
3. Sử dụng **Sync Plan** button để đồng bộ individual plan
4. Sử dụng **Sync Buckets** button để đồng bộ buckets của plan

### Đồng bộ Tasks
1. Vào **Microsoft Planner** → **Tasks**
2. Xem danh sách tasks đã đồng bộ từ Microsoft
3. Sử dụng **Get Details** button để lấy checklist, references, attachments
4. Sử dụng **Sync Task** button để đồng bộ individual task

### Quản lý Buckets
1. Vào **Microsoft Planner** → **Buckets**
2. Xem danh sách buckets (stages) đã đồng bộ
3. Sử dụng **Create Odoo Stage** để tạo stage tương ứng
4. Sử dụng **Sync Bucket** để đồng bộ bucket details

### Quản lý Groups
1. Vào **Microsoft Planner** → **Groups**
2. Xem danh sách Microsoft 365 Groups
3. Sử dụng **Sync Group Plans** để đồng bộ plans của group
4. Sử dụng **Get Members** để lấy danh sách members

### Tạo Tasks từ Odoo
1. Vào **Projects** → Chọn project
2. Tạo task mới
3. Task sẽ tự động đồng bộ sang Microsoft Planner (nếu enabled)

### Monitoring
1. Vào **Microsoft Planner** → **Sync Logs**
2. Xem lịch sử đồng bộ và lỗi
3. Sử dụng **Retry** button để retry failed syncs
4. Export logs để phân tích

## 🏗️ Cấu trúc Module

```
microsoft_planner/
├── __manifest__.py                 # Module manifest
├── __init__.py                     # Module initialization
├── models/                         # Data models
│   ├── __init__.py
│   ├── microsoft_planner_plan.py   # Plan management
│   ├── microsoft_planner_task.py   # Task management (100% complete)
│   ├── microsoft_planner_bucket.py # Bucket management
│   ├── microsoft_planner_group.py  # Group management
│   ├── microsoft_planner_sync_log.py # Sync logging
│   ├── microsoft_user_config.py    # User configuration
│   └── project_task.py             # Odoo task integration
├── views/                          # UI views
│   ├── microsoft_planner_plan_views.xml
│   ├── microsoft_planner_task_views.xml
│   ├── microsoft_planner_bucket_views.xml
│   ├── microsoft_planner_group_views.xml
│   ├── microsoft_planner_sync_log_views.xml
│   ├── microsoft_user_config_views.xml
│   ├── project_task_views.xml
│   └── menu_views.xml
├── controllers/                    # Web controllers (removed - functionality moved to models)
├── data/                          # Data files
│   ├── cron_data.xml              # Cron jobs
│   ├── mail_template_data.xml     # Email templates
│   └── sequence.xml               # Sequences
├── security/                      # Security configuration
│   ├── security.xml               # Security rules
│   └── ir.model.access.csv        # Access rights
└── README.md                      # This file
```

## 🔌 API Endpoints

### Real-time Sync
- **Cron Jobs**: Tự động sync mỗi 30 phút
- **Manual Sync**: Buttons trong UI để sync ngay lập tức
- **Event-driven**: Sync khi tạo/sửa tasks trong Odoo

### Manual Actions
- **Sync Status**: Xem trong User Configurations views
- **Manual Sync**: Sử dụng buttons trong từng model views
- **Export Logs**: Sử dụng "Export Logs" button trong Sync Logs views

## ⏰ Cron Jobs

### Tự động đồng bộ
- **Tên**: Microsoft Planner - Auto Sync
- **Mô tả**: Tự động đồng bộ tasks và plans
- **Interval**: Theo cấu hình (mặc định 30 phút)
- **Model**: `microsoft.user.config`
- **Method**: `_cron_sync_planner_tasks()`

### Cleanup logs
- **Tên**: Microsoft Planner - Cleanup Logs
- **Mô tả**: Xóa logs cũ (30 ngày)
- **Interval**: Hàng ngày
- **Model**: `microsoft.planner.sync.log`
- **Method**: `cleanup_old_logs()`

## 🔧 Models Chi tiết

### MicrosoftPlannerTask (100% Complete)
```python
# Basic fields
planner_id, title, description, plan_id, odoo_task_id

# Dates
due_date, start_date, completed_date

# Assignment
assigned_to, assigned_to_name, odoo_user_id

# Progress & Priority
percent_complete, priority

# Categories
category_id, category_name

# Task Details (NEW - 100% Complete)
checklist, references, attachments, conversation_thread_id, preview_type

# Computed Display Fields
checklist_display, references_display, attachments_display

# Sync Information
sync_status, last_sync, sync_error

# Technical
etag, created_date, last_modified_date
```

### MicrosoftPlannerPlan
```python
# Basic fields
planner_id, title, description, project_id

# Owner & Group
owner_id, owner_name, group_id

# Statistics
task_count, completed_task_count, bucket_count

# Configuration
is_active, auto_sync

# Sync Information
sync_status, last_sync, sync_error
```

### MicrosoftPlannerBucket
```python
# Basic fields
planner_id, name, description, plan_id

# Odoo mapping
stage_id, order_hint

# Statistics
task_count, completed_task_count

# Sync Information
sync_status, last_sync, sync_error
```

### MicrosoftPlannerGroup
```python
# Basic fields
group_id, display_name, description, mail

# Group details
group_type, visibility, owner_id, owner_name, member_count

# Statistics
plan_count, total_plans

# Sync Information
sync_status, last_sync, sync_error
```

## 🎯 Tính năng nổi bật

### 1. 📋 Task Details (100% Complete)
- **Checklist**: Danh sách công việc con với trạng thái hoàn thành
- **References**: Liên kết và tài liệu tham khảo
- **Attachments**: Tệp đính kèm với thông tin chi tiết
- **Conversation Thread**: Microsoft Teams integration
- **Preview Type**: Cấu hình hiển thị task preview

### 2. 🔄 Smart Sync
- **User-Controlled**: Enable/disable sync cho từng loại data
- **Configurable**: Sync preferences per user
- **Performance**: Optimized API calls
- **Error Recovery**: Robust error handling

### 3. 🎨 Rich UI
- **Formatted Display**: Beautiful display cho checklist, references, attachments
- **Search Filters**: Advanced filtering options
- **Group By**: Multiple grouping options
- **Statistics**: Real-time statistics

### 4. 📊 Monitoring
- **Comprehensive Logging**: Detailed sync logs
- **Error Tracking**: Error reporting và retry
- **Performance Metrics**: Duration, success rates
- **Export Functionality**: CSV export

## 🚨 Troubleshooting

### Lỗi Authentication
1. Kiểm tra Client Credentials configuration
2. Verify Azure App Registration permissions
3. Test connection trong configuration

### Lỗi Sync
1. Kiểm tra logs trong **Sync Logs**
2. Verify network connectivity
3. Check Microsoft Graph API quotas

### Tasks không đồng bộ
1. Kiểm tra sync direction configuration
2. Verify user mapping
3. Check task permissions

### Performance issues
1. Tăng sync interval
2. Reduce batch size
3. Monitor API usage

## 🔒 Bảo mật

### Permissions
- **User**: Xem tasks, plans, buckets, groups
- **Manager**: Quản lý sync và configuration
- **Admin**: Full access

### Data Protection
- Encrypt sensitive data
- Log access activities
- Secure API endpoints

## ⚡ Performance

### Optimization
- Batch processing cho large datasets
- Caching cho API responses
- Optimized cron job processing
- Unified methods để giảm code duplication

### Monitoring
- Track API usage
- Monitor sync performance
- Alert on failures

## 📚 Hỗ trợ

### Documentation
- User guide: Available in Odoo interface
- Troubleshooting guide: `/microsoft_planner/troubleshooting`

### Support
- Email: support@yourcompany.com
- Phone: +84 xxx xxx xxx
- Online chat: Available 24/7

## 📝 Changelog

### Version 17.0.1.0.0
- ✅ **Phát hành ban đầu**
- ✅ **Đồng bộ hai chiều** Planner ↔ Odoo
- ✅ **User mapping** và management
- ✅ **Sync logging** và monitoring
- ✅ **Real-time sync** với cron jobs và manual triggers
- ✅ **Bucket management** (stages)
- ✅ **Group management** (Microsoft 365 Groups)
- ✅ **Task details** (100% complete):
  - Checklist với trạng thái hoàn thành
  - References và links
  - Attachments với file info
  - Conversation thread integration
  - Preview type configuration
- ✅ **Rich UI** với formatted display
- ✅ **Advanced search** và filtering
- ✅ **User-controlled sync** preferences
- ✅ **Performance optimization**

## 📄 License

LGPL-3 - Xem file LICENSE để biết thêm chi tiết.

---

**Module Microsoft Planner Sync - Đồng bộ hoàn hảo giữa Microsoft Planner và Odoo!** 🎉

*Phát triển bởi: Your Company*  
*Version: 17.0.1.0.0*  
*Last Updated: $(date)*
