import os
import base64
from io import BytesIO
from odoo import http
from odoo.http import request
import xlrd
from openpyxl import Workbook
from openpyxl import load_workbook

class ExportTaskController(http.Controller):

    @http.route('/export/tasks/excel', type='http', auth='user', methods=['GET'])
    def export_tasks_to_excel(self, task_ids=None, **kwargs):
        if not task_ids:
            return request.not_found()
        task_ids = [int(task_id) for task_id in task_ids.split(',') if task_id.isdigit()]
        tasks = request.env['project.task'].browse(task_ids)
        template_path = os.path.join(os.path.dirname(os.path.abspath(__file__))) + '/../static/template/export_taks.xlsx'

        # Mở file template với openpyxl
        wb = load_workbook(template_path)
        sheet = wb.active  # Sử dụng sheet đầu tiên

        # Dòng bắt đầu ghi dữ liệu (bỏ qua dòng tiêu đề)
        start_row = 2

        # Ghi dữ liệu vào file Excel
        for task, row_num in zip(tasks, range(start_row, start_row + len(tasks))):
            sheet[f"A{row_num}"] = task.id
            sheet[f"B{row_num}"] = task.wbs_number or ''
            sheet[f"C{row_num}"] = task.name or ''
            sheet[f"D{row_num}"] = task.project_id.name or ''
            sheet[f"E{row_num}"] = task.analytic_account_id.name or ''
            sheet[f"F{row_num}"] = task.parent_id.name or ''
            sheet[f"G{row_num}"] = task.team_id.name or ''
            sheet[f"H{row_num}"] = ','.join(task.user_ids.mapped('name'))
            sheet[f"I{row_num}"] = ','.join(task.supporter_ids.mapped('name'))
            sheet[f"J{row_num}"] = task.creator_id.name or ''
            sheet[f"K{row_num}"] = ','.join(task.report_to_ids.mapped('name'))
            sheet[f"L{row_num}"] = task.date_end or ''
            sheet[f"M{row_num}"] = ','.join(task.tag_ids.mapped('name'))
            sheet[f"N{row_num}"] = task.date_finished or ''
            sheet[f"P{row_num}"] = task.create_uid.name or ''
            # sheet[f"0{row_num}"] = task.description or ''
            sheet[f"Q{row_num}"] = task.stage_id.name or ''

        # Lưu workbook vào bộ nhớ
        output = BytesIO()
        wb.save(output)
        output.seek(0)

        # Trả về file Excel đã cập nhật
        return request.make_response(
            output.read(),
            headers=[
                ('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'),
                ('Content-Disposition', 'attachment; filename="export_tasks.xlsx"'),
            ]
        )
