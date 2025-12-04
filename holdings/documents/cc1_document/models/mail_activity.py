from odoo import models
from odoo.exceptions import UserError


class MailActivity(models.Model):
    _inherit = "mail.activity"

    def _action_done(self, feedback=False, attachment_ids=False):
        request_access_document_activities = self.filtered(lambda a: a.activity_category == 'grant_document_access')
        request_access_documents = []
        if request_access_document_activities:
            AccessRequestSudo = self.env["document.user.access"].sudo()
            request_access_documents = AccessRequestSudo.search([
                ("activity_ids", "in", request_access_document_activities.ids),
                ('state', '!=', 'approved')
                ])
        result = super()._action_done(feedback=feedback, attachment_ids=attachment_ids)
        for request in request_access_documents:
            request._apply_approved_access()
        return result
