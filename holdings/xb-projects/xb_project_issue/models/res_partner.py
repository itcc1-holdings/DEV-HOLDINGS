from odoo import fields, models

class ResPartner(models.Model):
    _inherit = 'res.partner'

    issue_count = fields.Integer(compute='_compute_issue_count', string='Project Issues')

    def _compute_issue_count(self):
        for record in self.filtered(lambda l: l.commercial_partner_id):
            record.issue_count = self.env['project.issue'].search_count([('partner_id', 'child_of', record.commercial_partner_id.id)])
