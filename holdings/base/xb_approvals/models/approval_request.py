from odoo import models, fields, Command, api, _
from odoo.exceptions import UserError, ValidationError
from odoo.osv import expression


class ApprovalRequest(models.Model):
    _name = 'approval.request'
    _description = "Approval Request"
    _inherit = ['mail.thread.main.attachment', 'mail.activity.mixin']
    _order = 'date desc, id desc'
    _mail_post_access = 'read'

    _check_company_auto = True

    def _employee_id_domain(self):
        if self.user_has_groups('xb_approvals.group_approval_officer'):
            return []
        else:
            return [('user_id', '=', self.env.user.id)]

    name = fields.Char(string='Code', copy=False, readonly=True)
    title = fields.Char(string='Approval Subject', required=True, tracking=True,)
    approval_type_id = fields.Many2one(
        'approval.request.type', string='Approval Type', tracking=True,
        required=True, copy=True,
        )
    approval_type_image = fields.Binary(related='approval_type_id.image')
    type = fields.Selection(string='Type', related='approval_type_id.type', store=True)
    employee_id = fields.Many2one(
        'hr.employee', string='Employee', default=lambda self: self.env.user.employee_id, required=True, tracking=True,
        help="Employee who is responsible for this approval request",
        check_company=True, domain=lambda self: self._employee_id_domain()
        )
    request_owner_id = fields.Many2one('res.users', string='Request Owner', related='employee_id.user_id', store=True)

    department_id = fields.Many2one(
        'hr.department', string='Department', help="Select a department of employee",
        compute='_compute_department', store=True, precompute=True,
        readonly=False, copy=False,
        check_company=True
        )
    company_id = fields.Many2one(related='approval_type_id.company_id', store=True, readonly=True, index=True)
    deadline = fields.Date(string='Deadline',
        compute='_compute_deadline', store=True, precompute=True,
        readonly=False, required=True, tracking=True, copy=False,
        help="The date by which this request should get fully approved.")
    state = fields.Selection([
        ('new', 'To Submit'),
        ('pending', 'Submitted'),
        ('approved', 'Approved'),
        ('refused', 'Refused'),
        ('done', 'Done'),
        ('cancel', 'Cancelled')],
        string='Status', tracking=True, index=True, copy=False, default='new',
        compute='_compute_state', store=True, readonly=True, group_expand='_expand_states')
    approved_date = fields.Datetime('Approved Date', compute='_compute_state', store=True, copy=False)
    date_done = fields.Datetime(string="Date Done", readonly=True, copy=False)
    my_state = fields.Selection([
        ('new', 'New'),
        ('pending', 'To Approve'),
        ('waiting', 'Waiting'),
        ('approved', 'Approved'),
        ('refused', 'Refused'),
        ('cancel', 'Cancelled')], string='My Approval Status', compute='_compute_my_state', search='_search_my_state',
        help="The approval status and progress of the person authorized to approve each request made.")
    progress = fields.Float(
        string='Approval Progress', compute='_compute_progress',
        help="Approval progress of the current request in percentages."
        )
    forcing_approver_id = fields.Many2one(
        'res.users', string='Forcing Approver', readonly=True, copy=False,
        help="The user who forced the request to be approved without waiting for others' action.")
    forcing_reason = fields.Text(string='Forcing Reason', tracking=True, copy=False)

    has_access_to_request = fields.Boolean(string="Has Access To Request", compute="_compute_has_access_to_request")
    change_request_owner = fields.Boolean(string='Can Change Request Owner', compute='_compute_has_access_to_request')

    user_ids = fields.Many2many(
        'res.users', 'approval_request_res_users_rel', 'approval_request_id', 'user_id',
        string='Approvers', compute='_compute_approvers', store=True
        )
    last_approver_id = fields.Many2one(
        'res.users', string='Last Approver', compute='_compute_last_approver_id', store=True, copy=False,
        help="Most recent approver : only take approvers agree approve."
        )
    next_approver_id = fields.Many2one(
        'res.users', string='Next Approver', compute='_compute_next_approver_id', store=True, copy=False,
        help="In a sequential approval, the next approver to approve the request."
        )

    refuse_reason = fields.Text(string='Refuse Reason', tracking=True, copy=False)

    # User input fields
    attachment_ids = fields.One2many(comodel_name='ir.attachment', inverse_name='res_id', domain=[('res_model', '=', 'approval.request')], string='Attachments')
    attachment_number = fields.Integer('Number of Attachments', compute='_compute_attachment_number')
    description = fields.Html(string='Description')
    date = fields.Datetime(string="Date")
    date_start = fields.Datetime(string="Date start")
    date_end = fields.Datetime(string="Date end")
    quantity = fields.Float(string="Quantity")
    location = fields.Char(string="Location")
    to_location = fields.Char(string="To Location")
    date_confirmed = fields.Datetime(string="Date Confirmed", copy=False)
    partner_id = fields.Many2one('res.partner', string="Contact", check_company=True)
    amount = fields.Float(string="Amount")
    currency_id = fields.Many2one('res.currency', string='Currency', compute='_compute_currency_id', store=True)
    number = fields.Integer(string="Number")
    count = fields.Integer(string="Count")
    reference = fields.Char(string="Reference")
    approver_ids = fields.One2many('approval.request.approver', 'approval_id', string='Request Approvers',
        compute='_compute_approver_ids', store=True, check_company=True, readonly=False)
    product_line_ids = fields.One2many('approval.product.line', 'approval_request_id', check_company=True)

    has_date = fields.Selection(related="approval_type_id.has_date")
    has_period = fields.Selection(related="approval_type_id.has_period")
    has_quantity = fields.Selection(related="approval_type_id.has_quantity")
    has_amount = fields.Selection(related="approval_type_id.has_amount")
    has_number = fields.Selection(related="approval_type_id.has_number")
    has_count = fields.Selection(related="approval_type_id.has_count")
    has_reference = fields.Selection(related="approval_type_id.has_reference")
    has_partner = fields.Selection(related="approval_type_id.has_partner")
    has_payment_method = fields.Selection(related="approval_type_id.has_payment_method")
    has_location = fields.Selection(related="approval_type_id.has_location")
    has_to_location = fields.Selection(related="approval_type_id.has_to_location")
    has_product = fields.Selection(related="approval_type_id.has_product")
    requirer_document = fields.Selection(related="approval_type_id.requirer_document")
    requirer_description = fields.Selection(related="approval_type_id.requirer_description")
    minimum_approvals = fields.Integer(related='approval_type_id.minimum_approvals')
    sequential_approvals = fields.Boolean(related='approval_type_id.sequential_approvals')

    @api.constrains('date_start', 'date_end')
    def _check_period(self):
        for req in self:
            if req.date_start and req.date_end and req.date_start >= req.date_end:
                raise ValidationError(_("The start date must be earlier than the end date."))

    @api.depends('approval_type_id')
    def _compute_deadline(self):
        for r in self:
            r.deadline = r.approval_type_id._get_deadline()

    def _compute_attachment_number(self):
        domain = [('res_model', '=', 'approval.request'), ('res_id', 'in', self.ids)]
        attachment_data = self.env['ir.attachment']._read_group(domain, ['res_id'], ['__count'])
        attachment = dict(attachment_data)
        for request in self:
            request.attachment_number = attachment.get(request.id, 0)


    def _expand_states(self, states, domain, order):
        return [key for key, _ in type(self).state.selection]


    @api.depends('company_id')
    def _compute_currency_id(self):
        for r in self:
            r.currency_id = r.company_id.currency_id

    @api.depends('employee_id')
    def _compute_department(self):
        hasattr_contract_id = hasattr(self, 'contract_id')
        for r in self:
            # if hr_contract is install, use contract's department
            department = False
            if hasattr_contract_id:
                r.department_id = r.employee_id.contract_id.department_id
            if not department:
                department = r.employee_id.department_id
            r.department_id = department

    @api.depends('employee_id', 'approval_type_id')
    def _compute_approver_ids(self):
        for request in self:
            users_to_approver = {}
            for (user_id, required, sequence) in request.approval_type_id._get_approvers(request):
                if user_id not in users_to_approver:
                    users_to_approver[user_id] = {
                        'user_id': user_id,
                        'state': 'new',
                        'required': required,
                        'sequence': sequence,
                        'slots': 1,
                    }
                else:
                    users_to_approver[user_id]['required'] = users_to_approver[user_id]['required'] or required
                    users_to_approver[user_id]['sequence'] = min(users_to_approver[user_id]['sequence'], sequence)
                    users_to_approver[user_id]['slots'] += 1

            approver_id_vals = [Command.clear()]
            for approver_vals in users_to_approver.values():
                approver_id_vals.append(Command.create(approver_vals))

            request.update({'approver_ids': approver_id_vals})

    @api.depends_context('uid')
    @api.depends('approver_ids.state')
    def _compute_my_state(self):
        for approval in self:
            approval.my_state = approval.approver_ids.filtered(lambda approver: approver.user_id == self.env.user).state

    @api.depends('approver_ids.state', 'approver_ids.required', 'forcing_approver_id', 'date_done')
    def _compute_state(self):
        self.approved_date = False
        for request in self:
            if request.date_done:
                request.state = 'done'
                continue
            if request.forcing_approver_id:
                request.state = 'approved'
                continue
            status_lst = request.approver_ids._status_list()
            required_approved = all(a.state == 'approved' for a in request.approver_ids.filtered('required'))
            minimal_approver = request.minimum_approvals if len(status_lst) >= request.minimum_approvals else len(status_lst)
            if status_lst:
                if status_lst.count('cancel'):
                    status = 'cancel'
                elif status_lst.count('refused'):
                    status = 'refused'
                elif status_lst.count('new'):
                    status = 'new'
                elif status_lst.count('approved') >= minimal_approver and required_approved:
                    status = 'approved'
                else:
                    status = 'pending'
            else:
                status = 'new'
            request.state = status

    def _after_state_change(self):
        self.filtered_domain([('state', 'in', ['approved', 'refused', 'cancel'])])._cancel_activities()
        self.filtered(lambda r: r.state == 'approved')._on_request_approved()
        self.filtered(lambda r: r.state == 'refused')._on_request_refused()
        self.filtered(lambda r: r.state == 'cancel')._on_request_canceled()
        self.filtered(lambda r: r.state == 'done')._on_request_done()

    def _on_request_approved(self):
        self.approved_date = fields.Datetime.now()

    def _on_request_refused(self):
        pass

    def _on_request_canceled(self):
        pass

    def _on_request_done(self):
        pass

    def _compute_field_value(self, field):
        super()._compute_field_value(field)
        if field.name == 'state':
            self._after_state_change()

    @api.depends('minimum_approvals', 'state', 'approver_ids.state')
    def _compute_progress(self):
        for r in self:
            if r.minimum_approvals <= 0 or r.forcing_approver_id:
                r.progress = 100.0
                continue

            # get lines of required approvers and non-required approvers
            required_approvers = r.approver_ids.filtered(lambda rec: rec.required)
            non_required_approvers = r.approver_ids - required_approvers

            # count required number of required approvers and non-required approvers who will have to approve
            required_approvers_count = sum(required_approvers.mapped('slots'))
            non_required_approvers_to_approve = r.minimum_approvals - required_approvers_count

            # get percentage of required and non-required approvers against minimum approvals
            required_approvers_rate = required_approvers_count / r.minimum_approvals
            none_required_approvers_rate = non_required_approvers_to_approve / r.minimum_approvals

            # calculate progress of required and non-required approvals
            progress = 0.0
            if required_approvers_count:
                progress += required_approvers._status_list().count('approved') * required_approvers_rate / required_approvers_count
            if non_required_approvers_to_approve > 0:
                progress += non_required_approvers._status_list().count('approved') * none_required_approvers_rate / non_required_approvers_to_approve

            r.progress = progress * 100

    @api.depends('approver_ids.user_id')
    def _compute_approvers(self):
        for r in self:
            r.user_ids = r.approver_ids.user_id

    @api.depends('approver_ids.user_id', 'approver_ids.state')
    def _compute_last_approver_id(self):
        for r in self:
            users_approved = r.approver_ids.filtered(
                lambda rec: rec.state == 'approved'
                ).sorted(lambda rec: (rec.date, rec.sequence, rec.id))
            r.last_approver_id = users_approved[-1].user_id if users_approved else False

    @api.depends(
        'approver_ids.user_id',
        'approver_ids.state',
        'approver_ids.required')
    def _compute_next_approver_id(self):
        for r in self:
            r.next_approver_id = r._get_next_approver()

    @api.depends('request_owner_id')
    @api.depends_context('uid')
    def _compute_has_access_to_request(self):
        is_approval_user = self.env.user.has_group('xb_approvals.group_approval_officer')
        is_approval_admin = self.env.user.has_group('xb_approvals.group_approval_admin')
        self.change_request_owner = is_approval_user
        for request in self:
            request.has_access_to_request = is_approval_admin or (request.request_owner_id == self.env.user and is_approval_user)

    @api.constrains('approver_ids')
    def _check_approver_ids(self):
        for request in self:
            # make sure the approver_ids are unique per request
            if len(request.approver_ids) != len(request.approver_ids.user_id):
                raise ValidationError(_("You cannot assign the same approver multiple times on the same request."))

    def _check_is_owner(self):
        return self.employee_id in self.env.user.employee_ids \
            or self.env.user == self.request_owner_id \
            or self.env.user == self.create_uid

    def _get_next_approver(self):
        if not self.sequential_approvals:
            return False
        next_approve = self.approver_ids.filtered(
            lambda l: l.state == 'pending'
            ).sorted(lambda l: (l.sequence, l.id))[:1].user_id
        return next_approve

    def _search_my_state(self, operator, operand):
        """
        Search approval request by current user's approval status
        """
        domain = [('user_id', '=', self.env.user.id)]
        if operator in ('in', 'not in', '=', '!='):
            domain += [('state', operator, operand)]
        else:
            raise UserError(_("Operator `%s` not supported.") % operator)
        my_approval_user_lines = self.env['approval.request.approver'].search(domain)
        return [('id', 'in', my_approval_user_lines.approval_id.ids)]

    def action_get_attachment_view(self):
        self.ensure_one()
        res = self.env['ir.actions.act_window']._for_xml_id('base.action_attachment')
        res['domain'] = [('res_model', '=', 'approval.request'), ('res_id', 'in', self.ids)]
        res['context'] = {
                'default_res_model': 'approval.request',
                'default_res_id': self.id,
                'create': False,
                'edit': False,
            }
        res['views'] = [[False, 'kanban'], [False, 'tree']]
        res['flags'] = {'mode': 'readonly'}
        return res

    def action_confirm(self):
        # make sure that the manager is present in the list if he is required
        self.ensure_one()
        if self.approval_type_id.manager_approval == 'required':
            employee = self.employee_id
            if not employee.parent_id:
                raise UserError(_('This request needs to be approved by your manager. There is no manager linked to your employee profile.'))
            if not employee.parent_id.user_id:
                raise UserError(_('This request needs to be approved by your manager. There is no user linked to your manager.'))
            if not self.approver_ids.filtered(lambda a: a.user_id.id == employee.parent_id.user_id.id):
                raise UserError(_('This request needs to be approved by your manager. Your manager is not in the approvers list.'))

        if self.approval_type_id.department_manager_approval == 'required':
            department = self.department_id
            if not department.manager_id:
                raise UserError(_('This request needs to be approved by the department manager. There is no manager linked to the department.'))
            if not department.manager_id.user_id:
                raise UserError(_('This request needs to be approved by the department manager. There is no user linked to the department manager.'))
            if not self.approver_ids.filtered(lambda a: a.user_id.id == department.manager_id.user_id.id):
                raise UserError(_('This request needs to be approved by the department manager. The department manager is not in the approvers list.'))

        if self.approval_type_id.chief_officer_approval == 'required':
            department = self.department_id.parent_id
            if not department:
                raise UserError(_('This request needs to be approved by the chief officer. There is no parent department linked to the department.'))
            if not department.manager_id:
                raise UserError(_('This request needs to be approved by the chief officer. There is no manager linked to the parent department.'))
            if not department.manager_id.user_id:
                raise UserError(_('This request needs to be approved by the chief officer. There is no user linked to the parent department manager.'))
            if not self.approver_ids.filtered(lambda a: a.user_id.id == department.manager_id.user_id.id):
                raise UserError(_('This request needs to be approved by the chief officer. The chief officer is not in the approvers list.'))

        if sum(self.approver_ids.mapped('slots')) < self.minimum_approvals:
            raise UserError(_("You have to add at least %s approvers to confirm your request.", self.minimum_approvals))
        if self.requirer_document == 'required' and not self.attachment_number:
            raise UserError(_("You have to attach at lease one document."))

        approvers = self.approver_ids
        if self.sequential_approvals:
            approvers = approvers.filtered(lambda a: a.state in ['new', 'pending', 'waiting'])

            approvers[1:].sudo().write({'state': 'waiting'})
            approvers = approvers[0] if approvers and approvers[0].state != 'pending' else self.env['approval.request.approver']
        else:
            approvers = approvers.filtered(lambda a: a.state == 'new')

        approvers._create_activity()
        approvers.sudo().write({'state': 'pending'})
        self.sudo().write({'date_confirmed': fields.Datetime.now()})

    def _get_user_approval_activities(self, user):
        return self._get_approval_activities().filtered(lambda a: a.user_id == user)

    def _cancel_activities(self):
        self._get_approval_activities().unlink()

    def _get_approval_activities(self):
        approval_activity = self.env.ref('xb_approvals.mail_act_approval')
        activities = self.activity_ids.filtered(lambda a: a.activity_type_id == approval_activity)
        return activities

    def _ensure_can_approve(self):
        if any(approval.sequential_approvals and approval.my_state == 'waiting' for approval in self):
            raise ValidationError(_('You cannot approve before the previous approver.'))

    def _update_next_approvers(self, new_status, approver, only_next_approver=False, cancel_activities=False):
        approvers_updated = self.env['approval.request.approver']
        for approval in self.filtered('sequential_approvals'):
            current_approver = approval.approver_ids & approver
            approvers_to_update = approval.approver_ids.filtered(lambda a: a.state not in ['approved', 'refused'] and (a.sequence > current_approver.sequence or (a.sequence == current_approver.sequence and a.id > current_approver.id)))

            if only_next_approver and approvers_to_update:
                approvers_to_update = approvers_to_update[0]
            approvers_updated |= approvers_to_update

        approvers_updated.sudo().state = new_status
        if new_status == 'pending':
            approvers_updated._create_activity()
        if cancel_activities:
            approvers_updated.approval_id._cancel_activities()

    def action_approve(self, approver=None):
        self._ensure_can_approve()
        if not isinstance(approver, models.BaseModel):
            approver = self.mapped('approver_ids').filtered(
                lambda approver: approver.user_id == self.env.user
            )
        approver.write({'state': 'approved'})
        self.sudo()._update_next_approvers('pending', approver, only_next_approver=True)
        self.sudo()._get_user_approval_activities(user=approver.user_id).action_feedback()

    def action_force_approve(self):
        if not self.user_has_groups('xb_approvals.group_approval_officer'):
            group = self.env.ref('xb_approvals.group_approval_officer')
            raise UserError(_("Only users who are members of the group `%s` can force approval. Please contact your administrator.") % group.display_name)
        if self.state != 'pending':
            raise UserError(_("You can only force approve requests that are in 'Submitted' status."))
        return self.action_force_approve_with_reason()

    def action_force_approve_with_reason(self):
        return {
            'name': _('Force Approval'),
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'approval.request.confirm',
            'target': 'new',
            'context': {
                'default_approval_id': self.id,
                'default_type': 'force',
            },
        }

    def _action_force_approve(self, reason):
        self.forcing_approver_id = self.env.user
        self.write({'forcing_reason': reason})

    def action_set_as_not_done(self):
        if not self.user_has_groups('xb_approvals.group_approval_officer'):
            group = self.env.ref('xb_approvals.group_approval_officer')
            raise UserError(_("Only users who are members of the group `%s` can set as not done. Please contact your administrator.") % group.display_name)
        self.write({'date_done': False})


    def action_refuse(self, approver=None):
        if not isinstance(approver, models.BaseModel):
            approver = self.mapped('approver_ids').filtered(
                lambda approver: approver.user_id == self.env.user
            )
        return approver.action_refuse_with_reason()

    def _action_refuse(self, approver=None, reason=''):
        if not isinstance(approver, models.BaseModel):
            approver = self.mapped('approver_ids').filtered(
                lambda approver: approver.user_id == self.env.user
            )
        approver.write({'state': 'refused'})
        self.sudo()._get_user_approval_activities(user=approver.user_id).action_feedback()
        self.sudo()._update_next_approvers('refused', approver, only_next_approver=False, cancel_activities=True)
        self.sudo().write({'refuse_reason': reason})

    def action_withdraw(self, approver=None):
        if not isinstance(approver, models.BaseModel):
            approver = self.mapped('approver_ids').filtered(
                lambda approver: approver.user_id == self.env.user
            )
        self.sudo()._update_next_approvers('waiting', approver, only_next_approver=False, cancel_activities=True)
        approver.write({'state': 'pending'})

    def action_cancel(self):
        if any(request.state == 'done' for request in self):
            raise UserError(_("Only requests that are not done can be canceled."))
        self.sudo()._get_user_approval_activities(user=self.env.user).unlink()
        self.mapped('approver_ids').write({'state': 'cancel'})
        self.sudo().write({'forcing_approver_id': False, 'date_done': False})

    def action_done(self):
        self.sudo().write({'date_done': fields.Datetime.now()})

    def action_draft(self):
        if any(request.state != 'cancel' for request in self):
            raise UserError(_("You can only reset requests that are in cancel status."))
        self.mapped('approver_ids').write({'state': 'new'})

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            approval_type = 'approval_type_id' in vals and self.env['approval.request.type'].browse(vals['approval_type_id'])
            if approval_type:
                if not approval_type.sequence_id:
                    raise UserError(_('Please define a sequence on the type "%s".') % approval_type.name)
                vals['name'] = approval_type.sequence_id.next_by_id()
        created_requests = super().create(vals_list)
        for request in created_requests:
            request.message_subscribe(partner_ids=request.request_owner_id.partner_id.ids)
        return created_requests

    def write(self, vals):
        if 'request_owner_id' in vals:
            for approval in self:
                approval.message_unsubscribe(partner_ids=approval.request_owner_id.partner_id.ids)
        res = super().write(vals)

        if 'request_owner_id' in vals:
            for approval in self:
                approval.message_subscribe(partner_ids=approval.request_owner_id.partner_id.ids)

        if 'approver_ids' in vals:
            to_resequence = self.filtered_domain([('sequential_approvals', '=', True), ('state', '=', 'pending')])
            for approval in to_resequence:
                if not approval.approver_ids.filtered(lambda a: a.state == 'pending'):
                    approver = approval.approver_ids.filtered(lambda a: a.state == 'waiting')
                    if approver:
                        approver[0].state = 'pending'
                        approver[0]._create_activity()
        return res

    @api.ondelete(at_uninstall=False)
    def _unlink_if_new(self):
        for record in self:
            if record.state != 'new':
                raise UserError(_("You can only delete records which are in new status."))

    @api.ondelete(at_uninstall=False)
    def unlink_attachments(self):
        attachment_ids = self.env['ir.attachment'].search([
            ('res_model', '=', 'approval.request'),
            ('res_id', 'in', self.ids),
        ])
        if attachment_ids:
            attachment_ids.unlink()

    def unlink(self):
        self.filtered(lambda a: a.has_product).product_line_ids.unlink()
        return super().unlink()

    def add_follower(self):
        for r in self:
            if r.request_owner_id:
                r.message_subscribe(partner_ids=r.request_owner_id.partner_id.ids)

    @api.depends('name', 'title')
    def _compute_display_name(self):
        for r in self:
            r.display_name = '[%s] %s' % (r.name, r.title) if r.id else _("New")

    # @api.model
    # def name_search(self, name, args=None, operator='ilike', limit=100):
    #     args = args or []
    #     domain = []
    #     if name:
    #         domain = ['|', ('title', '=ilike', name + '%'), ('name', operator, name)]
    #         if operator in expression.NEGATIVE_TERM_OPERATORS:
    #             domain = ['&'] + domain
    #     request = self.search(domain + args, limit=limit)
    #     return [(r.id, r.display_name) for r in request]

    @api.model
    def _name_search(self, name, domain=None, operator='ilike', limit=None, order=None):
        domain = domain or []
        parts = "name".split('] ', 1)
        if len(parts) == 2:
            name_domain = [('name', operator, parts[0].strip("[")), ('title', operator, parts[1])]
            return self._search(expression.AND([name_domain, domain]), limit=limit, order=order)
        return super()._name_search(name, domain, operator, limit, order)
