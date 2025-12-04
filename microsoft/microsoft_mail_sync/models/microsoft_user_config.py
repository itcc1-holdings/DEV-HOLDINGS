# -*- coding: utf-8 -*-
import logging
import requests
import json
from datetime import datetime, timedelta
from odoo import api, fields, models, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class MicrosoftUserConfig(models.Model):
    _inherit = "microsoft.user.config"

    # Mail sync fields
    sync_mail = fields.Boolean(
        string="Sync Mail",
        default=False,
        help="Enable email synchronization",
    )
    sync_frequency_mail = fields.Selection(
        [
            ("15", "Every 15 minutes"),
            ("30", "Every 30 minutes"),
            ("60", "Every hour"),
            ("120", "Every 2 hours"),
            ("240", "Every 4 hours"),
            ("480", "Every 8 hours"),
            ("1440", "Daily"),
        ],
        string="Mail Sync Frequency",
        default="30",
        help="How often to sync emails",
    )

    # Mail sync status
    mail_last_sync = fields.Datetime(string="Last Mail Sync")
    mail_sync_status = fields.Selection(
        [
            ("not_synced", "Not Synced"),
            ("syncing", "Syncing"),
            ("success", "Success"),
            ("error", "Error"),
        ],
        string="Mail Sync Status",
        default="not_synced",
    )
    mail_sync_error = fields.Text(string="Mail Sync Error")

    # Mail statistics
    total_emails = fields.Integer(string="Total Emails", default=0)
    synced_emails = fields.Integer(string="Synced Emails", default=0)
    failed_emails = fields.Integer(string="Failed Emails", default=0)

    def action_fetch_mail(self):
        """Pull emails for this user"""
        self.ensure_one()

        if not self.sync_mail:
            raise UserError(_("Mail pull is not enabled for this user"))

        try:
            self.mail_sync_status = "syncing"
            self._sync_user_emails()

            self.mail_sync_status = "success"
            self.mail_last_sync = fields.Datetime.now()
            self.mail_sync_error = False

            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": _("Success"),
                    "message": _("Mail pull completed successfully!"),
                    "type": "success",
                },
            }

        except Exception as e:
            self.mail_sync_status = "error"
            self.mail_sync_error = str(e)
            _logger.error("Mail pull failed for user %s: %s", self.user_id.name, str(e))
            raise UserError(_("Mail pull failed: %s") % str(e))

    def action_push_mail(self):
        """Push emails for this user"""
        self.ensure_one()

        if not self.sync_mail:
            raise UserError(_("Mail push is not enabled for this user"))

        return {
            "name": _("Push Mail to Microsoft"),
            "type": "ir.actions.act_window",
            "res_model": "microsoft.mail.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"active_id": self.id},
        }
        # try:
        #     self.mail_sync_status = "syncing"
        #     self._sync_user_emails()

        #     self.mail_sync_status = "success"
        #     self.mail_last_sync = fields.Datetime.now()
        #     self.mail_sync_error = False

        #     return {
        #         "type": "ir.actions.client",
        #         "tag": "display_notification",
        #         "params": {
        #             "title": _("Success"),
        #             "message": _("Mail push completed successfully!"),
        #             "type": "success",
        #         },
        #     }

        # except Exception as e:
        #     self.mail_sync_status = "error"
        #     self.mail_sync_error = str(e)
        #     _logger.error("Mail push failed for user %s: %s", self.user_id.name, str(e))
        #     raise UserError(_("Mail push failed: %s") % str(e))

    def action_view_emails(self):
        """View synced emails for this user"""
        self.ensure_one()

        return {
            "name": _("Microsoft Emails - %s") % self.user_id.name,
            "type": "ir.actions.act_window",
            "res_model": "mail.message",
            "view_mode": "tree,form",
            "domain": [
                ("microsoft_message_id", "!=", False),
                ("author_id", "=", self.user_id.partner_id.id),
            ],
            "context": {
                "default_author_id": self.user_id.partner_id.id,
                "search_default_microsoft_emails": self.user_id.id,
            },
        }

    def _sync_user_emails(self):
        """Sync emails for the configured user"""
        self.ensure_one()

        credentials = self.env[
            "microsoft.client.credentials"
        ].get_active_configuration()
        user_identifier = self.get_microsoft_user_identifier()

        if not user_identifier:
            raise UserError(_("No Microsoft user identifier configured"))

        # Sync emails
        self._sync_emails(credentials, user_identifier)

    def _sync_emails(self, credentials, user_identifier):
        """Sync emails for the user"""
        try:
            # Get user emails (last 100 emails)
            emails_data = credentials.call_graph_api(
                f"/users/{user_identifier}/messages",
                params={"$top": 100, "$orderby": "receivedDateTime desc"},
            )

            if emails_data and "value" in emails_data:
                emails = emails_data["value"]
                self.total_emails = len(emails)

                synced_count = 0
                failed_count = 0

                # Process each email
                for email_data in emails:
                    try:
                        self._process_email(email_data)
                        synced_count += 1
                    except Exception as e:
                        failed_count += 1
                        _logger.error(
                            "Failed to process email %s: %s",
                            email_data.get("id"),
                            str(e),
                        )

                self.synced_emails = synced_count
                self.failed_emails = failed_count

        except Exception as e:
            _logger.error(
                "Failed to sync emails for user %s: %s", self.user_id.name, str(e)
            )
            raise

    def _process_email(self, email_data):
        """Process a single email from Microsoft Graph API"""
        message_id = email_data.get("id")
        subject = email_data.get("subject", "No Subject")

        # Get email details
        body = email_data.get("body", {}).get("content", "")
        received_date = email_data.get("receivedDateTime")
        from_address = (
            email_data.get("from", {}).get("emailAddress", {}).get("address", "")
        )
        from_name = email_data.get("from", {}).get("emailAddress", {}).get("name", "")
        to_recipients = email_data.get("toRecipients", [])
        cc_recipients = email_data.get("ccRecipients", [])
        bcc_recipients = email_data.get("bccRecipients", [])
        importance = email_data.get("importance", "normal")
        is_read = email_data.get("isRead", False)

        # Parse received date
        # received_datetime = None
        # if received_date:
        #     dt = datetime.fromisoformat(received_date.replace("Z", "+00:00"))
        #     received_datetime = dt.replace(tzinfo=None)
        received_datetime = self._graph_to_odoo_datetime(received_date)

        # Get recipient emails
        to_emails = [
            recipient.get("emailAddress", {}).get("address", "")
            for recipient in to_recipients
        ]
        cc_emails = [
            recipient.get("emailAddress", {}).get("address", "")
            for recipient in cc_recipients
        ]
        bcc_emails = [
            recipient.get("emailAddress", {}).get("address", "")
            for recipient in bcc_recipients
        ]

        # Create or update email message
        email_vals = {
            "subject": subject,
            "body": body,
            "author_id": self.user_id.partner_id.id,
            "microsoft_message_id": message_id,
            "microsoft_from_email": from_address,
            "microsoft_from_name": from_name,
            "microsoft_to_emails": ", ".join(to_emails),
            "microsoft_cc_emails": ", ".join(cc_emails),
            "microsoft_bcc_emails": ", ".join(bcc_emails),
            "microsoft_importance": importance,
            "microsoft_is_read": is_read,
            "date": received_datetime,
            "message_type": "email",
        }

        # Check if email exists
        existing_email = self.env["mail.message"].search(
            [("microsoft_message_id", "=", message_id)], limit=1
        )

        if existing_email:
            existing_email.write(email_vals)
        else:
            self.env["mail.message"].create(email_vals)

    def action_sync_all(self):
        """Override to include mail sync"""
        self.ensure_one()

        if self.sync_mail:
            return self.action_fetch_mail()
        else:
            return super(MicrosoftUserConfig, self).action_sync_all()

    @api.model
    def sync_all_mail_configurations(self):
        """Sync all active mail configurations"""
        configs = self.search(
            [
                ("is_active", "=", True),
                ("sync_mail", "=", True),
                "|",
                (
                    "mail_last_sync",
                    "<=",
                    fields.Datetime.now()
                    - timedelta(minutes=int(self.sync_frequency_mail)),
                ),
                ("mail_last_sync", "=", False),
            ]
        )

        for config in configs:
            try:
                config.action_fetch_mail()
            except Exception as e:
                _logger.error(
                    "Failed to sync emails for configuration %s: %s",
                    config.name,
                    str(e),
                )

    def _call_mail_api(
        self, endpoint="/messages", method="GET", data=None, params=None
    ):
        credentials, user_indentify = self._get_graph_info()
        url = f"/users/{user_indentify}" + (endpoint or "")

        return credentials.call_graph_api(
            endpoint=url, method=method, data=data, params=params
        )

    def _handle_push_mail_ms(self, mail):
        """Handle pushing a local mail to Microsoft Mail"""
        self.ensure_one()
        try:
            mail_data = self._map_to_mail_ms(mail)

            if mail.microsoft_message_id:
                self._call_mail_api(
                    f"/messages/{mail.microsoft_message_id}",
                    method="PATCH",
                    data=mail_data,
                )
                mail._mark_synced()

            response = self._call_mail_api(
                method="POST",
                data=mail_data,
            )
            if response and "id" in response:
                mail._mark_synced(response["id"])

        except Exception as e:
            _logger.error(f"Failed to sync mail {mail.subject}: {str(e)}")
            mail._mark_sync_error(str(e))

    def _map_to_mail_ms(self, mail):
        to_emails = mail.microsoft_to_emails or ""
        if not isinstance(to_emails, str):
            to_emails = str(to_emails or "")
        return {
            "subject": mail.subject,
            "importance": mail.microsoft_importance,
            "body": {
                "contentType": "HTML",  # hoặc "Text"
                "content": mail.body or "",
            },
            "toRecipients": [
                {"emailAddress": {"address": email.strip()}}
                for email in to_emails.split(",")
                if email.strip()
            ],
        }
