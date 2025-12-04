from odoo import _, api, fields, models


class MailThread(models.AbstractModel):
    _inherit = 'mail.thread'

    def _notify_get_recipients(self, message, msg_vals, **kwargs):
        recipients_data = super()._notify_get_recipients(message, msg_vals, **kwargs)
        if self._context.get('force_notify_email'):
            for rep in recipients_data:
                rep['notif'] = 'email'
        return recipients_data
