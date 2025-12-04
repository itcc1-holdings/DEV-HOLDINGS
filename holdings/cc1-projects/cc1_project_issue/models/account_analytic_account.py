from odoo import fields, models, api, _


class AccountAnalytic(models.Model):
    _inherit = 'account.analytic.account'

    issue_transfer_limit_employee_level = fields.Integer(string="Issue Transfer Limit Employee Level", default=1)