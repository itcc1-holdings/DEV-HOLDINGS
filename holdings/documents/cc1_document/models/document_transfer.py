from odoo import fields, models, api, _


class DocumentTransfer(models.Model):
    _inherit = ['document.transfer', 'document.hash.qr.mixin']
    _name = 'document.transfer'
    _action_view_xml_id = 'xb_document_storage.action_document_transfer_view_only'
    _action_report_xml_id = 'cc1_document.action_report_document_transfer_qr_code'

    access_request_id = fields.Many2one("document.user.access.request", string="Access Request")
    # override, no store qr_code_transfer, open and view qr_code throught report action
    qr_code_transfer = fields.Binary(compute='', store=False)
    owner_id = fields.Many2one("res.users", string="Document Owner")
    is_owner = fields.Boolean(compute="_compute_is_owner")

    @api.depends_context('uid')
    @api.depends('owner_id')
    def _compute_is_owner(self):
        is_admin = self.env.is_admin()
        for rec in self:
            rec.is_owner = is_admin or (rec.owner_id == self.env.user)

    #        o       oooooooo8 ooooooooooo ooooo  ooooooo  oooo   oooo oooooooo8
    #       888    o888     88 88  888  88  888 o888   888o 8888o  88 888
    #      8  88   888             888      888 888     888 88 888o88  888oooooo
    #     8oooo88  888o     oo     888      888 888o   o888 88   8888         888
    #   o88o  o888o 888oooo88     o888o    o888o  88ooo88  o88o    88 o88oooo888

    def _action_in_process(self):
        self.activity_search(['xb_document_base.mail_activity_type_data_to_review']).action_feedback()
        super(DocumentTransfer, self)._action_in_process()

    def _action_set_to_draft(self):
        super(DocumentTransfer, self)._action_set_to_draft()
        self.activity_search(['xb_document_base.mail_activity_type_data_to_review']).action_feedback()

    def _action_submit(self):
        self.activity_search(['xb_document_base.mail_activity_type_data_to_review']).action_feedback()
        super(DocumentTransfer, self)._action_submit()

    def _action_done(self, location_dst=None):
        super(DocumentTransfer, self)._action_done(location_dst)
        self.activity_search(['xb_document_base.mail_activity_type_data_to_review']).action_feedback()

    def _send_activity(self):
        for rec in self:
            if rec.state == 'submit':
                user_receivers = []
                if rec.type in ('transfer', 'return'):
                    user_receivers = rec.receiver_id.user_ids
                elif rec.type == 'lend':
                    user_receivers = rec.sender_id.user_ids
                for user in user_receivers:
                    rec.activity_schedule(
                        'xb_document_base.mail_activity_type_data_to_review',
                        user_id=user.id,
                    )


