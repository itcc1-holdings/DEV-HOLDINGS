from odoo import models, api, _


class ResCompany(models.Model):
    _inherit = 'res.company'

    def _prepare_approval_request_type_data(self):
        self.ensure_one()
        return {
            'name': _("General"),
            'type': 'generic',
            'company_id': self.id,
            'manager_approval': 'required',
            'approver_ids': [(0, 0, {
                'required': True,
                'user_id': self.env.ref('base.user_admin').id
                })],
            'minimum_approvals': 2
            }

    def _prepare_approval_request_type_vals_list(self):
        RequestType = self.env['approval.request.type'].sudo()
        vals_list = []
        for r in self:
            request = RequestType.search([('company_id', '=', r.id), ('type', '=', 'generic')], limit=1)
            if not request:
                vals_list.append(r._prepare_approval_request_type_data())
        return vals_list

    def _generate_approval_request_type(self):
        vals_list = self._prepare_approval_request_type_vals_list()
        if vals_list:
            return self.env['approval.request.type'].sudo().create(self._prepare_approval_request_type_vals_list())

    @api.model_create_multi
    def create(self, vals_list):
        companies = super(ResCompany, self).create(vals_list)
        companies._generate_approval_request_type()
        return companies
