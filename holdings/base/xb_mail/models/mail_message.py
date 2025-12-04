from odoo import api, models

class MailMessage(models.Model):
    _inherit = 'mail.message'

    def _validate_access_for_current_persona(self, operation):
        self.ensure_one()
        if not self:
            return False
        if self._context.get('add_message_reaction') and self.model == 'discuss.channel':
            return super()._validate_access_for_current_persona(self.env['discuss.channel']._mail_post_access)
        return super()._validate_access_for_current_persona(operation)
