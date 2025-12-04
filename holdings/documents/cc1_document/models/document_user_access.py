from odoo import models, api, _, fields


class DocumentUserAssess(models.Model):
    _inherit = 'document.user.access'

    access_request_id = fields.Many2one('document.user.access.request', string="Access Request")

    def _set_approved(self):
        super(DocumentUserAssess, self)._set_approved()
        # done activity
        activities = self.activity_search(
            ['cc1_document.mail_document_activity_type_request_access']
        )
        if activities:
            activities.action_feedback()
