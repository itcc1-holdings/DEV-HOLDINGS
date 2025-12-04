from odoo import models, fields


class MailActivityType(models.Model):
    _inherit = "mail.activity.type"

    category = fields.Selection(selection_add=[('grant_document_access', 'Grant Document Access')], ondelete={'grant_document_access': 'set default'})
