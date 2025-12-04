from odoo import api, fields, models, _


class ResCompany(models.Model):
    _inherit = 'res.company'

    module_xb_project_issue_sheet = fields.Selection([('0', 'Do not track working hours on issues'),
                                                      ('1', 'Activate timesheets on issues')], string='Timesheets On Issues')
