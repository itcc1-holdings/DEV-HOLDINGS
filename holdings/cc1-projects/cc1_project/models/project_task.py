# -*- coding: utf-8 -*-
import re
import json
from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from odoo.addons.project.models.project_task import Task
from ast import literal_eval
from datetime import timedelta
from odoo import Command


@api.model
def default_get(self, default_fields):
    vals = super(Task, self).default_get(default_fields)

    if 'repeat_until' in default_fields:
        vals['repeat_until'] = fields.Date.today() + timedelta(days=7)

    if 'partner_id' in vals and not vals['partner_id']:
        # if the default_partner_id=False or no default_partner_id then we search the partner based on the project and parent
        project_id = vals.get('project_id')
        parent_id = vals.get('parent_id', self.env.context.get('default_parent_id'))
        if project_id or parent_id:
            partner_id = self._get_default_partner_id(
                project_id and self.env['project.project'].browse(project_id),
                parent_id and self.env['project.task'].browse(parent_id)
            )
            if partner_id:
                vals['partner_id'] = partner_id
    project_id = vals.get('project_id', self.env.context.get('default_project_id'))
    # add sudo
    if project_id:
        project = self.env['project.project'].sudo().browse(project_id)
        if project.apply_default_task_analytic_from_project and project.analytic_account_id:
            vals['analytic_account_id'] = project.analytic_account_id.id
    elif 'default_user_ids' not in self.env.context and 'user_ids' in default_fields:
        user_ids = vals.get('user_ids', [])
        user_ids.append(Command.link(self.env.user.id))
        vals['user_ids'] = user_ids

    return vals
Task.default_get = default_get


