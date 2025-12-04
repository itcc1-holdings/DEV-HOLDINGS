from odoo import fields, models, api, _


class MailTemplate(models.Model):
    _inherit = 'mail.template'

    force_notify_email = fields.Boolean(string='Force Notify Email', help="If 'True', the email will be sent even if the recipient is not handled by the inbox.")
