from odoo import models, fields, api, _


class RequestApprovalUserLine(models.AbstractModel):
    _name = 'request.approval.user.line'
    _table = 'request_approval_user_line1'
    _description = "Exists for easy migrate model rename"

class ApprovalStateMixin(models.AbstractModel):
    _name = 'approval.state.mixin'
    _description = "Exists for easy migrate model remove"

class ApprovalStateMixin(models.AbstractModel):
    _name = 'approval.request.line'
    _description = "Exists for easy migrate model remove"

    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'To Approve'),
        ('validate', 'Approved'),
        ('done', 'Done'),
        ('refuse', 'Refused'),
        ('cancel', 'Cancelled')])



class ApprovalRequestApprover(models.Model):
    _name = 'approval.request.approver'
    _table = 'request_approval_user_line'
    _rec_name = 'user_id'
    _description = "Request Approval User"
    _order = 'sequence, id'

    _check_company_auto = True

    sequence = fields.Integer(string='Sequence', default=10)
    user_id = fields.Many2one(
        'res.users', string='Approver', required=True, check_company=True,
        domain="[('share', '=', False), ('company_ids', '=', company_id)]")
    existing_request_user_ids = fields.Many2many('res.users', compute='_compute_existing_request_user_ids')
    required = fields.Boolean(
        string='Required', default=False, readonly=True,
        help="If enabled, the related approval requests require this user to approve."
        )
    approval_id = fields.Many2one('approval.request', string='Request', required=True, ondelete='cascade')
    company_id = fields.Many2one('res.company', related='approval_id.company_id', store=True, readonly=True, index=True)
    state = fields.Selection([
        ('new', 'New'),
        ('pending', 'To Approve'),
        ('waiting', 'Waiting'),
        ('approved', 'Approved'),
        ('refused', 'Refused'),
        ('cancel', 'Cancel')], string="Status", default="new", readonly=True, required=True)

    slots = fields.Integer("Slots", default=1, help="Number of slots for this approver")
    date = fields.Datetime(
        string='Date', readonly=True,
        help="The latest date and time at which the approver takes action of either refusing or approving the request."
        )
    type_approver = fields.Boolean(compute='_compute_type_approver')
    can_edit = fields.Boolean(compute='_compute_can_edit')
    can_edit_user_id = fields.Boolean(compute='_compute_can_edit', help="Simple users should not be able to remove themselves as approvers because they will lose access to the record if they misclick.")

    _sql_constraints = [
        ("check_slots", "CHECK(slots > 0)", "The number of slots must be greater than 0."),
    ]

    @api.depends('approval_id.request_owner_id', 'approval_id.approver_ids.user_id')
    def _compute_existing_request_user_ids(self):
        for approver in self:
            approver.existing_request_user_ids = \
                self.mapped('approval_id.approver_ids.user_id')._origin \
              | self.approval_id.request_owner_id._origin

    @api.depends('type_approver', 'user_id')
    def _compute_type_approver(self):
        for approver in self:
            approver.type_approver = approver.user_id in approver.approval_id.approval_type_id.approver_ids.user_id

    @api.depends_context('uid')
    @api.depends('user_id', 'type_approver')
    def _compute_can_edit(self):
        is_user = self.env.user.has_group('xb_approvals.group_approval_officer')
        for approval in self:
            approval.can_edit = not approval.user_id or not approval.type_approver or is_user
            approval.can_edit_user_id = is_user or approval.approval_id.request_owner_id == self.env.user or not approval.user_id

    def write(self, vals):
        if 'state' in vals:
            vals['date'] = fields.Datetime.now()
        return super(ApprovalRequestApprover, self).write(vals)


    def action_approve(self):
        self.approval_id.action_approve(self)

    def action_refuse(self, reason=''):
        self.approval_id._action_refuse(self, reason)

    def action_refuse_with_reason(self):
        return {
            'name': _('Approval Refuse'),
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'approval.request.confirm',
            'target': 'new',
            'context': {
                'default_approver_id': self.id,
                'default_type': 'refuse',
            },
        }

    def _create_activity(self):
        for approver in self:
            approver.approval_id.activity_schedule(
                'xb_approvals.mail_act_approval',
                user_id=approver.user_id.id)

    def _status_list(self):
        status_lst = []
        for approver in self:
            status_lst.extend([approver.state] * approver.slots)
        return status_lst
