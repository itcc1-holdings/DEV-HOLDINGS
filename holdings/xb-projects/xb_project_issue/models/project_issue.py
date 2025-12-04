from odoo import api, fields, models, tools, _, SUPERUSER_ID
from odoo.addons.xb_base.exceptions import ValidationError
from odoo.exceptions import AccessError
from odoo.tools.safe_eval import safe_eval
from odoo.addons import decimal_precision as dp
from datetime import timedelta


class ProjectIssue(models.Model):
    _name = 'project.issue'
    _description = 'Project Issue'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'priority desc, create_date desc'
    _mail_post_access = 'read'
    _check_company_auto = True

    name = fields.Char(string='Issue', required=True)
    active = fields.Boolean(default=True)
    days_since_creation = fields.Integer(compute='_compute_inactivity_days', string='Days since creation date',
                                         help='Difference in days between creation date and current date')
    date_deadline = fields.Date(string='Deadline')
    partner_id = fields.Many2one(
        'res.partner', string='Contact', index=True, check_company=True)
    company_id = fields.Many2one('res.company', string='Company')
    description = fields.Text('Private Note')
    kanban_state = fields.Selection([('normal', 'Normal'), ('blocked', 'Blocked'), ('done', 'Ready for next stage')], string='Kanban State',
                                    tracking=True, required=True, default='normal',
                                    help='''An Issue's kanban state indicates special situations affecting it:\n
                                           * Normal is the default situation\n
                                           * Blocked indicates something is preventing the progress of this issue\n
                                           * Ready for next stage indicates the issue is ready to be pulled to the next stage''')
    email_from = fields.Char(
        string='Email', help='These people will receive email.', index=True)
    email_cc = fields.Char(string='Watchers Emails', help='''These email addresses will be added to the CC field of all inbound
        and outbound emails for this record before being sent. Separate multiple email addresses with a comma''')
    date_open = fields.Datetime(
        string='Assigned Date', readonly=True, index=True)
    date_closed = fields.Datetime(
        string='Closed Date', readonly=True, index=True)
    date = fields.Datetime('Date')
    date_last_stage_update = fields.Datetime(
        string='Last Stage Update', index=True, default=fields.Datetime.now)
    channel = fields.Char(string='Channel', help='Communication channel.')
    tag_ids = fields.Many2many('project.tags', string='Tags')
    priority = fields.Selection(
        [('0', 'Low'), ('1', 'Normal')], 'Priority', index=True, default='0')
    stage_id = fields.Many2one('project.task.type', string='Stage', tracking=True, index=True,
                               domain="[('project_ids', '=', project_id)]", copy=False,
                               group_expand='_read_group_stage_ids')
    project_id = fields.Many2one('project.project',
                                 string='Project',
                                 tracking=True,
                                 index=True,
                                 domain="[('use_issues', '=', True), ('company_id', 'in', [False, company_id])]",
                                 check_company=True)
    duration = fields.Float('Duration')
    task_id = fields.Many2one('project.task', string='Original Task', check_company=True,
                              help="You can link this issue to an existing task or directly create a new one from here")
    count_issue_solving_task = fields.Integer(
        string='Count Issue Solving Tasks', compute='_compute_count_issue_solving_task')
    task_ids = fields.One2many('project.task', 'project_issue_id', string='Issue Solving Tasks', check_company=True,
                               help='Tasks for fixing issue of project tasks')
    day_open = fields.Float(compute='_compute_day', string='Assign Date',
                            store=True, digits='Project Issue')
    day_close = fields.Float(compute='_compute_day', string='Close Date',
                             store=True, digits='Project Issue')

    user_id = fields.Many2one('res.users', string='Assigned To', index=True,
                              tracking=True, default=lambda self: self.env.uid)
    working_hours_open = fields.Float(
        compute='_compute_day', string='Working Hours to assign the Issue', store=True)
    working_hours_close = fields.Float(
        compute='_compute_day', string='Working Hours to close the Issue', store=True)
    inactivity_days = fields.Integer(compute='_compute_inactivity_days', string='Days since last action',
                                     help="Difference in days between last action and current date")
    color = fields.Integer('Color Index')
    user_email = fields.Char(related='user_id.email',
                             string='User Email', readonly=True)
    date_action_last = fields.Datetime(string='Last Action', readonly=True)
    date_action_next = fields.Date(
        string='Next Action Date', compute='_compute_date_action_next')

    @api.model
    def default_get(self, default_fields):
        res = super(ProjectIssue, self).default_get(default_fields)
        project = self._context.get('default_project_id', False)
        if project:
            res.update({'stage_id': self.stage_find(
                project, [('fold', '=', False)])})
        task = self._context.get('default_task_id', False)
        if task:
            task_id = self.env['project.task'].browse(task)
            res.update(
                {'company_id': task_id and task_id.company_id and task_id.company_id.id or False})
        else:
            res.update({'company_id': self.env.company.id})
        return res

    @api.depends('task_ids', 'task_ids.project_issue_id')
    def _compute_count_issue_solving_task(self):
        for record in self:
            record.count_issue_solving_task = len(record.task_ids)

    @api.model
    def _read_group_stage_ids(self, stages, domain, order):
        search_domain = [('id', 'in', stages.ids)]
        if self._context.get('default_project_id', False):
            search_domain = ['|', ('project_ids', '=', self._context.get(
                'default_project_id'))] + search_domain
        else:
            search_domain = []
        stage_ids = stages._search(
            search_domain, order=order, access_rights_uid=SUPERUSER_ID)
        return stages.browse(stage_ids)

    @api.depends('create_date', 'date_closed', 'date_open')
    def _compute_day(self):
        for record in self:
            resource_calendar_id = record.project_id and record.project_id.resource_calendar_id or \
                record.company_id and record.company_id.resource_calendar_id or \
                self.env.user.company_id.resource_calendar_id

            if record.date_open and record.create_date:
                record.day_open = (
                    record.date_open - record.create_date).total_seconds() / (24.0 * 3600)
                record.working_hours_open = resource_calendar_id.get_work_hours_count(record.create_date,
                                                                                      record.date_open,
                                                                                      compute_leaves=True)

            if record.date_closed and record.create_date:
                record.day_close = (
                    record.date_closed - record.create_date).total_seconds() / (24.0 * 3600)
                record.working_hours_close = resource_calendar_id.get_work_hours_count(record.create_date,
                                                                                       record.date_closed,
                                                                                       compute_leaves=True)

    @api.depends('create_date', 'date_action_last', 'date_last_stage_update')
    def _compute_inactivity_days(self):
        current_datetime = fields.Datetime.now()
        for record in self:
            dt_create_date = record.create_date or current_datetime
            record.days_since_creation = (
                current_datetime - dt_create_date).days if current_datetime > dt_create_date else 0

            if record.date_action_last:
                record.inactivity_days = (
                    current_datetime - record.date_action_last).days if current_datetime > record.date_action_last else 0.0
            elif record.date_last_stage_update:
                record.inactivity_days = (
                    current_datetime - record.date_last_stage_update).days if current_datetime > record.date_last_stage_update else 0
            else:
                record.inactivity_days = (
                    current_datetime - dt_create_date).days if current_datetime > dt_create_date else 0

    @api.depends('activity_ids', 'activity_ids.date_deadline')
    def _compute_date_action_next(self):
        for record in self.filtered(lambda l: l.activity_ids):
            arr_date_deadline = record.activity_ids.filtered(
                lambda l: l.date_deadline).mapped('date_deadline')
            if arr_date_deadline:
                record.date_action_next = min(arr_date_deadline)

    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        self.email_from = self.partner_id.email

    @api.onchange('project_id')
    def _onchange_project_id(self):
        if self.project_id:
            if not self.partner_id and not self.email_from:
                self.partner_id = self.project_id.partner_id.id
                self.email_from = self.project_id.partner_id.email
            self.stage_id = self.stage_find(
                self.project_id.id, [('fold', '=', False)])
        else:
            self.partner_id = False
            self.email_from = False
            self.stage_id = False

    @api.onchange('task_id')
    def _onchange_task_id(self):
        self.user_id = self.task_id.user_id

    @api.returns('self', lambda value: value.id)
    def copy(self, default=None):
        default = dict(default or {})
        if 'name' not in default:
            default['name'] = _("%s (Copy)", self.name)
        return super(ProjectIssue, self).copy(default=default)

    @api.model_create_multi
    def create(self, vals_list):
        context = {}
        for vals in vals_list:
            if 'stage_id' in vals:
                vals.update(self.update_date_closed(vals['stage_id']))
            if vals.get('user_id', False) and 'date_open' not in vals:
                # 'date_open' field must be after 'create_date' - write (Assign Date will be -0.00 if you run the codes which are before super)
                vals.update(
                    {'date_open': fields.Datetime.now() + timedelta(seconds=10)})
        # context: no_log, because subtype already handle this
        context.update({'mail_create_nolog': True})
        return super(ProjectIssue, self.with_context(**context)).create(vals)

    def write(self, vals):
        # stage change: update date_last_stage_update
        if 'stage_id' in vals:
            vals.update(self.update_date_closed(vals['stage_id']))
            vals['date_last_stage_update'] = fields.Datetime.now()
            if 'kanban_state' not in vals:
                vals['kanban_state'] = 'normal'
        # user_id change: update date_open
        if vals.get('user_id', False) and 'date_open' not in vals:
            vals['date_open'] = fields.Datetime.now()
        return super(ProjectIssue, self).write(vals)

    @api.model
    def get_empty_list_help(self, help):
        return super(ProjectIssue, self.with_context(
            empty_list_help_model='project.project',
            empty_list_help_id=self.env.context.get('default_project_id'),
            empty_list_help_document_name=_('issues')
        )).get_empty_list_help(help)

    # -------------------------------------------------------
    # Stage management
    # -------------------------------------------------------

    def update_date_closed(self, stage):
        project_task_type_id = self.env['project.task.type'].browse(stage)
        if project_task_type_id and project_task_type_id.fold:
            return {'date_closed': fields.Datetime.now()}
        return {'date_closed': False}

    def stage_find(self, project, domain=None, order='sequence'):
        ''' Override of the base.stage method
            Parameter of the stage search taken from the issue:
            - project_id: if set, stages must belong to this project or be a default case (id of project)
        '''
        search_domain = list(domain) if domain else []
        if project:
            search_domain += [('project_ids', '=', project)]
        project_task_type_id = self.env['project.task.type'].search(
            search_domain, order=order, limit=1)
        return project_task_type_id and project_task_type_id.id or False

    # -------------------------------------------------------
    # Mail gateway
    # -------------------------------------------------------

    def _track_template(self, tracking):
        self.ensure_one()
        res = super(ProjectIssue, self)._track_template(tracking)
        if 'stage_id' in tracking and self.stage_id.mail_template_id:
            res['stage_id'] = (self.stage_id.mail_template_id,
                               {'composition_mode': 'mass_mail'})
        return res

    def _track_subtype(self, init_values):
        self.ensure_one()
        if 'kanban_state' in init_values and self.kanban_state == 'blocked':
            self.env.ref('xb_project_issue.mt_issue_blocked')
        elif 'kanban_state' in init_values and self.kanban_state == 'done':
            self.env.ref('xb_project_issue.mt_issue_ready')
        elif 'user_id' in init_values and self.user_id:  # assigned -> new
            self.env.ref('xb_project_issue.mt_issue_new')
        elif 'stage_id' in init_values and self.stage_id and self.stage_id.sequence <= 1:  # start stage -> new
            self.env.ref('xb_project_issue.mt_issue_new')
        elif 'stage_id' in init_values:
            self.env.ref('xb_project_issue.mt_issue_stage')
        return super(ProjectIssue, self)._track_subtype(init_values)

    def _notify_get_recipients_groups(self, message, model_description, msg_vals=None):
        groups = super()._notify_get_recipients_groups(
            message, model_description, msg_vals=msg_vals
        )
        self.ensure_one()
        if not self.user_id and not self.stage_id.fold:
            take_action = self._notify_get_action_link('assign')
            project_actions = [{'url': take_action, 'title': _('I take it')}]
        else:
            new_action_id = self.env.ref(
                'xb_project_issue.project_issue_entry_act0').id
            new_action = self._notify_get_action_link(
                'new', action_id=new_action_id)
            project_actions = [{'url': new_action, 'title': _('New Issue')}]

        project_user_group_id = self.env.ref('project.group_project_user').id
        new_group = (
            'group_project_user',
            lambda pdata: pdata['type'] == 'user' and project_user_group_id in pdata['groups'],
            {
                'actions': project_actions,
            })

        groups = [new_group] + groups
        for group_name, group_method, group_data in groups:
            if group_name == 'customer':
                continue
            group_data['has_button_access'] = True

        return groups

    # def _notify_get_reply_to(self, default=None):
    #     """ Override to set alias of tasks to their project if any. """
    #     aliases = self.mapped('team_id').sudo( <=== team_id in cc1_project_issue
    #     )._notify_get_reply_to(default=default)
    #     res = {task.id: aliases.get(task.project_id.id) for task in self}
    #     leftover = self.filtered(lambda rec: not rec.project_id)
    #     if leftover:
    #         res.update(
    #             super(ProjectIssue, leftover)._notify_get_reply_to(default=default))
    #     return res

    def _message_get_suggested_recipients(self):
        recipients = super(
            ProjectIssue, self)._message_get_suggested_recipients()
        try:
            for record in self:
                if record.partner_id:
                    record._message_add_suggested_recipient(
                        recipients, partner=record.partner_id, reason=_('Customer'))
                elif record.email_from:
                    record._message_add_suggested_recipient(
                        recipients, email=record.email_from, reason=_('Customer Email'))
        except AccessError:  # no read access rights -> just ignore suggested recipients because this imply modifying followers
            pass
        return recipients

    def email_split(self, msg):
        email_list = tools.email_split(
            (msg.get('to') or '') + ',' + (msg.get('cc') or ''))
        # check left-part is not already an alias
        aliases = self.mapped('project_id.alias_name')
        return [x for x in email_list if x.split('@')[0] not in aliases]

    @api.model
    def message_new(self, msg, custom_values=None):
        create_context = dict(self.env.context or {})
        create_context['default_user_id'] = False
        defaults = {
            'name':  msg.get('subject') or _('No Subject'),
            'email_from': msg.get('from'),
            'email_cc': msg.get('cc'),
            'partner_id': msg.get('author_id', False),
        }
        if custom_values:
            defaults.update(custom_values)

        project_issue = super(ProjectIssue, self.with_context(
            create_context)).message_new(msg, custom_values=defaults)
        email_list = project_issue.email_split(msg)
        partner_ids = [p for p in project_issue._find_partner_from_emails(
            email_list, force_create=False) if p]
        project_issue.message_subscribe(partner_ids)
        return project_issue

    def message_update(self, msg, update_vals=None):
        """ Override to update the issue according to the email. """
        email_list = self.email_split(msg)
        partner_ids = [p for p in self._find_partner_from_emails(
            email_list, force_create=False) if p]
        self.message_subscribe(partner_ids)
        return super(ProjectIssue, self).message_update(msg, update_vals=update_vals)

    @api.returns('mail.message', lambda value: value.id)
    def message_post(self, **kwargs):
        """ Overrides mail_thread message_post so that we can set the date of last action field when
            a new message is posted on the issue.
        """
        self.ensure_one()
        mail_message = super(ProjectIssue, self).message_post(**kwargs)
        if kwargs.get('subtype_xmlid'):
            self.sudo().write({
                'date_action_last': fields.Datetime.now()
            })
        return mail_message

    def _notify_by_email_get_headers(self, headers=None):
        headers = super(ProjectIssue, self)._notify_by_email_get_headers(
            headers=headers)
        if self.project_id:
            current_objects = [h for h in headers.get(
                'X-Odoo-Objects', '').split(',') if h]
            current_objects.insert(
                0, 'project.project-%s, ' % self.project_id.id)
            headers['X-Odoo-Objects'] = ','.join(current_objects)
        if self.tag_ids:
            headers['X-Odoo-Tags'] = ','.join(self.tag_ids.mapped('name'))
        return headers

    # Action

    def action_show_issue_solving_task(self):
        # Current 'active' and 'active_ids' are 'project.issue', it is not 'project.task'
        action = self.with_context(**{'active_id': False, 'active_ids': []}).env \
            .ref('project.act_project_project_2_project_task_all').read()[0]
        action['domain'] = [('project_issue_id', '=', self.id)]
        action['context'] = {
            'default_project_id': self.project_id and self.project_id.id or False,
            'default_user_id': self.user_id and self.user_id.id or False,
            'default_project_issue_id': self.id,
        }
        return action

    def unlink(self):
        for record in self:
            check_ids = record.filtered(
                lambda l: l.task_ids).mapped('task_ids')
            if check_ids:
                raise ValidationError(_('You can not delete records which have issue solving tasks - \'%s\'. Please delete or archive theme!' %
                                        (', '.join(check_ids.mapped('name')))), self.ref_help_code('xb_project_issue.helpcentral_check_input'))
        return super(ProjectIssue, self).unlink()
