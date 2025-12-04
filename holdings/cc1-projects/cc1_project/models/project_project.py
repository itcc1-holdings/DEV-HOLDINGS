# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.tools.safe_eval import safe_eval
# from odoo.addons.xb_base.exceptions import UserError, ValidationError
# from odoo.addons.xb_base.tools.date_utils import timezone_conversion
from datetime import datetime, date, time
# from odoo.addons.xb_project_import_file.models.project_project import TCVN3_to_unicode
# import xlrd


class ProjectProject(models.Model):
    _inherit = 'project.project'

    stage_sequence_create = fields.Integer(
        string="Created Sequence", default=1, help="Choose sequence number of task that is noted \"Created\"")

    project_type = fields.Selection([
        ('other_task', 'Other Task'),
        ('project_task', 'Project Task')
    ], string="Project Type", default="project_task")

    due_warning = fields.Integer('Due Warning')
    text_error = fields.Html(string="Text Error",
                             compute="_compute_error_tasks", store=False)
    is_internal_project = fields.Boolean('Internal Project?')
    apply_default_task_analytic_from_project = fields.Boolean('Apply Default Task Analytic From Project?',)

    # def _compute_task_count(self):
    #     task_data = self.env['project.task'].read_group([
    #         ('project_id', 'in', self.ids),
    #         ('project_issue_id', '=', False),
    #         '|',
    #         ('stage_id.fold', '=', False),
    #         ('stage_id', '=', False)
    #     ], ['project_id'], ['project_id'])
    #     result = dict((data['project_id'][0], data['project_id_count'])
    #                   for data in task_data)
    #     for project in self:
    #         project.task_count = result.get(project.id, 0)

    @api.depends('task_ids', 'task_ids.text_error')
    def _compute_error_tasks(self):
        for record in self:
            text = ''
            for task_error in record.task_ids.filtered(lambda o: o.is_error):
                text += _('<b>Task: ' + task_error.name +
                          '</b><br/>' + task_error.text_error + '<br/>')
            record.text_error = text

    def show_action_tasks(self):
        self.ensure_one()
        action = super(ProjectProject, self).show_action_tasks()
        context = safe_eval(action['context'], {'active_id': self.id})
        context['default_project_type'] = self.project_type
        context['search_default_not_task_solving'] = True
        action['context'] = context

        def get_ganttaps_view_index():
            for idx, value in enumerate(action['views']):
                if value[1] == 'ganttaps':
                    return idx, value
            return False, False

        index, ganttaps = get_ganttaps_view_index()
        if ganttaps:
            del action['views'][index]
            action['views'].insert(0, ganttaps)

        return action

    # def import_task_file(self, sheet):
    #     datas = []
    #     if sheet.nrows and len(sheet.row(0)) > 6:
    #         memory = {}
    #         def get_id_cache(value, column, model_name, field_name):
    #             value = value.strip()
    #             if column not in memory:
    #                 memory[column] = []
    #             result = list(filter(lambda o: value in o, memory[column]))
    #             if result:
    #                 return result[0][value]
    #             else:
    #                 record = self.env[model_name].search([(field_name, '=', value)], limit=1)
    #                 if record:
    #                     memory[column].append({value: record.id})
    #                     return record.id
    #                 else:
    #                     return False
    #         header = sheet.row(0)
    #         for index in range(1, sheet.nrows):
    #             row = sheet.row(index)
    #             data = {
    #                 'creator_id': self.env.user.partner_id and self.env.user.partner_id.id or False
    #             }

    #             column_sheet = 0

    #             if row[column_sheet].ctype == 0:
    #                 raise ValidationError(_("WBS Code must be required!\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))
    #             if row[column_sheet].ctype == 2:
    #                 if row[column_sheet].value - int(row[column_sheet].value) == 0:
    #                     data.update({'wbs_code': str(int(row[column_sheet].value))})
    #                 else:
    #                     data.update({'wbs_code': str(row[column_sheet].value)})
    #             else:
    #                 data.update({'wbs_code': row[column_sheet].value})

    #             column_sheet += 1
    #             ################################
    #             if row[column_sheet].ctype == 1:
    #                 data.update({'name': self.convert_character and TCVN3_to_unicode(row[column_sheet].value) or row[column_sheet].value})
    #             else:
    #                 if row[column_sheet].ctype == 0:
    #                     raise ValidationError(_("Task's name must be required!\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))
    #                 raise ValidationError(_("Task's name must be string!\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))

    #             column_sheet += 1
    #             ################################
    #             if row[column_sheet].ctype != 0:
    #                 try:
    #                     plan_data = row[column_sheet].value.split(' ')
    #                     plan = float(plan_data[0])
    #                     if plan_data[-1] in ['day', 'days']:
    #                         plan = plan * 8.0
    #                     data.update({'planned_hours': plan})
    #                 except:
    #                     raise ValidationError(_("Planned Hours is not valid!\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))

    #             column_sheet += 1
    #             ################################
    #             if row[column_sheet].ctype == 0:
    #                 raise ValidationError(_("Date Start must be required!\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))
    #             if row[column_sheet].ctype == 3:
    #                 date_start = timezone_conversion(datetime(*xlrd.xldate_as_tuple(row[column_sheet].value,sheet.book.datemode)), self, convert_to="to_utc")
    #                 data.update({'date_start': date_start})
    #             else:
    #                 raise ValidationError(_("Date Start is not valid!\n  * Solve: You should convert to dd/mm/yyyy [HH:MM:SS] format\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))

    #             column_sheet += 1
    #             ################################
    #             if row[column_sheet].ctype == 0:
    #                 raise ValidationError(_("Date End must be required!\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))
    #             if row[column_sheet].ctype == 3:
    #                 date_end = timezone_conversion(datetime(*xlrd.xldate_as_tuple(row[column_sheet].value,sheet.book.datemode)), self, convert_to="to_utc")
    #                 data.update({'date_end': date_end})
    #             else:
    #                 raise ValidationError(_("Date End is not valid!\n  * Solve: You should convert to dd/mm/yyyy [HH:MM:SS] format\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))

    #             column_sheet += 1
    #             ################################
    #             if row[column_sheet].ctype == 1 or row[column_sheet].ctype == 0:
    #                 data.update({'description': self.convert_character and TCVN3_to_unicode(row[column_sheet].value) or row[column_sheet].value})
    #             else:
    #                 raise ValidationError(_("Task's description must be string!\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))

    #             column_sheet += 1
    #             ################################
    #             if row[column_sheet].ctype == 1:
    #                 id = get_id_cache(row[column_sheet].value, column_sheet, 'project.task.team', 'name')
    #                 if id:
    #                     data.update({'team_id': id})
    #                 else:
    #                     raise ValidationError(_("Team's name not found!\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))
    #             else:
    #                 if row[column_sheet].ctype != 0:
    #                     raise ValidationError(_("Team's name must be string!\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))

    #             column_sheet += 1
    #             ################################
    #             if row[column_sheet].ctype == 1:
    #                 id = get_id_cache(row[column_sheet].value, column_sheet, 'project.task.type', 'name')
    #                 if id:
    #                     data.update({'stage_id': id})
    #                 else:
    #                     raise ValidationError(_("Stage's name not found!\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))
    #             else:
    #                 if row[column_sheet].ctype != 0:
    #                     raise ValidationError(_("Stage's name must be string!\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))

    #             column_sheet += 1
    #             ################################
    #             if row[column_sheet].ctype == 1:
    #                 tags = (row[column_sheet].value).split(',')
    #                 list_tag = []
    #                 for tag in tags:
    #                     id = get_id_cache(tag, column_sheet, 'project.tags', 'name')
    #                     if id:
    #                         list_tag.append((4, id))
    #                     else:
    #                         raise ValidationError(_("Tag's name (%s) must be string!\n  * Help: Line %d - %s") % (tag, index + 1, header[column_sheet].value))
    #                 data.update({'tag_ids': list_tag})
    #             else:
    #                 if row[column_sheet].ctype != 0:
    #                     raise ValidationError(_("Tag's name must be string!\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))

    #             column_sheet += 1
    #             ################################
    #             if row[column_sheet].ctype == 1:
    #                 id = get_id_cache(row[column_sheet].value, column_sheet, 'res.users', 'email')
    #                 if id:
    #                     data.update({'user_id': id})
    #                 else:
    #                     raise ValidationError(_("Assignee's name not found!\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))
    #             else:
    #                 if row[column_sheet].ctype != 0:
    #                     raise ValidationError(_("Assignee's name must be string!\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))

    #             column_sheet += 1
    #             ################################
    #             if row[column_sheet].ctype == 1:
    #                 supporters = (row[column_sheet].value).split(',')
    #                 list_supporter = []
    #                 for supporter in supporters:
    #                     id = get_id_cache(supporter, column_sheet, 'res.partner', 'email')
    #                     if id:
    #                         list_supporter.append((4, id))
    #                     else:
    #                         raise ValidationError(_("Supporter's name (%s) not found!\n  * Help: Line %d - %s") % (supporter, index + 1, header[column_sheet].value))
    #                 data.update({'supporter_ids': list_supporter})
    #             else:
    #                 if row[column_sheet].ctype != 0:
    #                     raise ValidationError(_("Supporter's name must be string!\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))

    #             column_sheet += 1
    #             ################################
    #             if row[column_sheet].ctype == 1:
    #                 id = get_id_cache(row[column_sheet].value, column_sheet, 'res.partner', 'email')
    #                 if id:
    #                     data.update({'creator_id': id})
    #                 else:
    #                     raise ValidationError(_("Assigned By's name not found!\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))
    #             else:
    #                 if row[column_sheet].ctype != 0:
    #                     raise ValidationError(_("Assigned By's name must be string!\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))

    #             column_sheet += 1
    #             ################################
    #             if row[column_sheet].ctype == 1:
    #                 reporters = (row[column_sheet].value).split(',')
    #                 list_reporter = []
    #                 for reporter in reporters:
    #                     id = get_id_cache(reporter, column_sheet, 'res.partner', 'email')
    #                     if id:
    #                         list_reporter.append((4, id))
    #                     else:
    #                         raise ValidationError(_("Reporter's name (%s) not found!\n  * Help: Line %d - %s") % (reporter, index + 1, header[column_sheet].value))
    #                 data.update({'report_to_ids': list_reporter})
    #             else:
    #                 if row[column_sheet].ctype != 0:
    #                     raise ValidationError(_("Report To's name must be string!\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))

    #             column_sheet += 1
    #             ################################
    #             if row[column_sheet].ctype != 0:
    #                 if row[column_sheet].ctype == 3:
    #                     date_finished = timezone_conversion(datetime(*xlrd.xldate_as_tuple(row[column_sheet].value,sheet.book.datemode)), self, convert_to="to_utc")
    #                     data.update({'date_finished': date_finished})
    #                 else:
    #                     raise ValidationError(_("Date Done is not valid!\n  * Solve: You should convert to dd/mm/yyyy [HH:MM:SS] format\n  * Help: Line %d - %s") % (index + 1, header[column_sheet].value))

    #             datas.append((0, 0, data))
    #         return datas
    #     else:
    #         return super(ProjectProject, self).import_task_file(sheet)
