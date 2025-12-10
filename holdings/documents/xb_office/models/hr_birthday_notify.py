from odoo import models, fields, api
from datetime import date, timedelta

class ResCompany(models.Model):
    _inherit = "res.company"

    last_birthday_notify_date = fields.Date("Last Birthday Notification Date")

class HrBirthdayNotify(models.Model):
    _inherit = "hr.employee"

    @api.model
    def cron_send_next_week_birthday(self):
        company = self.env.company
        today = date.today()

        # Nếu hôm nay đã gửi → thoát
        if company.last_birthday_notify_date == today:
            return

        # Tính Thứ 2 tuần sau
        weekday = today.weekday()  # Monday = 0
        next_monday = today + timedelta(days=(7 - weekday))
        next_sunday = next_monday + timedelta(days=6)

        # Lấy nhân viên có sinh nhật tuần sau
        employees = self.search([]).filtered(
            lambda e: e.birthday and
            next_monday <= e.birthday.replace(year=today.year) <= next_sunday
        )

        if not employees:
            company.last_birthday_notify_date = today
            return

        # Tạo bảng HTML
        table_rows = "".join(f"""
            <tr>
                <td>{emp.employee_code or ''}</td>
                <td>{emp.name}</td>
                <td>{emp.birthday.strftime('%d/%m')}</td>
                <td>{emp.department_id.name or ''}</td>
                <td>{emp.job_id.name or ''}</td>
            </tr>
        """ for emp in employees)

        html_body = f"""
            <p>Kính gửi Trưởng phòng Hành chính Nhân sự,</p>

            <p>Hệ thống quản trị nhân sự xin gửi danh sách nhân sự có ngày sinh nhật trong 
            tuần tới, dự kiến từ <b>{next_monday.strftime('%d/%m/%Y')} (Thứ Hai)</b> 
            đến <b>{next_sunday.strftime('%d/%m/%Y')} (Chủ Nhật)</b>.</p>

            <table border="1" cellspacing="0" cellpadding="5">
                <thead>
                    <tr>
                        <th>Mã NV</th>
                        <th>Tên nhân viên</th>
                        <th>Ngày sinh</th>
                        <th>Bộ phận</th>
                        <th>Chức vụ</th>
                    </tr>
                </thead>
                <tbody>
                    {table_rows}
                </tbody>
            </table>

            <p>Đây là email tự động, vui lòng không trả lời.</p>
            <p>Trân trọng,<br/>Hệ thống quản trị nhân sự</p>
        """

        # Gửi email
        mail_values = {
            'subject': f"[REMINDER] Thông báo danh sách nhân viên có sinh nhật trong tuần sau - "
                       f"Từ {next_monday.strftime('%d/%m/%Y')} đến {next_sunday.strftime('%d/%m/%Y')}",
            'body_html': html_body,
            'email_to': "tphcns@company.com",  # sửa email
        }

        self.env['mail.mail'].create(mail_values).send()

        # Lưu lại ngày đã gửi
        company.last_birthday_notify_date = today