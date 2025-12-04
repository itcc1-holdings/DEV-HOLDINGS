from ast import literal_eval

from odoo import models, fields, api, tools, _
from odoo.exceptions import UserError, ValidationError
from collections import defaultdict
import base64
from odoo.tools import relativedelta

CATEGORY_SELECTION = [
    ('required', 'Required'),
    ('optional', 'Optional'),
    ('no', 'None')]


class ApprovalRequestTypeCategory(models.Model):
    _name = 'approval.request.type.category'
    _description = "Approval Type Categories"

    name = fields.Char(required=True, translate=True)

    _sql_constraints = [
        ('unique_name', "UNIQUE(name)", "Category name must be unique"),
   ]


class ApprovalRequestType(models.Model):
    _name = 'approval.request.type'
    _description = "Approval Types"
    _inherit = ['mail.thread']
    _order = 'sequence, id'

    def _get_default_image(self):
        default_image_path = 'xb_approvals/static/src/img/Folder.png'
        return base64.b64encode(tools.misc.file_open(default_image_path, 'rb').read())

    name = fields.Char(string='Title', required=True, translate=True)
    category_id = fields.Many2one('approval.request.type.category', string='Category')
    type = fields.Selection(
        [('generic', 'Generic')], string='Type', required=True, default='generic')
    description = fields.Char(string='Description', translate=True)
    company_id = fields.Many2one(
        'res.company', string='Company',
        required=True, index=True, default=lambda self: self.env.company)
    active = fields.Boolean(default=True)
    sequence = fields.Integer(string="Sequence")
    image = fields.Binary(string='Image', default=_get_default_image)
    has_date = fields.Selection(CATEGORY_SELECTION, string="Has Date", default="no", required=True)
    has_period = fields.Selection(CATEGORY_SELECTION, string="Has Period", default="no", required=True)
    has_quantity = fields.Selection(CATEGORY_SELECTION, string="Has Quantity", default="no", required=True)
    has_amount = fields.Selection(CATEGORY_SELECTION, string="Has Amount", default="no", required=True)
    has_number = fields.Selection(CATEGORY_SELECTION, string="Has Number", default="no", required=True)
    has_count = fields.Selection(CATEGORY_SELECTION, string="Has Count", default="no", required=True)
    has_reference = fields.Selection(
        CATEGORY_SELECTION, string="Has Reference", default="no", required=True,
        help="An additional reference that should be specified on the request.")
    has_partner = fields.Selection(CATEGORY_SELECTION, string="Has Contact", default="no", required=True)
    has_payment_method = fields.Selection(CATEGORY_SELECTION, string="Has Payment", default="no", required=True)
    has_location = fields.Selection(CATEGORY_SELECTION, string="Has Location", default="no", required=True)
    has_to_location = fields.Selection(CATEGORY_SELECTION, string="Has To Location", default="no", required=True)
    requirer_document = fields.Selection([('required', 'Required'), ('optional', 'Optional')], string="Documents", default="optional", required=True)
    requirer_description = fields.Selection([('required', 'Required'), ('optional', 'Optional')], string="Request Description", default="optional", required=True)
    has_product = fields.Selection(
        CATEGORY_SELECTION, string="Has Product", default="no", required=True,
        help="Additional products that should be specified on the request.")
    manager_approval = fields.Selection(CATEGORY_SELECTION, string='Manager Approval', required=True, default='required',
        help="Control how the manager of the employee get involved in approval process of the requests of this type.\n"
        "* None: The manager will not involve.\n"
        "* Optional: The manager will be one of the approvers but he is not required to approve; The request still can get"
        " approved if all the required approvers approve it and the minimum approvals condition is met.\n"
        "* Required: The manager will be one of the required approvers of the request. It means that the request will not be able"
        " to get approved without the manager's approval.\n"
        "NOTE: An employee manager here mentioned here is a user who belongs to the group `Team Approver` and links to"
        " an employee that is either direct or indirect manager of the current employee. A manager that is not a member of"
        " Team Approver will not be able to approve requests.")

    department_manager_approval = fields.Selection(CATEGORY_SELECTION, string="Department Manager Approval", default="no", required=True)
    chief_officer_approval = fields.Selection(CATEGORY_SELECTION, string="Chief Officer Approval", default="no", required=True)
    approver_ids = fields.One2many(
        'approval.request.type.approver', 'request_type_id', string='Type Approvers', copy=True,
        help="Specify approvers for requests of this type."
        )

    minimum_approvals = fields.Integer(
        string='Minimum Approvals',
        required=True, tracking=True, default=1,
        help="Minimum number of people authorized to approve.\n"
        "If the Creator Approval having Manager Required value is:\n"
        "* Required: minimum number of approvers plus one.\n"
        "* None or Optional : the number of approvers remains the same.\n"
        "NOTE: Minimum number of approvers must be greater than or equal to the total number of required approvers."
        )
    minimum_approvals_exceed_warning = fields.Char(
        string='Minimum Approvals Exceed Warning',
        compute='_compute_minimum_approvals_exceed_warning'
        )
    sequential_approvals = fields.Boolean(
        string='Sequential Approvals', default=False, tracking=True,
        help="If enabled, approvers will be suggested to approve the requests of this type sequentially.")
    sequence_code = fields.Char(string="Code", required=False) # TODO : required=True
    sequence_id = fields.Many2one('ir.sequence', 'Reference Sequence',
        copy=False, check_company=True)

    # Statistics
    request_ids = fields.One2many('approval.request', 'approval_type_id', string='Approval Request', readonly=True)
    request_to_validate_count = fields.Integer("Number of requests to validate", compute="_compute_user_requests_count")
    request_validated_count = fields.Integer("Number of requests validated", compute="_compute_user_requests_count")
    requests_count = fields.Integer(string='Requests Count', compute='_compute_requests_count')
    waiting_requests_count = fields.Integer(string='Waiting Approval Requests', compute='_compute_requests_count')
    approved_requests_count = fields.Integer(string='Approved Requests', compute='_compute_requests_count')
    days_to_approve = fields.Integer(
        string='Days to Approve', default=1, required=True, tracking=True,
        help="The required number of days for approvers to approve the requests of this type."
        " In other words, this number will be used to calculate approval deadline for the requests"
        " of this type."
        )



    _sql_constraints = [
        ('minimum_approvals_check', "CHECK (minimum_approvals > 0)", "Minimum approvals must be greater than zero"),
   ]

    def _compute_user_requests_count(self):
        domain = [
            ('state', 'in', ('pending', 'approved')),
            ('approval_type_id', 'in', self.ids),
            ('approver_ids.user_id', '=', self.env.user.id)]
        requests_data = self.env['approval.request']._read_group(domain, ['approval_type_id', 'state'], ['__count'])
        requests_mapped_data = {(approval_type.id, state): count for approval_type, state, count in requests_data}
        for approval_type in self:
            approval_type.request_to_validate_count = requests_mapped_data.get((approval_type.id, 'pending'), 0)
            approval_type.request_validated_count = requests_mapped_data.get((approval_type.id, 'approved'), 0)

    def _compute_requests_count(self):
        data = self.env['approval.request']._read_group(
            [('approval_type_id', 'in', self.ids)],
            ['approval_type_id', 'state'],
            ['__count']
            )
        mapped_data = {}
        for approval_type, state, count in data:
            approval_type_id = approval_type.id
            mapped_data.setdefault(approval_type_id, defaultdict(int))
            mapped_data[approval_type_id]['all'] += count
            mapped_data[approval_type_id][state] += count

        for record in self:
            data = mapped_data.get(record.id, {})
            record.requests_count = data.get('all', 0)
            record.approved_requests_count = data.get('approved', 0)
            record.waiting_requests_count = data.get('pending', 0)

    @api.depends_context('lang')
    @api.depends('minimum_approvals', 'approver_ids', 'manager_approval', 'department_manager_approval', 'chief_officer_approval')
    def _compute_minimum_approvals_exceed_warning(self):
        minimum_approvals_exceed_warning = _(
            "Your minimum approval exceeds the total of default approvers."
            " Please either reduce the Minimum Approvals or add more approvers."
            )
        self.minimum_approvals_exceed_warning = False
        for r in self:
            approvals = len(r.approver_ids) + int(r.manager_approval != 'no') + int(r.department_manager_approval != 'no') + int(r.chief_officer_approval != 'no')
            if r.minimum_approvals > approvals:
                r.minimum_approvals_exceed_warning = minimum_approvals_exceed_warning

    @api.constrains('approver_ids')
    def _check_approver_ids(self):
        for record in self:
            if len(record.approver_ids) != len(record.approver_ids.user_id):
                raise ValidationError(_('An user may not be in the approver list multiple times.'))

    @api.constrains('minimum_approvals', 'approver_ids', 'manager_approval', 'department_manager_approval', 'chief_officer_approval')
    def _check_minimum_approvals(self):
        for record in self:
            manager = int(record.manager_approval == 'required')
            department = int(record.department_manager_approval == 'required')
            chief = int(record.chief_officer_approval == 'required')
            required_approver_count = len(record.approver_ids.filtered('required')) + manager + department + chief
            if record.minimum_approvals < required_approver_count:
                raise ValidationError(_("Minimum Approval must be equal or superior to the sum of required Approvers."))

    @api.constrains('sequential_approvals')
    def _check_sequential_approvals(self):
        for record in self.filtered('sequential_approvals'):
            if record.manager_approval == 'optional':
                raise ValidationError(_("Sequential approvals is not allowed for the request type that has optional manager approval."))
            if record.department_manager_approval == 'optional':
                raise ValidationError(_("Sequential approvals is not allowed for the request type that has optional department manager approval."))
            if record.chief_officer_approval == 'optional':
                raise ValidationError(_("Sequential approvals is not allowed for the request type that has optional chief officer approval."))
            if any(not approver.required for approver in record.approver_ids):
                raise ValidationError(_("Sequential approvals is not allowed for the request type that has optional approvers."))

    def _count_required_appovers(self):
        manager_approval = int(self.manager_approval == 'required')
        department_manager_approval = int(self.department_manager_approval == 'required')
        chief_officer_approval = int(self.chief_officer_approval == 'required')
        return len(self.approver_ids.filtered('required')) + manager_approval + department_manager_approval + chief_officer_approval

    def _get_action(self, action_xmlid):
        action = self.env['ir.actions.act_window']._for_xml_id(action_xmlid)
        if self:
            action['display_name'] = self.display_name
        context = literal_eval(action['context'])
        context.update({
            'search_default_approval_type_id': [self.id],
            'default_approval_type_id': self.id,
            'default_company_id': self.company_id.id,
        })
        action['context'] = context
        return action

    def action_view_requests(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window'].with_context({'active_id': self.id})._for_xml_id('xb_approvals.approval_type_2_request_all_action')
        action['display_name'] = _("%(name)s", name=self.name)
        context = action['context'].replace('active_id', str(self.id))
        context = literal_eval(context)
        context.update({
            'create': self.active,
            })
        action['context'] = context
        return action

    def create_request(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": "approval.request",
            "views": [[False, "form"]],
            "context": {
                'default_approval_type_id': self.id,
            },
        }

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            sequence_code = vals.get('sequence_code', 'DEFAULT')
            sequence = self.env['ir.sequence'].sudo().create({
                'name': _('Sequence') + ' ' + sequence_code,
                'padding': 5,
                'prefix': sequence_code,
                'company_id': vals.get('company_id'),
            })
            vals['sequence_id'] = sequence.id
        return super().create(vals_list)

    def write(self, vals):
        if 'sequence_code' in vals:
            for approval_type in self:
                sequence_vals = {
                    'name': _('Sequence') + ' ' + vals['sequence_code'],
                    'padding': 5,
                    'prefix': vals['sequence_code'],
                }
                if approval_type.sequence_id:
                    approval_type.sequence_id.sudo().write(sequence_vals)
                else:
                    sequence_vals['company_id'] = vals.get('company_id', approval_type.company_id.id)
                    sequence = self.env['ir.sequence'].sudo().create(sequence_vals)
                    approval_type.sequence_id = sequence
        if 'company_id' in vals:
            for approval_type in self:
                if approval_type.sequence_id:
                    approval_type.sequence_id.sudo().company_id = vals.get('company_id')
        return super().write(vals)

    def _get_deadline(self):
        return fields.Date.today() + relativedelta(days=self.days_to_approve or 0)


    def _get_approvers(self, request):
        assert request.approval_type_id == self, "The request type of the request must be the same as the current approval type."
        if self.manager_approval != 'no':
            manager = request.employee_id.parent_id
            if manager:
                manager_user_id = manager.user_id.id
                manager_required = self.manager_approval == 'required'
                yield (manager_user_id, manager_required, 10)
        if self.department_manager_approval != 'no':
            department_manager = request.department_id.manager_id
            if department_manager:
                department_manager_user_id = department_manager.user_id.id
                department_manager_required = self.department_manager_approval == 'required'
                yield (department_manager_user_id, department_manager_required, 20)
        if self.chief_officer_approval != 'no':
            chief_officer = request.department_id.parent_id.manager_id
            if chief_officer:
                chief_officer_user_id = chief_officer.user_id.id
                chief_officer_required = self.chief_officer_approval == 'required'
                yield (chief_officer_user_id, chief_officer_required, 30)
        for approver in self.approver_ids:
            yield (approver.user_id.id, approver.required, 40 + approver.sequence)
