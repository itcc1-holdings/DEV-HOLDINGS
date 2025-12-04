# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.addons.xb_base.exceptions import UserError

class ResCompany(models.Model):
    _inherit = 'res.company'


    @api.model_create_multi
    def create(self, vals_list):
        companies = super(ResCompany, self).create(vals_list)
        standard_project_other = self.env.ref('cc1_project.other_project', raise_if_not_found=False)
        if standard_project_other:
            for company in companies:
                new_project = standard_project_other.sudo().copy(default={'tasks': False})
                new_project.name = 'Other Project (%s)' % (company.name)
                new_project.company_id = company.id
        return companies
