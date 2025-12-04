# Microsoft Calendar Team

Module tích hợp Microsoft Teams với Calendar trong Odoo 17, cho phép tạo và quản lý Teams meetings từ calendar events.

## Tính năng chính

### 🎯 **Tích hợp Microsoft Teams**
- Tạo Teams meetings từ calendar events
- Đồng bộ hai chiều giữa Odoo calendar và Microsoft Teams
- Quản lý Teams meetings (tạo, cập nhật, xóa)

### 📅 **Quản lý Calendar Events**
- Mở rộng calendar events với thông tin Teams
- Tự động tạo Teams meetings khi tạo calendar events
- Theo dõi trạng thái đồng bộ Teams

### 🔗 **Tích hợp Calendar-Teams**
- Liên kết Microsoft Calendar với Microsoft Teams
- Cấu hình đồng bộ tự động
- Quản lý quyền truy cập và thành viên

### ⚙️ **Tự động hóa**
- Cron jobs đồng bộ định kỳ
- Tự động tạo/cập nhật Teams meetings
- Xử lý lỗi và thông báo

## Cài đặt

### Yêu cầu hệ thống
- Odoo 17.0+
- Module `microsoft_calendar` và `microsoft_calendar_extended`
- Microsoft Graph API credentials
- Python package: `requests`

### Cài đặt module
1. Copy module vào thư mục `extra-addons`
2. Cập nhật danh sách addons trong Odoo
3. Cài đặt module "Microsoft Calendar Team"
4. Cấu hình Microsoft Graph API credentials

## Cấu hình

### 1. Microsoft Graph API Setup
1. Tạo Azure App Registration
2. Cấu hình permissions:
   - `Calendars.ReadWrite`
   - `Team.ReadBasic.All`
   - `User.Read`
3. Lưu Client ID và Client Secret

### 2. User Authentication
1. Mỗi user cần xác thực với Microsoft
2. Token được lưu trữ an toàn
3. Tự động refresh token khi cần

## Sử dụng

### Quản lý Microsoft Teams
- **Teams**: Quản lý danh sách Teams
- **Sync Teams**: Đồng bộ Teams từ Microsoft Graph API
- **View Events**: Xem events trong Teams

### Quản lý Calendar Events
- **Create Teams Meeting**: Tạo Teams meeting từ calendar event
- **Update Teams Meeting**: Cập nhật Teams meeting
- **Delete Teams Meeting**: Xóa Teams meeting

### Tích hợp Calendar-Teams
- **Integrations**: Quản lý liên kết Calendar-Teams
- **Auto Sync**: Cấu hình đồng bộ tự động
- **Statistics**: Thống kê đồng bộ

### Quick Actions
- **Create Teams Meeting**: Wizard tạo nhanh Teams meeting
- **Bulk Operations**: Thao tác hàng loạt

## Models

### Microsoft Teams (`microsoft.teams`)
- Quản lý thông tin Teams từ Microsoft Graph API
- Liên kết với calendar và events
- Theo dõi trạng thái đồng bộ

### Calendar Event (`calendar.event`)
- Mở rộng với thông tin Teams
- Quản lý Teams meetings
- Trạng thái đồng bộ Teams

### Microsoft Calendar Team (`microsoft.calendar.team`)
- Liên kết Calendar với Teams
- Cấu hình đồng bộ
- Thống kê tích hợp

## API Integration

### Microsoft Graph API Endpoints
- `GET /me/joinedTeams` - Lấy danh sách Teams
- `POST /me/events` - Tạo Teams meeting
- `PATCH /me/events/{id}` - Cập nhật Teams meeting
- `DELETE /me/events/{id}` - Xóa Teams meeting

### Teams Meeting Properties
- `subject` - Tên meeting
- `startDateTime` - Thời gian bắt đầu
- `endDateTime` - Thời gian kết thúc
- `isOnlineMeeting` - Online meeting flag
- `onlineMeetingProvider` - Teams provider
- `attendees` - Danh sách tham dự

## Security

### Quyền truy cập
- **Teams User**: Quản lý Teams của mình
- **Teams Manager**: Quản lý tất cả Teams
- **Record Rules**: Kiểm soát quyền truy cập dữ liệu

### Bảo mật
- Token được mã hóa và lưu trữ an toàn
- Kiểm tra quyền trước mỗi thao tác
- Log các thao tác quan trọng

## Cron Jobs

### Sync Microsoft Teams
- **Tần suất**: 30 phút
- **Chức năng**: Đồng bộ Teams từ Microsoft Graph API

### Sync Calendar Team Integrations
- **Tần suất**: 15 phút
- **Chức năng**: Đồng bộ integrations và Teams meetings

## Troubleshooting

### Lỗi thường gặp

**1. Token hết hạn**
- **Triệu chứng**: "Token expired"
- **Giải pháp**: Xác thực lại với Microsoft

**2. Không có quyền Teams**
- **Triệu chứng**: "Permission denied"
- **Giải pháp**: Kiểm tra Microsoft Graph API permissions

**3. Đồng bộ thất bại**
- **Triệu chứng**: Sync status = "Error"
- **Giải pháp**: Kiểm tra cấu hình và kết nối

### Debug
- Kiểm tra **Sync Status** trong records
- Xem **Sync Error** để biết lỗi cụ thể
- Kiểm tra Odoo logs

## Development

### Mở rộng tính năng
1. Thêm fields mới vào models
2. Cập nhật views và logic
3. Thêm security rules nếu cần

### Testing
- Test với Microsoft 365 Developer account
- Kiểm tra OAuth2 flow
- Verify Teams meeting creation

## License

LGPL-3

## Support

- Odoo Community Forums
- GitHub Issues
- Documentation: [Link to docs]

---

*Module version: 17.0.1.0.0*
*Last updated: [Current Date]*
