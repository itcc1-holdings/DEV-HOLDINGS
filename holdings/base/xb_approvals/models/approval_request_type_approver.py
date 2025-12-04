from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ApprovalTypeApprover(models.Model):
    _name = 'approval.request.type.approver'
    _table = 'type_approval_user_line'
    _description = "Approval Type Approver"
    _order = 'sequence, id'
    _rec_name = 'user_id'

    sequence = fields.Integer(string='Sequence', default=10)
    request_type_id = fields.Many2one('approval.request.type', string='Request Type', required=True, ondelete='cascade')
    company_id = fields.Many2one('res.company', related='request_type_id.company_id')
    user_id = fields.Many2one(
        'res.users', string='Approver', required=True,
        check_company=True,
        domain="[('share', '=', False), ('company_ids', '=', company_id), ('id', 'not in', existing_user_ids)]",
        help="Only users that belong to the group Approval Officer can be added here."
        )
    required = fields.Boolean(
        string='Required', default=False,
        help="If enabled, the related approval requests require this user to approve."
        )

    existing_user_ids = fields.Many2many('res.users', compute='_compute_existing_user_ids')

    @api.depends('request_type_id')
    def _compute_existing_user_ids(self):
        for record in self:
            record.existing_user_ids = record.request_type_id.approver_ids.user_id
