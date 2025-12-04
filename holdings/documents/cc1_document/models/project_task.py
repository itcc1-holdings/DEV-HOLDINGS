from odoo import fields, models, api, _


class ProjectTask(models.Model):
    _inherit = 'project.task'

    office_documentary_id = fields.Many2one('office.documentary', string="Documentary")
    office_documentary_code = fields.Char(related='office_documentary_id.code', string="Documentary Code")

    def action_open_office_documentary(self):
        action = self.env['ir.actions.act_window']._for_xml_id('xb_office.office_documentary_all_action')
        action['res_id'] = self.office_documentary_id.id
        action['views'] = [[False, 'form']]
        return action