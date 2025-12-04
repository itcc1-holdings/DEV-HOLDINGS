# -*- coding: utf-8 -*-


from odoo import models,fields,_
from openpyxl import load_workbook
import base64
from odoo.exceptions import ValidationError
from io import BytesIO

class ImportProjectTaskWizard(models.TransientModel):
    _name = "multiple.task.import"
    _description = 'Import Task Wizard'

    files = fields.Binary(
        string = "Import Excel File",
    )
    company_id = fields.Many2one(
        'res.company',
        string = "Company",
        required = True,
        default=lambda self: self.env.company

    )
  
    def import_project_task(self):
        project_obj = self.env['project.project']
        user_obj = self.env['res.users']
        partner_object = self.env['res.partner']
        tag_obj = self.env['project.tags']
        task_obj = self.env['project.task']

        # Đọc file Excel
        try:
            file_content = base64.decodebytes(self.files)
            workbook = load_workbook(filename=BytesIO(file_content))
        except Exception as e:
            raise ValidationError("Please select a valid .xls/.xlsx file.")

        sheet = workbook.active  # Lấy sheet đầu tiên
        number_of_rows = sheet.max_row

        task_list = []
        row = 2  # Bắt đầu từ dòng 2 (giả định dòng 1 là header)

        while row <= number_of_rows:
            id = sheet.cell(row=row, column=1).value
            task_id = False
            if id:
                task_id = task_obj.browse(int(id))

            # No
            number = sheet.cell(row=row, column=2).value

            # Name
            title = sheet.cell(row=row, column=3).value
            if not title:
                raise ValidationError(_('Task name should not be empty at row %s in excel file.' % (row)))

            # Project
            project_id = sheet.cell(row=row, column=4).value
            if project_id:
                project_id = project_obj.search([('name', '=', project_id)], limit=1)

            # Analytic
            analytic_account_id = sheet.cell(row=row, column=5).value
            if analytic_account_id:
                analytic_account_id = self.env['account.analytic.account'].search([('name', '=', analytic_account_id)], limit=1)

            # Parent
            parent_id = sheet.cell(row=row, column=6).value
            if parent_id:
                parent_id = task_obj.search([('name', '=', parent_id)], limit=1)

            # Team
            team_id = sheet.cell(row=row, column=7).value
            if team_id:
                team_id = self.env['project.task.team'].search([('name', '=', team_id)], limit=1)

            # Assign to
            user_ids = sheet.cell(row=row, column=8).value
            if user_ids:
                user_ids = user_ids.split(',')
                user_ids = user_obj.search([('name', 'in', user_ids)])

            # Support
            supporter_ids = sheet.cell(row=row, column=9).value
            if supporter_ids:
                supporter_ids = supporter_ids.split(',')
                supporter_ids = partner_object.search([('name', 'in', supporter_ids), ('employee', '=', True)])

            # Creator
            creator_id = sheet.cell(row=row, column=10).value
            if creator_id:
                creator_id = partner_object.search([('name', '=', creator_id), ('employee', '=', True)])

            # Report to
            report_to_ids = sheet.cell(row=row, column=11).value
            if report_to_ids:
                report_to_ids = report_to_ids.split(',')
                report_to_ids = partner_object.search([('name', 'in', report_to_ids), ('employee', '=', True)])

            # Deadline
            date_end = sheet.cell(row=row, column=12).value

            # Tags
            tag_ids = sheet.cell(row=row, column=13).value
            if tag_ids:
                tag_ids = tag_ids.split(',')
                tag_ids = tag_obj.search([('name', 'in', tag_ids)])

            # Date Finished
            date_finished = sheet.cell(row=row, column=14).value

            # Created by
            create_uid = sheet.cell(row=row, column=15).value
            if create_uid:
                create_uid = user_obj.search([('name', '=', create_uid)])

            # Description
            description = sheet.cell(row=row, column=16).value

            # Stage
            stage_id = sheet.cell(row=row, column=17).value
            if stage_id:
                stage_id = self.env['project.task.type'].search([('name', '=', stage_id), ('project_ids', 'in', [project_id.id if project_id else False])])

            # Create dict 
            vals = {
                'wbs_number': number,
                'name': title,
                'project_id': project_id and project_id.id or False,
                'parent_id': parent_id and parent_id.id or False,
                'analytic_account_id': analytic_account_id and analytic_account_id.id or False,
                'team_id': team_id and team_id.id or False,
                'user_ids': user_ids and [(6, 0, user_ids.ids)] or False,
                'supporter_ids': supporter_ids and [(6, 0, supporter_ids.ids)] or False,
                'creator_id': creator_id and creator_id.id or False,
                'report_to_ids': report_to_ids and [(6, 0, report_to_ids.ids)] or False,
                'date_end': date_end,
                'tag_ids': tag_ids and [(6, 0, tag_ids.ids)] or False,
                'date_finished': date_finished,
                'create_uid': creator_id and create_uid.id or False,
                'stage_id': stage_id and stage_id.id or False
            }
            if description:
                vals['description'] = description

            # Crete or update task
            if not task_id:
                task_id = task_obj.create(vals)
            else:
                task_id.write(vals)

            task_list.append(task_id.id)
            row += 1

        # Trả về action mở danh sách task
        if task_list:
            action = self.env.ref('project.act_project_project_2_project_task_all').sudo().read()[0]
            action['domain'] = [('id', 'in', task_list)]
            return action
