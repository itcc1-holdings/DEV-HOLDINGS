from odoo import fields, models


class ApprovalRequestConfirmWizard(models.TransientModel):
    _name = 'approval.request.confirm'
    _description = 'Approval Request Confirm'

    type = fields.Selection([('force', 'Force Approval'), ('refuse', 'Approver Refuse')], string='Type', required=True)
    approval_id = fields.Many2one('approval.request', string='Request')
    approver_id = fields.Many2one('approval.request.approver', string='Approver')
    reason = fields.Text(string='Reason', required=True)

    def process(self):
        self.ensure_one()
        if self.type == 'force':
            self.approval_id._action_force_approve(self.reason)
        elif self.type == 'refuse':
            self.approver_id.action_refuse(self.reason)
