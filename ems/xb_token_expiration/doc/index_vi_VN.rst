Cài đặt
=======
1. Truy cập **Ứng dụng**.
2. Tìm từ khóa *xb_token_expiration*.
3. Ấn **Cài đặt**.

Hướng dẫn sử dụng
=================
Trong bài viết dưới đây, chúng tôi sẽ hướng dẫn bạn sử dụng mô-đun này để quản lý *thời hạn truy cập đường dẫn* khi chia sẻ tài liệu trong ứng dụng *Quản lý Tài liệu*.

Để quản lý được các token, bạn cần `Kích hoạt chế độ nhà phát triển <https://viindoo.com/documentation/16.0/vi/applications/getting-started/system-settings/activating-developer-mode-debug-mode.html>`_. 

**Bước 1**: Truy cập **Thiết lập > Thiết lập chung**, tìm đến thiết lập **Vòng đời Token mặc định** và cấu hình số ngày hết hạn truy cập đường dẫn chia sẻ tài liệu tại đây.

.. image:: 1-thiet-lap-vong-doi-token-vi.jpg
   :alt: Thiết lập vòng đời token mặc định
   :align: center
   :height: 490
   :width: 1100

Bạn có thể xem hướng dẫn chi tiết bài viết `Thiết lập ngày hết hạn cho đường link chia sẻ tài liệu <https://viindoo.com/documentation/16.0/vi/applications/operation/document/how-to-share-document-in-viindoo.html#configure-expiration-date-for-documents-sharing-links>`_.

**Bước 2**: Truy cập ứng dụng **Tài liệu**, lựa chọn (các) tài liệu muốn chia sẻ và ấn nút *chia sẻ*, chọn *Tạo đường dẫn chia sẻ*. Hệ thống sẽ tạo một đường dẫn chia sẻ cho (các) tài liệu này.

.. image:: 5-nut-chia-se-tai-lieu-vi.jpg
   :alt: Chia sẻ tài liệu
   :align: center
   :height: 500
   :width: 1100

.. image:: 2-chia-se-tai-lieu-vi.jpg
   :alt: Tạo URL chia sẻ tài liệu
   :align: center
   :height: 350
   :width: 1100

**Bước 3**: Truy cập **Thiết lập > Kỹ thuật > Token luân chuyển**. Tại đây, hệ thống đã tự động tạo ra một *token* liên quan đến đường dẫn vừa tạo ở bước 2. 

.. image:: 3-theo-doi-token-vi.jpg
   :alt: Theo dõi token
   :align: center
   :height: 450
   :width: 1100

**Bước 4**: Ấn vào một *token* bất kỳ. Bạn có thể thấy *Ngày hết hạn* của token mặc định là *Vòng đời Token mặc định*. Thông tin này cho phép chỉnh sửa.

.. image:: 4-thay-doi-ngay-het-han-vi.jpg
   :alt: Thay đổi ngày hết hạn
   :align: center
   :height: 250
   :width: 1100

**Lưu ý:** Sau thời gian *Ngày hết hạn*, những người được chia sẻ tài liệu sẽ không thể xem tài liệu thông qua đường dẫn bạn đã gửi cho họ nữa.
