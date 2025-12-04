# Odoo Copilot Chat

Module tích hợp AI Copilot Agent với Odoo Live Chat, cho phép tự động hóa việc trả lời tin nhắn của khách hàng và chuyển tiếp đến nhân viên hỗ trợ khi cần thiết.

## Tính năng chính

- Tự động trả lời tin nhắn bằng AI (OpenAI GPT, Azure OpenAI, Microsoft Copilot Studio)
- Chuyển tiếp sang nhân viên khi cần
- Ghi log và phân tích hội thoại
- Giao diện quản trị chatbot
- Hỗ trợ đa ngôn ngữ (Tiếng Việt, Tiếng Anh)
- **Hỗ trợ nhiều nhà cung cấp AI**: OpenAI, Azure OpenAI, Microsoft Copilot Studio

## Yêu cầu

- Odoo 17.0
- Python 3.8+
- API Key từ một trong các nhà cung cấp:
  - OpenAI API Key
  - Azure OpenAI API Key
  - Microsoft Copilot Studio API Key
- Các module phụ thuộc:
  - base
  - mail
  - im_livechat
  - website
  - web

## Cài đặt

1. Clone module vào thư mục custom_addons của Odoo:
```bash
cd /path/to/odoo/custom_addons
git clone https://github.com/your-repo/odoo_copilot_chat.git
```

2. Cài đặt các thư viện Python cần thiết:
```bash
pip install openai requests
```

3. Khởi động lại Odoo server và cài đặt module:
- Vào Apps > Update Apps List
- Tìm "Copilot Agent Live Chat" và click Install

## Cấu hình

### 1. Thiết lập API Key

1. Đăng nhập với tài khoản Admin
2. Vào menu Chatbot Agent > Cấu hình
3. Tạo cấu hình mới hoặc chỉnh sửa cấu hình mặc định:
   - Chọn **Nhà cung cấp AI** (OpenAI, Azure OpenAI, hoặc Microsoft Copilot Studio)
   - Nhập thông tin API tương ứng

### 2. Cấu hình cho từng nhà cung cấp

