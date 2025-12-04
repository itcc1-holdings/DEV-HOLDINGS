# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class MailMessage(models.Model):
    _inherit = "mail.message"

    # Microsoft Email integration fields
    microsoft_message_id = fields.Char(string="Microsoft Message ID", index=True)
    microsoft_from_email = fields.Char(string="Microsoft From Email")
    microsoft_from_name = fields.Char(string="Microsoft From Name")
    microsoft_to_emails = fields.Text(string="Microsoft To Emails")
    microsoft_cc_emails = fields.Text(string="Microsoft CC Emails")
    microsoft_bcc_emails = fields.Text(string="Microsoft BCC Emails")
    microsoft_importance = fields.Selection(
        [("low", "Low"), ("normal", "Normal"), ("high", "High")],
        string="Microsoft Importance",
        default="normal",
    )
    microsoft_is_read = fields.Boolean(string="Microsoft Is Read", default=False)

    # Sync status
    microsoft_sync_status = fields.Selection(
        [
            ("not_synced", "Not Synced"),
            ("synced", "Synced"),
            ("sync_error", "Sync Error"),
        ],
        string="Microsoft Sync Status",
        default="not_synced",
        compute="_compute_microsoft_sync_status",
        store=True,
    )

    microsoft_last_sync = fields.Datetime(string="Last Microsoft Sync")
    microsoft_sync_error = fields.Text(string="Microsoft Sync Error")

    @api.depends("microsoft_message_id", "microsoft_sync_error")
    def _compute_microsoft_sync_status(self):
        """Compute Microsoft sync status based on message ID and errors"""
        for record in self:
            if record.microsoft_message_id:
                record.microsoft_sync_status = "synced"
            elif record.microsoft_sync_error:
                record.microsoft_sync_status = "sync_error"
            else:
                record.microsoft_sync_status = "not_synced"

    @api.model
    def _mark_synced(self, microsoft_message_id=None):
        self.write(
            {
                "microsoft_sync_status": "synced",
                "microsoft_last_sync": fields.Datetime.now(),
                "microsoft_message_id": microsoft_message_id
                or self.microsoft_message_id,
            }
        )

    @api.model
    def _mark_sync_error(self, message=None):
        self.write(
            {
                "microsoft_sync_status": "sync_error",
                "microsoft_sync_error": message or "Sync mail error",
            }
        )
