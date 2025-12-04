===================
Project stage State
===================

1. Các tính năng
================
[+] Trên wizard 'Next Stage' ẩn 'Assign to' khi state là done và cancelled --> OK

[+] Thêm field finished_status trên module xb_project_stage_state nhằm hiển thị báo cáo: 

   [-] Biểu đồ cột đếm số lượng task đúng hẹn / trễ hẹn /còn tồn đọng theo người thực hiện  --> OK

[+] Onchange kiểm tra date_finished không phải là tương lai, phải là quá khứ trên model 'task.next.stage' và 'project.task'  --> Còn lỗi nhỏ Double Warning

[+] Trên Wizard 'Task Next Stage' lấy 'date_finished' lấy lên từ Task nếu không có lấy hiện tại  --> OK

[+] 'date_finished' trên Wizard 'Task Next Stage' hiển thị khi State của Stage là done và ghi giá trị khi confirm ngược lại là ẩn và không ghi dữ liệu  --> OK
 
2. Các module cần cài đặt
=========================
* xb_project
* xb_project_task_assign

3. Các module phụ thuộc module này
==================================
* xb_project_issue_stage_state

4. Cấu hình
===========
Vào Project --> Configuration --> Stages --> Chọn Record --> Chỉnh giá trị State phù hợp

5. Cách dùng
============
Vào Project --> All Tasks --> Bấm Button NEXT STAGE

Domain: ['finished_status', 'in', ['a_ok', 'b_late', 'c_not_yet']]

VD Cấu hình: TIẾN ĐỘ CÔNG VIỆC:
  .. image:: https://i.imgur.com/MDQBvSP.png

 
6. Các vấn đề đã biết / Lộ trình
================================

* Lỗi: Uncaught TypeError: defaultDate() date passed is invalid according to component setup validations

.. code-block:: xml

   <field name="date_finished" widget="date" options="{'datepicker':{'maxDate': 'now'}}"/>

.. code-block:: python

   date_finished = fields.Datetime('Done Date')

Lỗi này xảy ra khi thời gian trên datetime lớn hơn date (widget)

7. Nâng cấp
===========

8. Nhật kí
==========

12.0.0.0.2 (14/06/2021)
~~~~~~~~~~~~~~~~~~~~~~~

* Thêm field finished_status trên module xb_project_stage_state nhằm hiển thị báo cáo - `TAR-0000001443 <https://hhd.xboss.com/web#id=2446&action=221&active_id=16&model=project.task&view_type=form&menu_id=180>`_

12.0.0.0.3 (21/06/2021)
~~~~~~~~~~~~~~~~~~~~~~~

* Trên wizard 'Next Stage' ẩn 'Assign to' khi state là done và cancelled - `TAR-0000001496 <https://hhd.xboss.com/web#id=2499&action=221&active_id=16&model=project.task&view_type=form&menu_id=180>`_

12.0.0.0.4 (03/07/2021)
~~~~~~~~~~~~~~~~~~~~~~~

* Để tránh rủi ro phân quyền và hiện wizard ghi dữ liệu xuống, tiến hành suspend_security() cho an toàn (giải pháp tạm thời)