class ProjectTask(models.Model):
    _inherit = 'project.task'
    _parent_store = True

    date_deadline = fields.Datetime('Deadline', required=False, compute="_compute_date_deadline", store=True)
    date_start = fields.Datetime('Starting Date', index=True, copy=True)
    date_end = fields.Datetime('Ending Date', index=True, copy=True)
    rel_stage_closed = fields.Boolean(
        string="is_closed_stage", related="stage_id.is_closed")
    # Remove 'required' option on TAR-0000001172
    creator_id = fields.Many2one(
        'res.partner', string='Assigned By', check_company=True)
    report_to_ids = fields.Many2many('res.partner', 'task_report_to', 'task_id', 'partner_id',
                                     string="Report To", check_company=True)  # Remove 'required' option on TAR-0000001172

    progress_checklist = fields.Text(
        'Progress Checklist', compute="_compute_progress_checklist")
    project_type = fields.Selection([
        ('other_task', 'Other Task'),
        ('project_task', 'Project Task')
    ], string="Task Type", default="project_task")
    allow_next_stage_user_ids = fields.Many2many('res.users',
                                                 'project_task_allow_next_stage_user',
                                                 'task_id',
                                                 'user_id',
                                                 string='Allow Next Stage User',
                                                 compute='_compute_allow_next_stage_user_ids',
                                                 store=True)
    allow_next_stage_user = fields.Boolean(
        string='Allow Next Stage User', compute='_compute_allow_next_stage_user')
    is_readonly_done_date = fields.Boolean(
        string='Readonly Done Date', compute='_compute_readonly_done_date')
    subtask_done_count = fields.Integer(
        "Sub-task Done Count", compute='_compute_subtask_done_count')
    issue_ids = fields.One2many('project.issue', 'task_id', string="Issues")
    count_done_issues = fields.Integer(
        string='Done Issues', compute='_compute_count_project_issues', readonly=True)
    display_issue = fields.Html(
        'Display issue', compute="_compute_display_issue")

    is_error = fields.Boolean(
        default=False, string="Is Error", compute="_compute_error", store=False)
    text_error = fields.Text(
        string="Text Error", compute="_compute_error", store=False)

    parent_path = fields.Char(index=True)
    level_tree = fields.Integer('Level', compute="_compute_level_tree")
    due_warning = fields.Selection(selection=[('soon_due', 'Soon Due'), ('overdue', 'OverDue')], string='Due Warning',
                                   compute="_compute_due_warning", search="_search_due_warning", store=False)
    is_late = fields.Boolean(string="Overdue")
    remaning_duration = fields.Char(
        'Remaning Duration', compute="_compute_remaing_duration", store=False)
    other_attachment_ids = fields.Many2many(
        'ir.attachment', string="Orther Attachments", compute="_compute_attachment_ids")
    _domain_partner_as_internal_user = fields.Char(
        compute='_get_domain_partner_as_internal_user', store=True)
    is_internal_project = fields.Boolean(
        related='project_id.is_internal_project', store=True)
    # override default
    # company_id = fields.Many2one('res.company', default=lambda self: self._default_company_id())
    wbs_number = fields.Char(string='WBS Number')
    mail_template_id = fields.Many2one('mail.template', related='stage_id.mail_template_id')

    # @api.model
    # def _default_company_id(self):
    #     if self._context.get('default_project_id'):
    #         return self.env['project.project'].sudo().browse(self._context['default_project_id']).company_id
    #     return super()._default_company_id()
    #
    #     ooooooo   oooo   oooo ooooooooo   ooooooooooo oooooooooo   oooooooo8
    #   o888   888o  8888o  88   888    88o  888    88   888    888 888
    #   888     888  88 888o88   888    888  888ooo8     888oooo88   888oooooo
    #   888o   o888  88   8888   888    888  888    oo   888                888
    #     88ooo88   o88o    88  o888ooo88   o888ooo8888 o888o       o88oooo888
    #

    # Override
    @api.depends('project_id.analytic_account_id', 'project_id.apply_default_task_analytic_from_project')
    def _compute_analytic_account_id(self):
        for task in self:
            task.analytic_account_id = task.project_id.apply_default_task_analytic_from_project and task.project_id.analytic_account_id or False

    # Internal user domain for partner fields
    @api.depends('is_internal_project')
    def _get_domain_partner_as_internal_user(self):
        internal_group_id = self.env['ir.model.data'].sudo()._xmlid_to_res_id(
            'base.group_user')
        for rec in self:
            if rec.is_internal_project:
                rec._domain_partner_as_internal_user = json.dumps(
                    [('user_ids.groups_id', 'in', internal_group_id)])
            else:
                rec._domain_partner_as_internal_user = '[]'

    def _search_due_warning(self, operator, value):
        assert operator in ('=', '!=') and value in (
            'overdue', 'soon_due', False, True), 'Operation not supported'
        if value in (False, True):
            return [(0, '=', 1)]
        if self._context.get('active_id', False):
            project = self.env['project.project'].browse(
                [self._context.get('active_id')])
            if (operator == '=' and value == 'soon_due') or (operator == '!=' and value == 'overdue'):
                task_ids = self.search_read([
                    ('project_id', '=', project.id),
                    ('date_finished', '=', False),
                    ('stage_id.state', 'not in', [
                     'done', 'cancelled', 'exception']),
                    ('date_deadline', '!=', False),
                    ('date_deadline', '>', fields.Datetime.now()),
                    ('date_deadline', '<=', (fields.Datetime.now() +
                     timedelta(days=project.due_warning)))
                ], ['id'])
            else:
                task_ids = self.search_read([
                    ('project_id', '=', project.id),
                    ('date_finished', '=', False),
                    ('stage_id.state', 'not in', ['cancelled', 'exception']),
                    ('date_deadline', '!=', False),
                    ('date_deadline', '<=', fields.Datetime.now()),
                ], ['id'])
            return [('id', 'in', [task['id'] for task in task_ids])]
        else:
            domain = []
            if self._context.get('default_project_type', False):
                domain.append(
                    ('project_type', '=', self._context.get('default_project_type')))

            if (operator == '=' and value == 'soon_due') or (operator == '!=' and value == 'overdue'):
                domain.extend([
                    ('date_finished', '=', False),
                    ('stage_id.state', 'not in', [
                     'done', 'cancelled', 'exception']),
                    ('date_deadline', '!=', False),
                    ('date_deadline', '>', fields.Datetime.now()),
                ])
                all_task = self.search(domain)
                all_task.filtered(lambda o: o.date_deadline <= fields.Datetime.now(
                ) + timedelta(days=o.project_id.due_warning))
                return [('id', 'in', all_task.ids)]
            else:
                domain.extend([
                    ('date_finished', '=', False),
                    ('stage_id.state', 'not in', ['cancelled', 'exception']),
                    ('date_deadline', '!=', False),
                    ('date_deadline', '<=', fields.Datetime.now()),
                ])
                task_ids = self.search_read(domain, ['id'])
                return [('id', 'in', [task['id'] for task in task_ids])]

    @api.depends('date_deadline', 'date_finished')
    def _compute_due_warning(self):
        for record in self:
            due_warning = False
            if not record.date_finished and record.stage_id and record.stage_id.state not in ['done', 'cancelled', 'exception'] and \
                    record.date_deadline and record.date_deadline > fields.Datetime.now() and record.date_deadline + timedelta(days=record.project_id.due_warning) <= fields.Datetime.now():

                due_warning = 'soon_due'
            if not record.date_finished and record.stage_id and record.stage_id.state not in ['cancelled', 'exception'] and record.date_deadline and record.date_deadline <= fields.Datetime.now():
                due_warning = 'overdue'
            record.due_warning = due_warning
    # def _compute_attachment_ids(self):
    #     for task in self:
    #         attachments = self.env['ir.attachment'].search(
    #             [('res_id', '=', task.id), ('res_model', '=', 'project.task')]).ids
    #         message_attachment_ids = task.mapped(
    #             'message_ids.attachment_ids').ids
    #         task.attachment_ids = list(
    #             set(attachments) - set(message_attachment_ids))
    #         task.other_attachment_ids = task.mapped(
    #             'message_ids.attachment_ids').ids

    def _compute_attachment_ids(self):
        for task in self:
            attachment_ids = self.env['ir.attachment'].search(
                task._get_attachments_search_domain()).ids
            message_attachment_ids = task.mapped(
                'message_ids.attachment_ids').ids
            task.attachment_ids = [
                (6, 0, list(set(attachment_ids) - set(message_attachment_ids)))]
            task.other_attachment_ids = task.mapped(
                'message_ids.attachment_ids').ids

    @api.depends('date_deadline', 'date_finished')
    def _compute_remaing_duration(self):
        for record in self:
            if record.stage_id and record.stage_id.state == 'done' and record.date_finished:
                duration = record.date_deadline and (
                    record.date_deadline - record.date_finished).total_seconds() / 86400 or 0
            else:
                duration = record.date_deadline and (
                    record.date_deadline - fields.Datetime.now()).total_seconds() / 86400 or 0

            precision = self.env['decimal.precision'].precision_get(
                'Task Durattion')
            duration = precision and round(
                duration, precision) or round(duration)
            if duration >= 0:
                record.remaning_duration = '{0} '.format(
                    duration) + (duration > 1 and _(' Days') or _('Day'))
            else:
                record.remaning_duration = '{0} '.format(
                    duration) + (duration < -1 and _(' Days') or _('Day'))

    @api.depends('parent_id')
    def _compute_level_tree(self):
        for record in self:
            record.level_tree = record.parent_path and (
                len(record.parent_path.split('/')) - 1) or 0

    @api.depends('user_ids', 'team_id', 'team_id.member_ids', 'date_start', 'date_end', 'date_deadline', 'date_finished')
    def _compute_error(self):
        for record in self:
            is_error = False
            text_error = ''
            if not record.user_ids:
                is_error = True
                text_error += _('   + Assigned to is required!<br/>')
            if record.user_ids and (record.user_ids - record.team_id.member_ids):
                is_error = True
                text_error += _(
                    '   + Assigned to not valid! You must be a team member or project member<br/>')
            if record.date_start and record.date_deadline and record.date_start > record.date_deadline:
                is_error = True
                text_error += _('   + Date Start cannot be greater than Deadline!<br/>')
            if record.date_start and record.date_end and record.date_start > record.date_end:
                is_error = True
                text_error += _('   + Date Start cannot be greater than Date End!<br/>')
            if record.date_start and record.date_finished and record.date_start > record.date_finished:
                is_error = True
                text_error += _('   + Date Start cannot be greater than Date Done!<br/>')
            record.is_error = is_error
            record.text_error = text_error

    def _compute_count_project_issues(self):
        super(ProjectTask, self)._compute_count_project_issues()
        for record in self:
            record.count_done_issues = len(record.issue_ids.filtered(
                lambda o: o.stage_id.state == 'done'))

    @api.constrains('stage_id')
    def _check_task_stage_id(self):
        for record in self:
            if record.stage_id and record.stage_id.state == 'review':
                tasks = record.child_ids.filtered(lambda o: not (
                    o.stage_id and o.stage_id.state in ['review', 'done', 'cancelled']))
                if len(tasks):
                    raise ValidationError(
                        _('Need to move sub-tasks to Review, Completed or Cancel status'))
                issues = record.issue_ids.filtered(lambda o: not (
                    o.stage_id and o.stage_id.state in ['review', 'done', 'cancelled']))
                if len(issues):
                    raise ValidationError(
                        _('Need to move issues to Review, Completed or Cancel status'))

    @api.depends('count_done_issues', 'count_done_issues')
    def _compute_display_issue(self):
        for record in self:
            record.display_issue = '<i class="fa fa-exclamation-triangle"/> %s/%s' % (
                record.count_done_issues, record.count_project_issues)

    @api.onchange('project_type')
    def onchange_project_type(self):
        warning_record = []
        for record in self:

            if record.subtask_count > 0:
                if record.project_type == 'other_task':
                    record.project_type = 'project_task'
                else:
                    record.project_type = 'other_task'
                warning_record.append(record.name)
                continue
            if record.project_type == 'other_task':
                project = self.env['project.project'].search(
                    [('project_type', '=', 'other_task')], limit=1)
                if not project:
                    raise UserError(_("Not found project with other task type!"))
                record.project_id = project and project.id or False
            else:
                record.project_id = self._context.get(
                    'default_project_id', False)
        if warning_record:
            return {'warning': dict({
                    'title': _('Warning'),
                    'message': _("You can not change a Project type.\nPlease Delete or Remove - sub tasks first")
                    })}

    def _compute_progress_checklist(self):
        for record in self:
            # record.progress_checklist = '☑ ' + \
            #     str(record.qty_done) + '/' + str(record.qty_total)
            record.progress_checklist = 0

    @api.depends('date_end')
    def _compute_date_deadline(self):
        for item in self:
            item.date_deadline = item.date_end

    def action_subtask(self):
        action = super(ProjectTask, self).action_subtask()
        ctx = self.env.context.copy()
        context = action['context']
        context['default_project_type'] = self.project_type
        context['readonly_project_id'] = True
        action['context'] = context
        return action

    def _track_subtype(self, init_values):
        self.ensure_one()
        if 'stage_id' in init_values and self.stage_id and self.stage_id.\
                sequence <= self.project_id.stage_sequence_create:  # start stage -> new
            return self.env.ref('project.mt_task_new')
        elif 'user_ids' in init_values and self.user_ids:  # assigned -> update
            return self.env.ref('cc1_project.mt_task_update')
        elif 'stage_id' in init_values and self.stage_id and self.stage_id. \
                sequence > self.project_id.stage_sequence_create:  # start stage -> update
            return self.env.ref('cc1_project.mt_task_update')
        return super(ProjectTask, self)._track_subtype(init_values)

    def check_current_user(self):
        return True

    @api.depends('create_uid', 'user_ids', 'creator_id', 'creator_id.user_ids')
    def _compute_allow_next_stage_user_ids(self):
        for record in self:
            user_ids = self.env['res.users']
            # project manager
            if record.project_id.user_id:
                user_ids |= record.project_id.user_id
            # Create UID
            if record.create_uid:
                user_ids |= record.create_uid
            # Assigned To
            if record.user_ids:
                user_ids |= record.user_ids
            # Assigned By
            creator_user_ids = record.mapped('creator_id.user_ids')
            if creator_user_ids:
                user_ids |= creator_user_ids
            # Supporter Id
            supporter_user_ids = record.mapped('supporter_ids.user_ids')
            if supporter_user_ids:
                user_ids |= supporter_user_ids

            record.allow_next_stage_user_ids = user_ids

    @api.depends_context('uid')
    @api.depends('allow_next_stage_user_ids')
    def _compute_allow_next_stage_user(self):
        for record in self:
            record.allow_next_stage_user = self.env.user in record.allow_next_stage_user_ids


    @api.depends('create_uid')
    def _compute_readonly_done_date(self):
        for record in self:
            if record.create_uid and record.create_uid.id == self.env.user.id:
                record.is_readonly_done_date = True
            else:
                record.is_readonly_done_date = False

    @api.depends('child_ids')
    def _compute_subtask_done_count(self):
        task_data = self.env['project.task'].read_group(
            [('parent_id', 'in', self.ids), ('stage_id.state', '=', 'done')], ['parent_id'], ['parent_id'])
        mapping = dict((data['parent_id'][0], data['parent_id_count'])
                       for data in task_data)
        for task in self:
            task.subtask_done_count = mapping.get(task.id, 0)

    # Task Forward
    # region functions

    def project_task_forward(self):
        res = {}
        task_id = self.env['project.task'].browse(
            self._context.get('active_id'))
        # Check List
        # checklist_ids = self.env['project.task.checklist']
        # instance_ids = self.env['checklist.task.instance']
        # for task_checklist_id in task_id.task_checklists:
        #     task_instance_ids = self.env['checklist.task.instance'].search([('res_id', '=', task_checklist_id.id),
        #                                                                     ('res_model', '=', 'project.task.checklist')])
        #     task_checklist_values = task_checklist_id.copy_data()[0]
        #     task_checklist_values.update({
        #         'init_checklist_task_intance': False,
        #         'task_id': False
        #     })
        #     new_task_checklist_id = self.env['project.task.checklist'].create(
        #         task_checklist_values)

        #     for item in task_instance_ids:
        #         task_instance_values = item.copy_data()[0]
        #         task_instance_values.update({
        #             'active': True,
        #             'res_id': new_task_checklist_id.id,
        #         })
        #         instance_ids |= self.env['checklist.task.instance'].create(
        #             task_instance_values)

        #     checklist_ids |= new_task_checklist_id

        # if checklist_ids:
        #     res.update({
        #         'task_checklists': [(6, 0, checklist_ids.ids)]
        #     })
        # if instance_ids:
        #     res.update({
        #         'checklist_task_instance_ids': [(6, 0, instance_ids.ids)]
        #     })
        # Special fields
        if task_id:
            res.update({
                'parent_id': task_id.id,
                'name': _('Fwd: %s') % task_id.name,
                'creator_id': task_id.user_ids and task_id.user_ids[0].partner_id and task_id.user_ids[0].partner_id.id or False
            })
        # Copy fields
        arr_fields = ['project_type', 'project_id', 'tag_ids', 'date_end', 'date_start',
                      'date_deadline', 'description']
        task_copy_data = task_id.copy_data()[0]
        for item in arr_fields:
            res.update({item: task_copy_data.get(item, False)})
        return res

    def project_task_forward_create_attachment(self):
        self.ensure_one()
        for attachment_id in self.parent_id.attachment_ids:
            attachment_values = attachment_id.copy_data()[0]
            del_arr = ['checksum', 'store_fname']
            for item in del_arr:
                del attachment_values[item]
            attachment_values.update({
                'res_id': self.id,
                'datas': attachment_id.datas
            })
            self.env['ir.attachment'].create(attachment_values)

    @api.model
    def default_get(self, default_fields):
        res = super(ProjectTask, self).default_get(default_fields)
        # res.update({
        #     'user_ids': False,
        #     'creator_id': self.env.user.partner_id and self.env.user.partner_id.id
        # })
        parent_task = res.get('parent_id', False) or self._context.get(
            'default_parent_id', False) or False
        if parent_task:
            parent_id = self.browse(parent_task)
            res.update({
                'creator_id': parent_id and parent_id.user_ids and parent_id.user_ids[0].partner_id and parent_id.user_ids[0].partner_id.id or False
            })

        if self._context.get('project_task_forward_signal', False) and not self._context.get('project_task_forward_missing_default_signal', False) and \
            self._context.get('active_model', False) and self._context.get('active_model') == 'project.task' and \
                self._context.get('active_id', False):
            new_vals = self.project_task_forward()
            res.update(new_vals)
        return res

    @api.model_create_multi
    def create(self, vals_list):
        # 'project_task_forward_missing_default_signal' --> Prevent callback of function 'project_task_forward' via default_get - missing values default
        res = super(ProjectTask, self.with_context(
            **{'project_task_forward_missing_default_signal': 1})).create(vals_list)
        has_forward_signal = self._context.get(
            'project_task_forward_signal', False)
        for t in res:
            t.message_subscribe(partner_ids=t.report_to_ids.ids)
            if has_forward_signal and t.parent_id and t.parent_id.attachment_ids:
                t.project_task_forward_create_attachment()
        res._generate_wbs_number()
        return res

    def _generate_wbs_number(self):
        for idx, task in enumerate(self):
            if task.parent_id:
                task.wbs_number = f"{task.parent_id.wbs_number or 0}.{len(task.parent_id.child_ids-self)+idx+1}"
            else:
                task.wbs_number = str(task._get_root_task_sequence())

    def _get_root_task_sequence(self):
        root_tasks = self.search([('parent_id', '=', False), ('project_id', '=', self.project_id.id)])
        return len(root_tasks)

    def write(self, vals):
        if vals.get('date_end', False) and not vals.get('date_deadline', False):
            vals.update({
                'date_deadline': vals.get('date_end')
            })
        reporters_have_change = vals.get('report_to_ids')
        result = super(ProjectTask, self).write(vals)
        if reporters_have_change:
            for res in self:
                res.message_subscribe(partner_ids=res.report_to_ids.ids)
        if 'parent_id' in vals:
            self._generate_wbs_number()

        return result

    def _get_main_responsible(self):
        return self.user_ids and self.user_ids[0] or False

    def _get_multi_level_control_task_receivers(self):
        user_id = self._get_main_responsible()
        if not user_id:
            return []
        employee = self.env['hr.employee'].search([
            ('user_id', '=', user_id.id)
        ], limit=1)
        users_level = []
        if employee:
            manager = employee.parent_id
            while manager:
                if manager.user_id:
                    users_level.append(manager.user_id)
                manager = manager.parent_id
        limit_level = self.project_id and self.project_id.analytic_account_id.issue_transfer_limit_employee_level if self.project_id.analytic_account_id else 1
        # if limit_level >= len(users_level):
        return users_level[:-limit_level]

    def _get_sort_wbs_function(self):
        def parse_wbs_key(task):
            # retrive wbs number 'x.x.x...'
            match = re.search(r'([\d.]+)', task.wbs_number or '', re.IGNORECASE)
            if match:
                # convert to integer typles
                return tuple(map(int, match.group(1).split('.')))
            return ()
        return parse_wbs_key

    def _reorder_for_gantt(self):
        return self.sorted(key=self._get_sort_wbs_function())

    #        o       oooooooo8 ooooooooooo ooooo  ooooooo  oooo   oooo oooooooo8
    #       888    o888     88 88  888  88  888 o888   888o 8888o  88 888
    #      8  88   888             888      888 888     888 88 888o88  888oooooo
    #     8oooo88  888o     oo     888      888 888o   o888 88   8888         888
    #   o88o  o888o 888oooo88     o888o    o888o  88ooo88  o88o    88 o88oooo888

    # region actions

    def show_project_task_forward(self):
        action = self.env.ref('project.action_view_task').read()[0]
        context = {}
        if action.get('context', False):
            context = literal_eval(action['context'])
        context.update({'project_task_forward_signal': 1})

        view_id = self.env.ref('project.view_task_form2')
        action.update({
            'context': context,
            'views': [[view_id.id, 'form']],
        })
        return action

    def action_show_project_issue(self):
        action = super(ProjectTask, self).action_show_project_issue()
        action['context'].update({
            'default_user_id': self.creator_id.user_ids and self.creator_id.user_ids[0].id,
            'default_analytic_account_id': self.analytic_account_id.id
        })
        return action

    def action_show_project_issue_2(self):  # Wizard action issue
        self.ensure_one()
        action = self.action_show_project_issue()
        action['name'] = 'Issues: ' + self.name
        action['target'] = 'new'
        action['views'] = [
            (self.env.ref('cc1_project.project_issue_wizard').id, 'tree'),
        ]
        action['context'].update({
            'create': False,
        })
        return action

    def action_generate_multi_level_control_task(self):
        self.ensure_one()
        if self.parent_id:
            raise ValidationError(_('Task already have parent task'))
        receivers = self._get_multi_level_control_task_receivers()
        project_id = self.project_id.id
        TaskEnv = self.env['project.task'].sudo().with_context(
            default_project_id=project_id)
        transferred_task = False
        receivers.reverse()
        for receiver in receivers:
            transferred_task = self.copy({
                'name': self.name,
                'user_ids': [(4, receiver.id)],
                'project_id': project_id,
                'parent_id': transferred_task and transferred_task.id or False
            })
        if transferred_task:
            self.write({'parent_id': transferred_task.id})
        return True

    def _send_mail_to_task(self):
        self.ensure_one()
        if not self.mail_template_id:
            return False
        self.mail_template_id.send_mail(self.id, email_layout_xmlid='mail.mail_notification_light')
        return True

    def action_resend_email(self):
        self.ensure_one()
        if not self.mail_template_id:
            raise ValidationError(_('No email template found'))
        self._send_mail_to_task()
        return True
