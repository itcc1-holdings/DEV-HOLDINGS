# -*- coding: utf-8 -*-
import logging

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)


class MicrosoftMailWizard(models.TransientModel):
    _name = "microsoft.mail.wizard"
    _description = "Microsoft Mail Wizard"

    user_config_id = fields.Many2one(
        "microsoft.user.config",
        string="User Configuration",
        default=lambda self: self.env["microsoft.user.config"].search(
            [("user_id", "=", self.env.user.id)], limit=1
        ),
    )
    email_ids = fields.Many2many("mail.message", string="Emails to Push")
    sync_type = fields.Selection(
        [
            ("sync_all", "Sync All Available Emails"),
            ("sync_unread", "Sync Only Unread Emails"),
            ("sync_important", "Sync Only Important Emails"),
            ("sync_date_range", "Sync All Emails In Time Range"),
        ],
    )
    date_from = fields.Date(string="From Date")
    date_to = fields.Date(string="To Date")
    available_emails_count = fields.Integer(
        string="Available Emails", compute="_compute_available_emails"
    )
    selected_emails_count = fields.Integer(
        string="Selected Emails", compute="_compute_selected_emails"
    )

    @api.depends("sync_type", "date_from", "date_to")
    def _compute_available_emails(self):
        """Compute the count of available emails based on filters"""
        for record in self:
            domain = self._get_email_domain()
            record.available_emails_count = self.env["mail.message"].search_count(
                domain
            )

    @api.depends("email_ids")
    def _compute_selected_emails(self):
        """Compute the count of selected emails"""
        for record in self:
            record.selected_emails_count = len(record.email_ids)

    def _get_email_domain(self):
        """Get domain for filtering available emails"""
        domain = [
            ("author_id", "=", self.user_config_id.user_id.partner_id.id),
        ]

        match self.sync_type:
            case "sync_unread":
                domain.append(("microsoft_is_read", "=", False))
            case "sync_important":
                domain.append(("microsoft_importance", "=", True))
            case "sync_date_range":
                if self.date_from:
                    domain.append(("create_date", ">=", self.date_from))

                if self.date_to:
                    domain.append(("create_date", "<=", self.date_to))

        return domain

    def action_load_emails(self):
        """Load emails based on current filters"""
        domain = self._get_email_domain()
        emails = self.env["mail.message"].search(
            domain, limit=1000
        )  # Limit to 1000 emails

        if not emails:
            raise UserError(_("No emails found matching the current filters."))

        self.email_ids = emails
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Success"),
                "message": _("Loaded %d emails.") % len(emails),
                "type": "success",
            },
        }

    def action_push_selected_emails(self):
        """Push selected emails to Microsoft"""
        if self.sync_type or self.sync_type is None:
            domain = self._get_email_domain()
            emails = self.env["mail.message"].search(domain, limit=1000)
            self.email_ids = [(6, 0, emails.ids)]

        if not self.email_ids:
            raise UserError("No emails to push. Please select emails you want to push")

        try:
            success_count = 0
            error_count = 0

            for email in self.email_ids:
                try:
                    self.user_config_id._handle_push_mail_ms(email)
                    success_count += 1
                except Exception as e:
                    email.write(
                        {
                            "microsoft_sync_status": "sync_error",
                            "microsoft_sync_error": str(e),
                        }
                    )
                    error_count += 1

            # Update user config statistics
            self.user_config_id.write(
                {
                    "synced_emails": self.user_config_id.synced_emails + success_count,
                    "failed_emails": self.user_config_id.failed_emails + error_count,
                }
            )

            message = f"Successfully pushed {success_count} emails."
            if error_count > 0:
                message += f"{error_count} emails failed."

            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": "Push Complete",
                    "message": message,
                    "type": "success" if error_count == 0 else "warning",
                },
            }

        except Exception as e:
            # Reset sync status on error
            self.email_ids.write({"microsoft_sync_status": "not_synced"})
            raise UserError(_("Failed to push emails: %s") % str(e))

    def action_select_all_available(self):
        """Select all available emails based on current filters"""
        domain = self._get_email_domain()
        emails = self.env["mail.message"].search(domain, limit=1000)
        self.email_ids = [(6, 0, emails.ids)]
        # Reload the wizard so email_ids are visible immediately

        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "new",
            "context": self.env.context,
        }

    # def action_clear_selection(self):
    #     """Clear current email selection"""
    #     self.email_ids = False
    #     return {
    #         "type": "ir.actions.client",
    #         "tag": "display_notification",
    #         "params": {
    #             "title": _("Cleared"),
    #             "message": _("Email selection cleared."),
    #             "type": "info",
    #         },
    #     }
