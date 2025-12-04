from odoo import api, fields, models, _


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    module_xb_project_issue_sheet = fields.Selection(related='company_id.module_xb_project_issue_sheet',
                                                     readonly=False,
                                                     string='Timesheets On Issues')
