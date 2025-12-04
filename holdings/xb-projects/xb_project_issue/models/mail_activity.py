from odoo import api, exceptions, fields, models, _


class MailActivity(models.Model):
    _inherit = 'mail.activity'

    def action_feedback(self, feedback=False, attachment_ids=None):
        for record in self.filtered(lambda l: l.res_model and l.res_model == 'project.issue'):
            self.env[record.res_model].sudo().browse(record.res_id).write(
                {'date_action_last': fields.Datetime.now()}
            )
        return super(MailActivity, self).action_feedback(feedback=feedback, attachment_ids=attachment_ids)
