import json
from pytz import UTC

from requests.sessions import default_hooks
from odoo import api, fields, models, _
# from odoo.addons.xb_base.tools.date_utils import timezone_conversion
from odoo.tools.misc import format_date
from datetime import datetime, date, time, timedelta
from dateutil.relativedelta import relativedelta
import calendar
from babel.dates import format_timedelta
from odoo.addons.cc1_project.models.common import convert_date_to_datetime, calculation_datetime_length, round_value


class ProjectUpdate(models.Model):
    _inherit = 'project.update'

    status = fields.Selection(default="on_track")
    report_data = fields.Text(string='Report Data',
                              help='Next Project Update Will Call Previous Data For Report')
    report_to_ids = fields.Many2many('res.partner', string="Report to")
    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('confirm', 'Confirm')
        ],
        string="State",
        default="draft",
        tracking=True
    )
    type = fields.Selection(
        [
            ('week', 'Week'),
            ('month', 'Month'),
            ('quarter', 'Quarter'),
            ('year', 'Year'),
            ('custom', 'Custom')
        ],
        string="Type Report",
        default="month"
    )
    date_start = fields.Datetime(string='Date start')
    date = fields.Datetime(string='Date end')
    name = fields.Char(default='Project Update Report')
    date_implement = fields.Date(string='Date Implement',
                                 default=fields.Date.today())

    def _track_template(self, changes):
        res = super(ProjectUpdate, self)._track_template(changes)
        project_update = self[0]
        if 'state' in changes and project_update.state == 'confirm':
            res['state'] = (
                self.env.ref('cc1_project.mail_template_project_update'),
                {'composition_mode': 'mass_mail'}
            )
        return res

    @api.model
    def default_get(self, allfields):
        result = super(ProjectUpdate, self).default_get(allfields)
        result['name'] = _('Project update report on ') + \
            format_date(self.env, fields.Date.today())
        return result

    def set_to_draft(self):
        for rec in self:
            rec.write({
                'state': 'draft'
            })

    def set_to_confirm(self):
        for rec in self:
            rec.message_subscribe(partner_ids=rec.report_to_ids.ids)
            rec.write({
                'state': 'confirm'
            })

    def send_email(self):
        self.ensure_one()
        self.message_subscribe(partner_ids=self.report_to_ids.ids)
        ir_model_data = self.env['ir.model.data']
        try:
            compose_form_id = ir_model_data.get_object_reference(
                'mail', 'email_compose_message_wizard_form')[1]
        except ValueError:
            compose_form_id = False
        str_date_start = self.date_start.strftime("%d/%m/%Y")
        str_date_end = self.date.strftime("%d/%m/%Y")
        str_date_implement = self.date_implement.strftime("%d/%m/%Y")
        title = _("""
            <div style="border: 1px solid;padding: 10px;">
                <table style="width:100%;display: inline-table;font-size:1.08333333rem;">
                    <tbody>
                        <tr>
                            <td style="width:170px;"><b>Followers:</b></td>
                            <td><span>{0}</span></td>
                        </tr>
                        <tr>
                            <td style="width:170px;"><b>Project:</b></td>
                            <td><span>{1}</span></td>
                        </tr>
                        <tr>
                            <td style="width:170px;"><b>Author:</b></td>
                            <td><span>{2}</span></td>
                        </tr>
                        <tr>
                            <td style="width:170px;"><b>Type:</b></td>
                            <td><span>{3}</span></td>
                        </tr>
                        <tr>
                            <td style="width:170px;"><b>Date Start:</b></td>
                            <td><span>{4}</span></td>
                        </tr>
                        <tr>
                            <td style="width:170px;"><b>Date End:</b></td>
                            <td><span>{5}</span></td>
                        </tr>
                        <tr>
                            <td style="width:170px;"><b>State:</b></td>
                            <td><span>{6}</span></td>
                        </tr>
                        <tr>
                            <td style="width:170px;"><b>Date Implement:</b></td>
                            <td><span>{7}</span></td>
                        </tr>
                    </tbody>
                </table>
            </div>
        """).format(
            self.report_to_ids and (',').join(
                self.report_to_ids.mapped('name')) or '',
            self.project_id.name,
            self.user_id.name,
            (self.type and dict(self._fields['type'].selection).get(
                self.type) or ''),
            str_date_start,
            str_date_end,
            (self.state and dict(self._fields['state'].selection).get(
                self.state) or ''),
            str_date_implement,
        )

        body = title + self.description

        ctx = {
            'default_model': 'project.update',
            'default_res_id': self.ids[0],
            'default_partner_ids': self.report_to_ids.ids,
            'default_body': body,
            'default_composition_mode': 'comment',
            'mark_so_as_sent': True,
            'default_subject': self.name + ' - ' + (self.state and dict(self._fields['state'].selection).get(self.state) or ''),
            'proforma': self.env.context.get('proforma', False),
            'force_email': True
        }
        return {
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'mail.compose.message',
            'views': [(compose_form_id, 'form')],
            'view_id': compose_form_id,
            'target': 'new',
            'context': ctx,
        }

    @api.onchange('type')
    def onchange_type(self):
        for record in self:
            now = fields.datetime.now()
            if record.type == 'week':
                date_start = datetime.combine(
                    ((now - timedelta(days=now.weekday() % 7))).date(), time.min)
                date_end = datetime.combine(
                    (date_start + timedelta(days=6)).date(), time.max)
            elif record.type == 'month':
                date_start = datetime.combine(
                    date(now.year, now.month, 1), time.min)
                date_end = datetime.combine(
                    date(now.year, now.month, calendar.monthrange(now.year, now.month)[1]), time.max)
            elif record.type == 'quarter':
                qmonth = [1, 4, 7, 10]
                date_start = now
                for i, v in enumerate(qmonth):
                    if (now.month-1)//3 == i:
                        date_start = datetime.combine(
                            date(now.year, qmonth[i], 1), time.min)
                        break
                date_end = datetime.combine(
                    (date_start + relativedelta(months=3, days=-1)).date(), time.max)
            elif record.type == 'year':
                date_start = datetime.combine(date(now.year, 1, 1), time.min)
                date_end = datetime.combine(date(now.year, 12, 31), time.max)
            else:
                date_start = datetime.combine(now.date(), time.min)
                date_end = datetime.combine(now.date(), time.max)
            record.date_start = date_start.replace(tzinfo=UTC)
            record.date = date_end.replace(tzinfo=UTC)

    @api.onchange('project_id', 'date_start', 'date')
    def rebuild_description(self):
        for record in self:
            if record.project_id and record.date_start and record.date:
                record.description = ''

    def print_report(self):
        for record in self:
            if record.project_id and record.date_start and record.date:
                record.description = record._build_description(
                    record.project_id)

    @api.model
    def _build_description(self, project_id):
        res = super(ProjectUpdate, self)._build_description(project_id)
        template_id = self.env.ref(
            'cc1_project.project_update_default_description')
        if template_id:
            template_values = self._get_template_values(project_id)
            #
            report_data = {
                'done_tasks_count': 0,
                'all_task_count': 0,
                'project_progress_done_tasks_count': 0,
                'project_progress_all_task_count': 0,
                'time_to_completed_tasks': 0,
                'time_to_expected_completion': 0,
                'issue_count': 0,
                'all_issue_count': 0,
            }
            for key, vals in report_data.items():
                report_data[key] = template_values['cc1'][key]

            if self.exists():
                self.report_data = json.dumps(report_data)

            res = self.env['ir.qweb']._render('cc1_project.project_update_default_description', template_values)
        return res

    def project_update_track_change(self, model, date_end, stage_ids, domain_task):
        objects = self.env[model]
        object_ids = objects.search(domain_task)
        for object in object_ids:
            tracks = self.env['mail.tracking.value'].search(self._domain_track_change(
                model, date_end) + [('mail_message_id.res_id', '=', object.id)], order="create_date DESC", limit=1)
            if tracks.new_value_integer in stage_ids:
                objects |= object
        return objects

    def _domain_track_change(self, model, date):
        return [
            ('field_id.name', '=', 'stage_id'),
            ('mail_message_id.model', '=', model),
            ('mail_message_id.date', '<=', date),
        ]

    def cc1_project_update_data_report(self, project_id):
        # List all dict for a report
        cc1_data = {
            'done_tasks_count': 0,
            'all_task_count': 0,
            'project_progress_done_tasks_count': 0,
            'project_progress_all_task_count': 0,
            'time_to_completed_tasks': 0,
            'time_to_expected_completion': 0,
            'issue_count': 0,
            'all_issue_count': 0,
            'tree_task': [],
            'project_name': '',
            'author': self.env.user.name,
            'report_date': ''
        }
        if not project_id:
            return cc1_data
        # Date End To Datetime
        date_start = self.date_start
        date_end = self.date

        # Original Tasks | 1
        domain_task = [('project_id', '=', project_id.id),
                       ('project_issue_id', '=', False),
                       ('project_type', '=', 'project_task')]

        stage_all = project_id.type_ids
        # total
        stage_total_ids = stage_all.filtered(
            lambda o: o.state not in ['cancelled', 'exception', False]).ids
        all_task_with_subtask = self.project_update_track_change(
            'project.task', date_end, stage_total_ids, domain_task)
        all_task = all_task_with_subtask.filtered(lambda o: not o.parent_id)

        # done
        done_tasks = all_task.filtered(lambda o: o.stage_id.state == 'done')

        cc1_data.update({
            'done_tasks_count': len(done_tasks),
            'all_task_count': len(all_task),
        })
        # 2

        # domain = [('date_end', '<=', date_end)]
        progress_all_task = all_task.filtered(lambda o: o.date_end <= date_end)
        progress_done_task = progress_all_task.filtered(
            lambda o: o.stage_id.state == 'done')

        cc1_data.update({
            'project_progress_done_tasks_count': len(progress_done_task),
            'project_progress_all_task_count': len(progress_all_task),
        })

        # 3
        data = {
            'done_tasks_done_finished_time': 0,
            'inprogress_tasks_done_finished_time': 0,
            'done_tasks_guess_finished_time': 0,
            'inprogress_tasks_guess_finished_time': 0
        }

        for item in progress_done_task:
            if item.date_finished and item.date_start and item.date_finished > item.date_start:
                data['done_tasks_done_finished_time'] += calculation_datetime_length(
                    self, item.date_start, item.date_finished)
            if item.date_end and item.date_start and item.date_end > item.date_start:
                data['done_tasks_guess_finished_time'] += calculation_datetime_length(
                    self, item.date_start, item.date_end)

        current_datetime = fields.Datetime.now()
        for item in (progress_all_task - progress_done_task):
            if item.date_start and current_datetime > item.date_start:
                data['inprogress_tasks_done_finished_time'] += calculation_datetime_length(
                    self, item.date_start, current_datetime)
            if item.date_end and item.date_start and item.date_end > item.date_start:
                data['inprogress_tasks_guess_finished_time'] += calculation_datetime_length(
                    self, item.date_start, item.date_end)

        cc1_data.update({
            'time_to_completed_tasks': round_value(self, data['done_tasks_done_finished_time']) + round_value(self, data['inprogress_tasks_done_finished_time']),
            'time_to_expected_completion': round_value(self, data['done_tasks_guess_finished_time']) + round_value(self, data['inprogress_tasks_guess_finished_time'])
        })

        # 4
        domain_issue = [
            ('project_id', '=', project_id.id),
            ('task_id.project_type', '=', 'project_task'),
            ('date_open', '<=', date_end)
        ]
        all_issue = self.project_update_track_change(
            'project.issue', date_end, stage_total_ids, domain_issue)
        issue_process = all_issue.filtered(
            lambda o: o.stage_id.state != 'done')

        cc1_data.update({
            'issue_count': len(issue_process),
            'all_issue_count': len(all_issue),
        })
        # 5 + 6

        task_process = all_task_with_subtask.filtered(
            lambda o: o.date_end <= date_end and o.stage_id.state != 'done')
        tree_task = self.convert_list_tree(
            (task_process | issue_process.mapped('task_id')), issue_process)
        cc1_data.update({
            'tree_task': tree_task,
            'project_name': project_id.name,
            'report_date': format_date(self.env, date_end)
        })

        return cc1_data

    def update_index_sort(self, tree=[], result=[], index=0, padding=0):
        if not len(tree):
            return []
        else:
            tree.sort(key=lambda o: o['date_deadline'])
            for item in tree:
                index += 1
                result.append(
                    {'id': item['id'], 'data': item, 'index': index, 'padding': padding})
                childs = self.update_index_sort(
                    item['children'], [], index, padding + 15)
                result.extend(childs)
                index = len(result) and result[-1]['index'] or 0
            return result

    def convert_list_tree(self, task_ids, issues):
        map = dict()
        list_task, roots = list(), list()

        for index, task in enumerate(task_ids):
            map[task.id] = index
            data = {
                'obj': task,
                'id': task.id,
                'name': task.name,
                'parent_id': task.parent_id and (task.parent_id.id, task.parent_id.name),
                'user_id':  task.user_id and (task.user_id.id, task.user_id.name),
                'creator_id':  task.creator_id and (task.creator_id.id, task.creator_id.name),
                'date_deadline': task.date_deadline and format_date(self.env, task.date_deadline) or '',
                'date_end': task.date_deadline,
                'children': [],
                'is_issue': False
            }
            for issue in issues.filtered(lambda o: o.task_id.id == task.id).sorted(lambda o: o.create_date):
                issue_data = {
                    'obj': issue,
                    'id': issue.id,
                    'name': issue.name,
                    'parent_id': (task.id, task.name),
                    'user_id': issue.user_id and (issue.user_id.id, issue.user_id.name),
                    'creator_id':  issue.creator_id and (issue.creator_id.id, issue.creator_id.name),
                    'date_deadline': issue.date_closed and format_date(self.env, issue.date_closed) or '',
                    'date_end': issue.date_closed,
                    'children': [],
                    'is_issue': True
                }
                for solving in issue.task_ids.sorted(lambda o: o.date_deadline):
                    issue_data['children'].append({
                        'obj': solving,
                        'id': solving.id,
                        'name': solving.name,
                        'parent_id': (issue.id, issue.name),
                        'user_id': solving.user_id and (solving.user_id.id, solving.user_id.name),
                        'creator_id':  solving.creator_id and (solving.creator_id.id, solving.creator_id.name),
                        'date_deadline': solving.date_deadline and format_date(self.env, solving.date_deadline) or '',
                        'date_end': solving.date_deadline,
                        'children': [],
                        'is_issue': False
                    })
                data['children'].append(issue_data)

            list_task.append(data)

        for index, value in enumerate(list_task):
            if value['parent_id']:
                if value['parent_id'][0] in map:
                    list_task[map[value['parent_id'][0]]
                              ]['children'].insert(0, value)
                else:
                    roots.append(value)
            else:
                roots.append(value)
        return self.update_index_sort(roots, [])

    @api.model
    def _get_template_values(self, project_id):
        res = super(ProjectUpdate, self)._get_template_values(project_id)
        cc1_vals = {
            'cc1': self.cc1_project_update_data_report(project_id),
            'format_date': format_date,
            'current_record': self,
            'current_time': fields.Datetime.now(),
            'precision': self.env['decimal.precision'].precision_get('Project Update'),
            # 'timezone_conversion': timezone_conversion
        }
        previous_report_data = self.search([('date', '<=', self.date_start), (
            'project_id', '=', project_id and project_id.id or False), ('state', '=', 'confirm')], order='id DESC', limit=1)
        if project_id and previous_report_data and previous_report_data.report_data:
            res.update({'previous_report_data': json.loads(
                previous_report_data.report_data)})
        else:
            res.update({'previous_report_data': {
                'done_tasks_count': 0,
                'all_task_count': 0,
                'project_progress_done_tasks_count': 0,
                'project_progress_all_task_count': 0,
                'time_to_completed_tasks': 0,
                'time_to_expected_completion': 0,
                'issue_count': 0,
                'all_issue_count': 0,
            }})
        res.update(cc1_vals)
        return res
