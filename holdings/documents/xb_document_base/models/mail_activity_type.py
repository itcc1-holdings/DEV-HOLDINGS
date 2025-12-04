from odoo import models, fields


class MailActivityType(models.Model):
    _inherit = "mail.activity.type"

    # tag_ids = fields.Many2many('documents.tag')
    workspace_id = fields.Many2one('document.workspace',
                                help="By defining a workspace, the upload activities will generate a document")
