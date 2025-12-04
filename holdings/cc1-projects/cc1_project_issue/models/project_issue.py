import logging
import json
import ast
from odoo import fields, models, api, _, SUPERUSER_ID
from odoo.addons.xb_base.exceptions import ValidationError
from datetime import datetime, timedelta
from odoo.osv.expression import OR, AND

_logger = logging.getLogger(__name__)


class ProjectIssue(models.Model):
    _inherit = 'project.issue'

    @api.model
    def _get_stage_id_domain(self):
        """Return domain based on the type selected."""
        return [('project_ids', '=', self.env.ref('cc1_project_issue.project_project_issue').id)]
    
    date_start = fields.Datetime('Starting Date', index=True, copy=True)
    date_end = fields.Datetime('Ending Date', index=True, copy=True)
    # Date -> datetime
    date_deadline = fields.Datetime('Deadline')
    rel_stage_closed = fields.Boolean(
        string="Is Closed Stage", related="stage_id.is_closed", store=True)
    stage_id = fields.Many2one('project.task.type', string='Stage', tracking=True, index=True,
                               domain=lambda self: self._get_stage_id_domain(),
                                copy=False,
                               group_expand='_read_group_stage_ids')
    stage_state = fields.Selection(lambda self: self._get_states(),string="Stage State", related="stage_id.state", store=True)

    analytic_account_id = fields.Many2one(
        'account.analytic.account', string="Project")
    proposal = fields.Text()
    code = fields.Char(string="Code")
    assigned_by_leader = fields.Text()
    approver_id = fields.Many2one('res.users', string="Approver", tracking=True)
    resolve_approver_id = fields.Many2one(
        'res.users', string="Resolve Approver", tracking=True)
    can_transfer_to_task = fields.Boolean(
        related='stage_id.issue_can_transfer_to_task')
    category_id = fields.Many2one('project.issue.category', string="Category")
    report_to_ids = fields.Many2many('res.partner', 'issue_report_to_partner_rel', 'issue_id', 'partner_id',
                                     string="Report To", check_company=True)  # Remove 'required' option on TAR-0000001172
    parent_id = fields.Many2one('project.issue', string="Parent Issue", tracking=True)
    progress_checklist = fields.Text(
        'Progress Checklist', compute="_compute_progress_checklist")
    allow_next_stage_user_ids = fields.Many2many(
        'res.users',
        'project_issue_allow_next_stage_user',
        'issue_id',
        'user_id',
        string='Allow Next Stage User',
        compute='_compute_allow_next_stage_user',
    )
    allow_next_stage_user = fields.Boolean(
        string='Allow Next Stage User', compute='_compute_allow_next_stage_user')
    move_stage_by_approver_only = fields.Boolean(
        string='Move stage by approver only', compute='_compute_allow_next_stage_user')
    is_error = fields.Boolean(
        default=False, string="Is Error", compute="_compute_error", store=False)
    text_error = fields.Text(
        string="Text Error", compute="_compute_error", store=False)
    is_done = fields.Boolean(
        string="Is Done", compute='_compute_issue_stage_state', store=True)
    is_readonly_basic_info = fields.Boolean(
        string="Is Readonly Basic Info", compute='_compute_issue_stage_state', store=True)

    is_readonly_done_date = fields.Boolean(
        string='Readonly Done Date', compute='_compute_readonly_done_date')
    parent_path = fields.Char(index=True)
    level_tree = fields.Integer('Level', compute="_compute_level_tree")
    due_warning = fields.Selection(selection=[('soon_due', 'Soon Due'), ('overdue', 'OverDue')], string='Due Warning',
                                   compute="_compute_due_warning", search="_search_due_warning", store=False)
    remaning_duration = fields.Char(
        'Remaning Duration', compute="_compute_remaing_duration", store=False)
    _domain_partner_as_internal_user = fields.Char(
        compute='_get_domain_partner_as_internal_user', store=True)
    is_internal_project = fields.Boolean(
        related='project_id.is_internal_project', store=True)
    transferred_task_id = fields.Many2one('project.task')

    # xb_project
    supporter_ids = fields.Many2many('res.partner', 'project_issue_supporter_rel',
                                     'issue_id', 'partner_id', string="Supporters", tracking=True)
    # 'date_finished' may not be used in the future, move from 'project_native' to be here
    date_finished = fields.Datetime('Done Date')

    # xb_project_task_team
    team_id = fields.Many2one('project.task.team', string="Team", tracking=True)

    is_late = fields.Boolean(compute="_compute_issue_late",
                             search='_search_issue_is_late', string="Overdue")
    # No more default
    user_id = fields.Many2one(default=False)

    @api.model
    def default_get(self, default_fields):
        res = super(ProjectIssue, self).default_get(default_fields)
        search_domain = [('project_ids', '=', self.env.ref('cc1_project_issue.project_project_issue').id)]
        project_task_type_id = self.env['project.task.type'].search(
            search_domain, limit=1)
        res.update({'stage_id': project_task_type_id.id})
        return res


    def _search_issue_is_late(self, operator, value):
        res = []
        assert operator in ('=', '!=', '<>') and value in (
            True, False), 'Operation not supported'
        if (operator == '=' and value is True) or (operator in ('<>', '!=') and value is False):
            search_operator = 'in'
        else:
            search_operator = 'not in'
        datetime_today = fields.Datetime.to_string(datetime.today())
        self.flush_model(['date_deadline', 'date_finished'])
        sql = """
            SELECT id
            FROM project_issue
            WHERE active = True AND date_deadline IS NOT NULL AND ((date_finished IS NULL AND %s > date_deadline) OR (date_finished IS NOT NULL AND date_finished > date_deadline))
        """
        self.env.cr.execute(sql, (datetime_today,))
        task_ids = self.env.cr.fetchall()
        res.append(('id', search_operator, task_ids))
        return res

    @api.depends('date_deadline')
    def _compute_issue_late(self):
        now = fields.Datetime.now()
        for record in self:
            if record.date_deadline:
                if record.date_finished and record.date_finished > record.date_deadline:
                    record.is_late = True
                elif now > record.date_deadline:
                    record.is_late = True

    @api.model
    def _read_group_stage_ids(self, stages, domain, order):
        search_domain = [('id', 'in', stages.ids)]
       
        search_domain = ['|', ('project_ids', '=', self.env.ref('cc1_project_issue.project_project_issue').id)] + search_domain
       
        stage_ids = stages._search(
            search_domain, order=order, access_rights_uid=SUPERUSER_ID)
        return stages.browse(stage_ids)

    def _compute_solving_issue(self):
        for record in self:
            done = len(record.task_ids.filtered(
                lambda o: o.stage_id and o.stage_id.state == 'done'))
            total = len(record.task_ids)
            record.display_solving = '%d/%d' % (done, total)

    @api.onchange('project_id')
    def _onchange_issue_project(self):
        self.analytic_account_id = self.project_id.analytic_account_id

    @api.onchange('team_id')
    def _onchange_issue_project(self):
        if self.team_id and self.team_id.manager_id:
            self.user_id = self.team_id.manager_id

    @api.model_create_multi
    def create(self, vals_list):
        issues = super(ProjectIssue, self).create(vals_list)
        for idx, issue in enumerate(issues):
            issue._update_issue_code_sequence()
            issue._add_followers(vals_list[idx])
        return issues

    def _update_issue_code_sequence(self, force_update=False):
        if self.code and not force_update:
            return
        new_sequence = False
        if self.project_id and self.project_id.issue_sequence_rule_id:
            new_sequence = self.project_id.issue_sequence_rule_id.next_by_id()
        else:
            new_sequence = self.env['ir.sequence'].next_by_code('project.issue')
        self.write({'code': new_sequence})

    def write(self, vals):
        result = super(ProjectIssue, self).write(vals)
        self._add_followers(vals)
        return result

    def _add_followers(self, vals):
        new_subscribers = []
        if vals.get('user_id', False):
            user = self.env['res.users'].browse(vals.get('user_id'))
            new_subscribers += user.partner_id.ids
        if vals.get('solver_ids', False):
            users = self.env['res.users'].browse(vals.get('solver_ids')[0][-1])
            new_subscribers += users.mapped('partner_id').ids
        if vals.get('creator_id', False):
            new_subscribers += [vals.get('creator_id')]
        if vals.get("approver_id", False):
            user = self.env['res.users'].sudo().browse(vals.get('approver_id'))
            new_subscribers += user.partner_id.ids
        if vals.get("resolve_approver_id", False):
            user = self.env['res.users'].sudo().browse(
                vals.get('resolve_approver_id'))
            new_subscribers += user.partner_id.ids
        if vals.get("report_to_ids", False):
            new_subscribers += [vals.get("report_to_ids", False)[0][-1]]
        if new_subscribers:
            self.message_subscribe(partner_ids=new_subscribers)

    # Internal user domain for partner fields

    @api.depends('is_internal_project')
    def _get_domain_partner_as_internal_user(self):
        internal_group_id = self.env['ir.model.data'].sudo(
        )._xmlid_to_res_id('base.group_user')
        for rec in self:
            if rec.is_internal_project:
                rec._domain_partner_as_internal_user = json.dumps(
                    [('user_ids.groups_id', 'in', internal_group_id)])
            else:
                rec._domain_partner_as_internal_user = '[]'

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
            if not record.date_finished and record.stage_id and record.stage_id.state not in ['done', 'cancelled', 'exception'] and \
                    record.date_deadline > fields.Datetime.now() and record.date_deadline + timedelta(days=record.project_id.due_warning) <= fields.Datetime.now():

                record.due_warning = 'soon_due'
            if not record.date_finished and record.stage_id and record.stage_id.state not in ['cancelled', 'exception'] and record.date_deadline <= fields.Datetime.now():
                record.due_warning = 'overdue'

    @api.depends('stage_id', 'stage_id.state')
    def _compute_issue_stage_state(self):
        for rec in self:
            rec.is_done = rec.stage_id and rec.stage_id.state == 'done' or False
            rec.is_readonly_basic_info = rec.stage_id.state and rec.stage_id.state != 'draft' or False

    @api.depends('create_uid')
    def _compute_readonly_done_date(self):
        for record in self:
            if record.create_uid and record.create_uid.id == self.env.user.id:
                record.is_readonly_done_date = True

    @api.depends('parent_id')
    def _compute_level_tree(self):
        for record in self:
            record.level_tree = record.parent_path and (
                len(record.parent_path.split('/')) - 1) or 0

    @api.depends('user_id', 'team_id', 'team_id.member_ids', 'date_start', 'date_end', 'date_deadline', 'date_finished')
    def _compute_error(self):
        for record in self:
            is_error = False
            text_error = ''
            if not record.user_id:
                is_error = True
                text_error += _('   + Assigned to is required!<br/>')
            if record.user_id and record.user_id.id not in record.team_id.member_ids.ids:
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

    def _compute_progress_checklist(self):
        for record in self:
            record.progress_checklist = '☑ ' + \
                str(record.qty_done) + '/' + str(record.qty_total)

    def _get_issue_approver(self, approved_by='create_dept_director'):
        emp_domain = []
        if approved_by == 'create_dept_director':
            emp_domain = [
                ('user_id', '=', self.creator_id.user_ids.ids)
            ]
        elif approved_by == 'resolve_dept_director':
            emp_domain = [
                ('user_id', '=', self.user_id.id)
            ]
        employee = self.env['hr.employee'].search(emp_domain, limit=1)
        if employee:
            director = employee.department_id.manager_id.parent_id or employee.department_id.manager_id
            if director:
                return director.user_id
        return False

    @api.onchange('user_id')
    def _onchange_issue_user_approver(self):
        if self.user_id:
            self.resolve_approver_id = self._get_issue_approver(
                approved_by='resolve_dept_director')

    @api.onchange('creator_id')
    def _onchange_issue_creator_approver(self):
        if self.creator_id:
            self.approver_id = self._get_issue_approver(
                approved_by='create_dept_director')

    @api.depends('create_uid', 'user_id', 'creator_id', 'creator_id.user_ids', 'stage_id')
    def _compute_allow_next_stage_user(self):
        for record in self:
            user_ids = self.env['res.users']
            move_stage_by_approver_only = False

            if record.stage_id and record.stage_id.need_approved_by:
                approver = record._get_issue_approver(
                    approved_by=record.stage_id.need_approved_by)
                move_stage_by_approver_only = True
                if record.stage_id.need_approved_by == 'create_dept_director':
                    user_ids |= record.approver_id
                if record.stage_id.need_approved_by == 'resolve_dept_director':
                    user_ids |= record.resolve_approver_id
                if approver:
                    user_ids |= approver
            elif record.stage_id.issue_move_next_by_receiver:
                if record.user_id:
                    user_ids |= record.user_id
            else:
                # project manager
                if record.project_id.user_id:
                    user_ids |= record.project_id.user_id
                # Create UID
                if record.create_uid:
                    user_ids |= record.create_uid
                # # Assigned To
                # if record.user_id:
                #     user_ids |= record.user_id
                # # Assigned By
                # creator_user_ids = record.mapped('creator_id.user_ids')
                # if creator_user_ids:
                #     user_ids |= creator_user_ids
                # # Supporter Id
                # supporter_user_ids = record.mapped('supporter_ids.user_ids')
                # if supporter_user_ids:
                #     user_ids |= supporter_user_ids
            record.move_stage_by_approver_only = move_stage_by_approver_only
            if record.stage_id.state == 'done':
                record.allow_next_stage_user = False
            elif user_ids and self.env.user.id in user_ids.ids:
                record.allow_next_stage_user = True
            else:
                record.allow_next_stage_user = False
            record.allow_next_stage_user_ids = user_ids

    #  ooooooooooo ooooo  oooo oooo   oooo  oooooooo8 ooooooooooo ooooo  ooooooo  oooo   oooo oooooooo8
    #   888    88   888    88   8888o  88 o888     88 88  888  88  888 o888   888o 8888o  88 888
    #   888ooo8     888    88   88 888o88 888             888      888 888     888 88 888o88  888oooooo
    #   888         888    88   88   8888 888o     oo     888      888 888o   o888 88   8888         888
    #  o888o         888oo88   o88o    88  888oooo88     o888o    o888o  88ooo88  o88o    88 o88oooo888

    def _get_data_to_create_task(self):
        task_data = {
            'user_ids': [(6, 0, self.user_id.ids)],
            'creator_id': self.approver_id.partner_id.id,
            'name': self.name,
            'date_assign': self.date_open,
            'date_deadline': self.date_deadline,
            'analytic_account_id': self.analytic_account_id.id,
            'project_type': 'other_task',
            'team_id': self.team_id.id,
            'supporter_ids': [(6, 0, (self.solver_ids-self.user_id).mapped('partner_id.id'))],
            'report_to_ids': [(6, 0, self.report_to_ids.ids)],
            'project_issue_id': self.id
        }

        return task_data

    def _get_multi_level_control_task_receivers(self):
        employee = self.env['hr.employee'].search([
            ('user_id', '=', self.user_id.id)
        ], limit=1)
        users_level = []
        if employee:
            manager = employee.parent_id
            while manager:
                if manager.user_id:
                    users_level.append(manager.user_id)
                manager = manager.parent_id
        limit_level = self.analytic_account_id.issue_transfer_limit_employee_level if self.analytic_account_id else 1
        # if limit_level >= len(users_level):
        return [self.user_id] + users_level[:-limit_level]

    def set_next_stage_id(self):
        # return turn same ass project_issue_next_stage module, override cc1_project
        return self.env['project.task.type'].search_read([
            ('project_ids', '=', self.project_id.id)
        ], ['id', 'name'], order="sequence asc")

    def get_reverse_stage_id(self):
        # return turn same ass project_issue_next_stage module, override cc1_project
        return self.env['project.task.type'].search([
            ('project_ids', '=', self.project_id.id),
            ('sequence', '<', self.stage_id.sequence)
        ], order="sequence desc", limit=1)

    #        o       oooooooo8 ooooooooooo ooooo  ooooooo  oooo   oooo oooooooo8
    #       888    o888     88 88  888  88  888 o888   888o 8888o  88 888
    #      8  88   888             888      888 888     888 88 888o88  888oooooo
    #     8oooo88  888o     oo     888      888 888o   o888 88   8888         888
    #   o88o  o888o 888oooo88     o888o    o888o  88ooo88  o88o    88 o88oooo888

    def action_generate_multi_level_control_task(self):
        if not self.user_id:
            raise ValidationError(
                _('Receiver is missing, can not transfer issue to tasks'))
        receivers = self._get_multi_level_control_task_receivers()
        base_task_data = self._get_data_to_create_task()
        project_id = self.project_id.id or self.env['ir.model.data']._xmlid_to_res_id(
            'cc1_project_issue.project_project_issue')
        if self.stage_id and self.stage_id.issue_transfer_task_to_project_id:
            project_id = self.stage_id.issue_transfer_task_to_project_id.id
        base_task_data['project_id'] = project_id
        TaskEnv = self.env['project.task'].sudo().with_context(
            default_project_id=project_id)
        transferred_task = False
        receivers.reverse()
        for receiver in receivers:
            new_task_data = dict(base_task_data)
            new_task_data['user_ids'] = [(6, 0, receiver.ids)]
            new_task_data['parent_id'] = transferred_task and transferred_task.id or False
            transferred_task = TaskEnv.create(new_task_data)
        if transferred_task:
            self.write({'transferred_task_id': transferred_task.id})
        return True

    def open_tasks(self):
        action = self.env['ir.actions.act_window'].with_context(active_id=self.project_id.id)._for_xml_id('project.act_project_project_2_project_task_all')
        context = action['context'].replace('active_id', str(self.project_id.id))
        context = ast.literal_eval(context)
        context.update({
            'search_default_project_id': self.project_id.id,
            'default_project_id': self.project_id.id,
            'default_analytic_account_id': self.analytic_account_id.id,
            'default_project_issue_id': self.id,
            'active_id': self.project_id.id,
            'active_ids': [self.project_id.id],
        })
        action['context'] = context
        action['domain'] = [('project_issue_id', '=', self.id)]
        return action

    def refuse_to_previous_stage(self):
        action = self.open_next_stage()
        stage_id = self.stage_id.issue_refuse_move_to_stage_id.id or self.get_reverse_stage_id().id
        action['context'].update({
            'default_new_stage_id': stage_id,
            'default_is_refuse': True
        })
        return action

    def get_next_stage_id(self):
        self.ensure_one()
        if len(self.stage_id.issue_move_to_stage_ids) == 1:
            return self.stage_id.issue_move_to_stage_ids.id
        return super().get_next_stage_id()

    def approve_to_next_stage(self):
        if self.env.user not in self.allow_next_stage_user_ids:
            raise ValidationError(_('You are not allow to approve this issue'))
        if len(self.stage_id.issue_move_to_stage_ids) > 1:
            return self.open_next_stage()
        return self.issue_move_next_stage()

    def issue_move_next_stage(self):
        self.ensure_one()
        if len(self.stage_id.issue_move_to_stage_ids) > 1:
            return self.open_next_stage()
        next_stage_id = self.get_next_stage_id()
        if next_stage_id:
            next_stage = self.env['project.task.type'].browse(next_stage_id)
            if next_stage.state == 'done':
                return self.open_next_stage()
            self.write({'stage_id': next_stage_id})