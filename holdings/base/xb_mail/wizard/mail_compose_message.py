from odoo import fields, models, api, _


class MailComposeMessage(models.TransientModel):
    _inherit = 'mail.compose.message'

    force_notify_email = fields.Boolean(compute='_compute_force_notify_email', store=True, readonly=False)

    @api.depends('template_id.force_notify_email')
    def _compute_force_notify_email(self):
        for record in self:
            record.force_notify_email = record.template_id.force_notify_email

    def _action_send_mail_comment(self, res_ids):
        """ Send in comment mode. It calls message_post on model, or the generic
        implementation of it if not available (as message_notify). """
        return super(MailComposeMessage, self.with_context(force_notify_email=self.force_notify_email))._action_send_mail_comment(res_ids)
