# 📅 Hướng dẫn sử dụng Microsoft Calendar Extended

## 🎯 Tổng quan

Module **Microsoft Calendar Extended** mở rộng tính năng tích hợp lịch Microsoft với Odoo, cho phép:
- **Đồng bộ đa lịch** từ Microsoft Graph API
- **Quản lý quyền truy cập** chi tiết cho từng lịch
- **Đồng bộ hai chiều** thời gian thực giữa Odoo và Microsoft
- **Kiểm soát quyền truy cập** dựa trên phân quyền người dùng

---

## 🚀 Bắt đầu sử dụng

### **Bước 1: Cài đặt và cấu hình**

#### **1.1. Cài đặt module**
1. Vào **Apps** → Tìm "Microsoft Calendar Extended"
2. Click **Install** để cài đặt module
3. Đảm bảo module `microsoft_calendar` cơ bản đã được cài đặt

#### **1.2. Cấu hình Microsoft Graph API**
1. Vào **Settings** → **Microsoft Calendar Extended**
2. Cấu hình thông tin Microsoft Graph API:
   - **Client ID**: ID ứng dụng từ Azure Portal
   - **Client Secret**: Secret key của ứng dụng
   - **Tenant ID**: ID tenant Microsoft 365
3. Lưu cấu hình

#### **1.3. Xác thực người dùng**
1. Mỗi người dùng cần xác thực với tài khoản Microsoft
2. Vào **Settings** → **Users & Companies** → **Users**
3. Chọn user → Tab **Microsoft Calendar**
4. Click **Connect to Microsoft** để xác thực

---

## 📋 Hướng dẫn sử dụng chi tiết

### **2.1. Quản lý Lịch Microsoft**

#### **Truy cập danh sách lịch:**
- Vào **Microsoft Calendar Extended** → **Calendars**
- Hoặc tìm kiếm "Microsoft Calendars" trong menu

#### **Đồng bộ lịch từ Microsoft:**
1. Trong danh sách lịch, click **Sync Calendar** (nút xanh)
2. Hệ thống sẽ tự động:
   - Tải tất cả lịch từ Microsoft Graph API
   - Cập nhật thông tin lịch hiện có
   - Tạo lịch mới nếu chưa có
   - Đồng bộ quyền truy cập

#### **Xem thông tin lịch:**
- **Tên lịch**: Tên hiển thị trong Microsoft
- **Chủ sở hữu**: Người tạo lịch
- **Lịch chính**: Lịch mặc định (cho phép đồng bộ hai chiều)
- **Trạng thái đồng bộ**: Pending/Syncing/Success/Error
- **Số lượng sự kiện**: Tổng số sự kiện trong lịch

### **2.2. Quản lý Quyền Truy cập**

#### **Xem quyền hiện tại:**
1. Mở lịch cần xem quyền
2. Chuyển sang tab **Permissions**
3. Xem danh sách người dùng và quyền của họ

#### **Các loại quyền:**
| Quyền | Mô tả | Có thể đọc | Có thể ghi |
|-------|-------|------------|------------|
| **None** | Không có quyền | ❌ | ❌ |
| **Free/Busy Read** | Chỉ xem bận/rảnh | ⚠️ | ❌ |
| **Limited Read** | Đọc giới hạn | ✅ | ❌ |
| **Read** | Đọc đầy đủ | ✅ | ❌ |
| **Write** | Đọc và ghi | ✅ | ✅ |
| **Delegate** | Đại diện (có/không xem private) | ✅ | ✅ |

#### **Thêm quyền mới:**
1. Trong tab **Permissions**, click **Add a line**
2. Chọn **User** (người dùng Odoo)
3. Chọn **Permission Type** phù hợp
4. Lưu thay đổi

#### **Đồng bộ quyền từ Microsoft:**
1. Click **Sync Permissions** (nút xanh)
2. Hệ thống sẽ cập nhật quyền từ Microsoft Graph API
3. Các quyền được đồng bộ sẽ có dấu **(Synced)**

### **2.3. Quản lý Sự kiện**

#### **Xem sự kiện trong lịch:**
1. Mở lịch Microsoft
2. Click **Events** (nút thống kê)
3. Xem danh sách sự kiện trong lịch đó

#### **Tạo sự kiện mới:**
1. Vào **Calendar** → **Events**
2. Click **Create**
3. Chọn **Microsoft Calendar** phù hợp
4. Điền thông tin sự kiện
5. Lưu sự kiện

#### **Đồng bộ sự kiện:**
1. Trong lịch Microsoft, click **Sync Events**
2. Hệ thống sẽ đồng bộ sự kiện từ Microsoft về Odoo

---

## 🔧 Tính năng nâng cao

### **3.1. Đồng bộ tự động**

#### **Cron Jobs:**
- **Microsoft Calendar Sync**: Chạy mỗi 30 phút
- **Permission Sync**: Cập nhật quyền từ Microsoft

#### **Đồng bộ thủ công:**
- **Sync This Calendar**: Đồng bộ lịch cụ thể
- **Sync Permissions**: Đồng bộ quyền truy cập
- **Sync Events**: Đồng bộ sự kiện

### **3.2. Kiểm soát quyền truy cập**