#### OpenAI
- **API Endpoint**: `https://api.openai.com/v1/chat/completions`
- **API Key**: Lấy từ [OpenAI Platform](https://platform.openai.com/api-keys)
- **Model**: `gpt-3.5-turbo`, `gpt-4`, etc.

#### Azure OpenAI
- **Azure OpenAI Endpoint**: `https://your-resource.openai.azure.com`
- **Azure API Key**: Lấy từ Azure Portal
- **Azure Deployment Name**: Tên deployment của bạn
- **Azure API Version**: `2024-02-15-preview`
- **Model**: `gpt-35-turbo`, `gpt-4`, etc.

#### Microsoft Copilot Studio
- **Copilot Studio Endpoint**: URL endpoint của Copilot Studio
- **Copilot Studio Key**: API key từ Copilot Studio
- **Project ID**: ID của project trong Copilot Studio

### 3. Cấu hình Live Chat

1. Vào Website > Live Chat > Channels
2. Tạo channel mới hoặc chỉnh sửa channel có sẵn
3. Bật tính năng "Chatbot kích hoạt"
4. Tùy chỉnh các từ khóa chuyển tiếp

## Tích hợp với Microsoft Copilot Studio

### Lợi ích của Copilot Studio
- **Không cần coding**: Tạo chatbot bằng giao diện drag-and-drop
- **Tích hợp dữ liệu**: Kết nối với SharePoint, OneDrive, databases
- **Actions và APIs**: Thực hiện các hành động tự động
- **Multi-language**: Hỗ trợ đa ngôn ngữ
- **Analytics**: Phân tích chi tiết về hiệu suất chatbot

### Cách thiết lập Copilot Studio

1. **Tạo Copilot trong Microsoft Copilot Studio**:
   - Truy cập [Microsoft Copilot Studio](https://web.powerva.microsoft.com/)
   - Tạo project mới
   - Thiết kế chatbot với topics, entities, và actions

2. **Lấy thông tin kết nối**:
   - Trong project, vào **Settings** > **API**
   - Copy **Endpoint URL** và **API Key**

3. **Cấu hình trong Odoo**:
   - Tạo cấu hình mới với provider type "Microsoft Copilot Studio"
   - Nhập endpoint và API key
   - Test kết nối

### Ví dụ cấu hình Copilot Studio

```python
# Trong Odoo Chatbot Config
provider_type = 'copilot_studio'
copilot_studio_endpoint = 'https://your-copilot-studio-endpoint.com'
copilot_studio_key = 'your-api-key'
copilot_studio_project_id = 'your-project-id'
```

## Sử dụng

### Đối với Quản trị viên

1. **Quản lý Cấu hình**
   - Vào Chatbot Agent > Cấu hình
   - Có thể tạo nhiều cấu hình khác nhau cho các nhà cung cấp khác nhau
   - Chỉ một cấu hình được kích hoạt tại một thời điểm

2. **Xem Lịch sử Hội thoại**
   - Vào Chatbot Agent > Lịch sử hội thoại
   - Xem chi tiết các cuộc hội thoại
   - Phân tích cảm xúc và điểm hài lòng
   - Thống kê tỷ lệ chuyển tiếp và thời gian phản hồi

### Đối với Nhân viên Hỗ trợ

1. **Nhận Thông báo**
   - Nhận thông báo khi có yêu cầu chuyển tiếp
   - Thông tin về khách hàng và nội dung tin nhắn

2. **Tiếp nhận Hội thoại**
   - Click vào thông báo để mở cửa sổ chat
   - Tiếp tục hội thoại với khách hàng

### Đối với Khách hàng

1. **Bắt đầu Chat**
   - Click vào widget chat trên website
   - Nhận phản hồi tự động từ chatbot

2. **Yêu cầu Hỗ trợ**
   - Sử dụng các từ khóa như "gặp nhân viên", "cần hỗ trợ"
   - Chatbot sẽ chuyển tiếp đến nhân viên

## Phân tích và Báo cáo

1. **Thống kê Tổng quan**
   - Tổng số cuộc hội thoại
   - Tỷ lệ xử lý bởi bot
   - Tỷ lệ chuyển tiếp
   - Thời gian phản hồi trung bình

2. **Phân tích Chi tiết**
   - Phân tích cảm xúc khách hàng
   - Từ khóa phổ biến
   - Điểm hài lòng trung bình

## Xử lý Sự cố

### Lỗi Kết nối API
1. Kiểm tra API key có hợp lệ
2. Kiểm tra kết nối internet
3. Xem log lỗi trong Odoo

### Bot Không Phản hồi
1. Kiểm tra cấu hình có được kích hoạt
2. Kiểm tra chatbot có được bật trong channel
3. Xem log để kiểm tra lỗi

### Lỗi Copilot Studio
1. Kiểm tra endpoint URL có đúng không
2. Kiểm tra API key có quyền truy cập không
3. Kiểm tra project có được publish không

## Bảo mật

- API key được mã hóa trong database
- Tuân thủ GDPR trong việc lưu trữ dữ liệu
- Có thể cấu hình để xóa lịch sử tự động

## Hỗ trợ

Nếu bạn gặp vấn đề hoặc cần hỗ trợ:
- Tạo issue trên GitHub
- Liên hệ: support@your-company.com
- Tài liệu: https://docs.your-company.com/odoo_copilot_chat

## License

LGPL-3

---

## Cập nhật

### Phiên bản 17.0.1.0.0
- Phát hành lần đầu
- Tích hợp với OpenAI GPT-3.5
- Hỗ trợ tiếng Việt và tiếng Anh
- Giao diện quản trị chatbot
- Hệ thống log và phân tích

### Phiên bản 17.0.2.0.0 (Mới)
- **Hỗ trợ Azure OpenAI**
- **Tích hợp Microsoft Copilot Studio**
- Giao diện cấu hình đa provider
- Cải thiện xử lý lỗi và logging 