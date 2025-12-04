# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
import datetime

from odoo import api, models, _


class ReportOfficeDocumentaryList(models.AbstractModel):
    _name = 'report.cc1_document.report_office_documentary_list'
    _description = 'Office Documentary List Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        data['office_documentary_ids'] = data.get(
            'office_documentary_ids', docids)

        office_documentary_ids = self.env['office.documentary'].search(
            [('id', 'in', data['office_documentary_ids'])])

        return {
            'docs': office_documentary_ids
        }