#### **Quy tắc kiểm soát:**
- **Chủ sở hữu**: Có toàn quyền trên lịch
- **Write permission**: Có thể tạo, sửa, xóa sự kiện
- **Read permission**: Chỉ có thể xem sự kiện
- **No permission**: Không thể truy cập

#### **Kiểm tra quyền:**
```python
# Kiểm tra quyền đọc
self.env['calendar.permissions'].check_calendar_permission(
    calendar_id, user_id, 'read'
)

# Kiểm tra quyền ghi
self.env['calendar.permissions'].check_calendar_permission(
    calendar_id, user_id, 'write'
)
```

### **3.3. Xử lý lỗi**

#### **Lỗi thường gặp:**

**1. Token hết hạn:**
- **Triệu chứng**: Lỗi "Token expired"
- **Giải pháp**: Xác thực lại với Microsoft

**2. Không có quyền:**
- **Triệu chứng**: "Permission denied"
- **Giải pháp**: Kiểm tra quyền người dùng cho lịch

**3. Đồng bộ thất bại:**
- **Triệu chứng**: Sync status = "Error"
- **Giải pháp**: 
  - Kiểm tra cấu hình Microsoft Graph API
  - Kiểm tra kết nối internet
  - Xem log lỗi chi tiết

#### **Debug thông tin:**
- Kiểm tra **Sync Status** trong lịch
- Xem **Sync Error** để biết lỗi cụ thể
- Kiểm tra **Last Sync Date** để biết thời gian đồng bộ cuối

---

## 📊 Báo cáo và thống kê

### **4.1. Thống kê lịch**
- **Tổng số lịch**: Số lượng lịch đã đồng bộ
- **Lịch chính**: Lịch mặc định của người dùng
- **Trạng thái đồng bộ**: Phân bố theo trạng thái

### **4.2. Thống kê sự kiện**
- **Số lượng sự kiện**: Tổng số sự kiện trong mỗi lịch
- **Sự kiện theo lịch**: Phân bố sự kiện theo lịch
- **Sự kiện theo thời gian**: Thống kê theo ngày/tháng

### **4.3. Thống kê quyền**
- **Người dùng có quyền**: Số lượng user có quyền truy cập
- **Phân bố quyền**: Thống kê theo loại quyền
- **Quyền đồng bộ**: Tỷ lệ quyền được đồng bộ từ Microsoft

---

## 🔒 Bảo mật và quyền riêng tư

### **5.1. Bảo mật token**
- Token Microsoft được mã hóa và lưu trữ an toàn
- Token tự động refresh khi cần thiết
- Token chỉ được sử dụng cho API calls hợp lệ

### **5.2. Kiểm soát quyền truy cập**
- Người dùng chỉ thấy lịch họ có quyền truy cập
- Quyền được kiểm tra trước mỗi thao tác
- Log được ghi lại cho các thao tác quan trọng

### **5.3. Dữ liệu riêng tư**
- Sự kiện private chỉ hiển thị cho người có quyền
- Thông tin nhạy cảm được bảo vệ
- Tuân thủ quy định GDPR

---

## 🆘 Hỗ trợ và xử lý sự cố

### **6.1. Liên hệ hỗ trợ**
- **Forum Odoo**: Đăng câu hỏi trong cộng đồng
- **GitHub Issues**: Báo cáo lỗi và yêu cầu tính năng
- **Documentation**: Tham khảo tài liệu chi tiết

### **6.2. Log và debug**
- **Odoo Logs**: Kiểm tra log hệ thống
- **Microsoft Graph API Logs**: Kiểm tra API calls
- **Sync Error Messages**: Xem thông báo lỗi chi tiết

### **6.3. Khôi phục dữ liệu**
- **Backup**: Sao lưu dữ liệu thường xuyên
- **Restore**: Khôi phục từ backup khi cần
- **Manual Sync**: Đồng bộ lại dữ liệu thủ công

---

## 📝 Ghi chú quan trọng

### **7.1. Giới hạn hệ thống**
- **API Rate Limits**: Microsoft Graph API có giới hạn request
- **Sync Frequency**: Không nên đồng bộ quá thường xuyên
- **Data Size**: Lịch lớn có thể mất thời gian đồng bộ

### **7.2. Best Practices**
- **Regular Sync**: Đồng bộ định kỳ để đảm bảo dữ liệu mới nhất
- **Permission Review**: Kiểm tra quyền truy cập thường xuyên
- **Error Monitoring**: Theo dõi lỗi đồng bộ và xử lý kịp thời

### **7.3. Tính năng tương lai**
- **Real-time Webhooks**: Đồng bộ thời gian thực qua webhooks
- **Advanced Permissions**: Quyền truy cập chi tiết hơn
- **Bulk Operations**: Thao tác hàng loạt trên nhiều lịch

---

## 📞 Liên hệ

- **Email**: support@yourcompany.com
- **Website**: https://www.yourcompany.com
- **Documentation**: https://docs.yourcompany.com
- **Community**: https://community.odoo.com

---

*Hướng dẫn này được cập nhật lần cuối: [Ngày hiện tại]*
*Phiên bản module: 17.0.1.0.0* 