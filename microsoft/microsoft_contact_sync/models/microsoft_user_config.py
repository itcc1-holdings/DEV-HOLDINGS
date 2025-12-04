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

    # Contact sync fields
    sync_contact = fields.Boolean(
        string="Sync Contact", default=False, help="Enable contact synchronization"
    )
    sync_frequency_contact = fields.Selection(
        [
            ("15", "Every 15 minutes"),
            ("30", "Every 30 minutes"),
            ("60", "Every hour"),
            ("120", "Every 2 hours"),
            ("240", "Every 4 hours"),
            ("480", "Every 8 hours"),
            ("1440", "Daily"),
        ],
        string="Contact Sync Frequency",
        default="30",
        help="How often to sync contacts",
    )

    # Contact sync status
    contact_last_sync = fields.Datetime(string="Last Contact Sync")
    contact_sync_status = fields.Selection(
        [
            ("not_synced", "Not Synced"),
            ("syncing", "Syncing"),
            ("success", "Success"),
            ("error", "Error"),
        ],
        string="Contact Sync Status",
        default="not_synced",
    )
    contact_sync_error = fields.Text(string="Contact Sync Error")
    contact_delta_link = fields.Char(
        string="Microsoft Contact Delta Link", readonly=True
    )

    # Contact statistics
    total_contacts = fields.Integer(string="Total Contacts", default=0)
    synced_contacts = fields.Integer(string="Synced Contacts", default=0)
    failed_contacts = fields.Integer(string="Failed Contacts", default=0)

    def action_fetch_contact(self):
        """Pull contacts for this user"""
        self.ensure_one()

        if not self.sync_contact:
            raise UserError("Contact pull is not enabled for this user")

        self.contact_sync_status = "syncing"
        try:
            self.env["res.partner.service"]._sync_user_contacts(self)
            self.contact_sync_status = "success"
            self.contact_last_sync = fields.Datetime.now()
            self.contact_sync_error = False

            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": "Success",
                    "message": "Contact pull completed successfully!",
                    "type": "success",
                },
            }

        except Exception as e:
            self.contact_sync_status = "error"
            self.contact_sync_error = str(e)
            _logger.error(f"Contact pull failed for user {self.user_id.name}: {str(e)}")
            raise UserError(f"Contact pull failed: {str(e)}")

    def action_push_contact(self):
        """Push contacts for this user"""
        self.ensure_one()

        return {
            "name": "Push Contacts to Microsoft",
            "type": "ir.actions.act_window",
            "res_model": "microsoft.contact.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"active_id": self.id},
        }

        # if not self.sync_contact:
        #     raise UserError(_("Contact push is not enabled for this user"))

        # try:
        #     self.contact_sync_status = "syncing"
        #     self._sync_user_contacts()

        #     self.contact_sync_status = "success"
        #     self.contact_last_sync = fields.Datetime.now()
        #     self.contact_sync_error = False

        #     return {
        #         "type": "ir.actions.client",
        #         "tag": "display_notification",
        #         "params": {
        #             "title": _("Success"),
        #             "message": _("Contact push completed successfully!"),
        #             "type": "success",
        #         },
        #     }

        # except Exception as e:
        #     self.contact_sync_status = "error"
        #     self.contact_sync_error = str(e)
        #     _logger.error(
        #         "Contact push failed for user %s: %s", self.user_id.name, str(e)
        #     )
        #     raise UserError(_("Contact push failed: %s") % str(e))

    def action_view_contacts(self):
        """View synced contacts for this user"""
        self.ensure_one()

        return {
            "name": _("Microsoft Contacts - %s") % self.user_id.name,
            "type": "ir.actions.act_window",
            "res_model": "res.partner",
            "view_mode": "tree,form",
            "domain": [
                ("microsoft_contact_id", "!=", False),
            ],
            "context": {
                "default_user_id": self.user_id.id,
                "search_default_microsoft_contacts": self.user_id.id,
            },
        }

    def _sync_user_contacts(self):
        """Sync contacts for the configured user"""
        self.ensure_one()

        credentials = self.env[
            "microsoft.client.credentials"
        ].get_active_configuration()
        user_identifier = self.get_microsoft_user_identifier()

        if not user_identifier:
            raise UserError(_("No Microsoft user identifier configured"))

        # Sync contacts
        self._sync_contacts(credentials, user_identifier)

    def _sync_contacts(self, credentials, user_identifier):
        """Sync contacts for the user"""
        try:
            # Get user contacts
            contacts_data = credentials.call_graph_api(
                f"/users/{user_identifier}/contacts"
            )

            if contacts_data and "value" in contacts_data:
                contacts = contacts_data["value"]
                self.total_contacts = len(contacts)

                synced_count = 0
                failed_count = 0

                # Process each contact
                for contact_data in contacts:
                    try:
                        self._process_contact(contact_data)
                        synced_count += 1
                    except Exception as e:
                        failed_count += 1
                        _logger.error(
                            "Failed to process contact %s: %s",
                            contact_data.get("id"),
                            str(e),
                        )

                self.synced_contacts = synced_count
                self.failed_contacts = failed_count

        except Exception as e:
            _logger.error(
                "Failed to sync contacts for user %s: %s", self.user_id.name, str(e)
            )
            raise

    def _process_contact(self, contact_data):
        """Process a single contact from Microsoft Graph API"""
        contact_id = contact_data.get("id")
        display_name = contact_data.get("displayName", "No Name")

        # Get contact details
        given_name = contact_data.get("givenName", "")
        surname = contact_data.get("surname", "")
        email_addresses = contact_data.get("emailAddresses", [])
        business_phones = contact_data.get("businessPhones", [])
        mobile_phone = contact_data.get("mobilePhone", "")
        job_title = contact_data.get("jobTitle", "")
        company_name = contact_data.get("companyName", "")

        # Create or update contact
        contact_vals = {
            "name": display_name,
            "first_name": given_name,
            "last_name": surname,
            "email": email_addresses[0].get("address") if email_addresses else "",
            "phone": business_phones[0] if business_phones else "",
            "mobile": mobile_phone,
            "function": job_title,
            "parent_id": False,  # Individual contact
            "is_company": False,
            "user_id": self.user_id.id,
            "microsoft_contact_id": contact_id,
        }

        # Check if contact exists
        existing_contact = self.env["res.partner"].search(
            [("microsoft_contact_id", "=", contact_id)], limit=1
        )

        if existing_contact:
            existing_contact.write(contact_vals)
        else:
            self.env["res.partner"].create(contact_vals)

    def action_sync_all(self):
        """Override to include contact sync"""
        self.ensure_one()

        if self.sync_contact:
            return self.action_fetch_contact()
        else:
            return super(MicrosoftUserConfig, self).action_sync_all()

    @api.model
    def sync_all_contact_configurations(self):
        """Sync all active contact configurations"""
        configs = self.search(
            [
                ("is_active", "=", True),
                ("sync_contact", "=", True),
                "|",
                (
                    "contact_last_sync",
                    "<=",
                    fields.Datetime.now()
                    - timedelta(minutes=int(self.sync_frequency_contact)),
                ),
                ("contact_last_sync", "=", False),
            ]
        )

        for config in configs:
            try:
                config.action_fetch_contact()
            except Exception as e:
                _logger.error(
                    "Failed to sync contacts for configuration %s: %s",
                    config.name,
                    str(e),
                )

    def _call_contact_api(self, endpoint="/contacts", method="GET", payload=None):
        credential, user_identifier = self._get_graph_info()
        url = f"/users/{user_identifier}" + endpoint
        return credential.call_graph_api(url, method, data=payload)

    def _process_push_contact(self, contact):
        self.ensure_one()
        try:
            contact_data = self._build_payload(contact)

            if contact.microsoft_contact_id:
                response = self._call_contact_api(
                    endpoint=f"/contacts/{contact.microsoft_contact_id}",
                    method="PATCH",
                    payload=contact_data,
                )
                contact._mark_synced()
                return

            response = self._call_contact_api(
                endpoint=f"/contacts", method="POST", payload=contact_data
            )
            if response and "id" in response:
                contact.write(
                    {
                        "microsoft_contact_id": response["id"],
                        "microsoft_sync_status": "synced",
                        "microsoft_last_sync": fields.Datetime.now(),
                        "microsoft_sync_error": False,
                    }
                )
        except Exception as e:
            contact.write(
                {
                    "microsoft_sync_status": "synced",
                    "microsoft_last_sync": fields.Datetime.now(),
                    "microsoft_sync_error": False,
                }
            )

    def _build_payload(self, contact):
        contact_data = {
            "givenName": contact.last_name,
            "surname": contact.first_name,
            "emailAddresses": [{"address": contact.email, "name": contact.name}],
            "businessPhones": [],
        }
        # if contact.email:
        # contact_data["emailAddresses"] = [
        #     {"address": contact.email, "name": contact.name}
        # ]

        # if contact.phone:
        #     contact_data["businessPhones"] = [contact.phone]

        return contact_data

    def _mark_sync_contact_success(self):
        super().write(
            {
                "contact_sync_status": "success",
                "contact_last_sync": fields.Datetime.now(),
                "contact_sync_error": False,
            }
        )

    def _mark_sync_contact_failed(self, error_msg):
        super().write(
            {
                "contact_sync_status": "error",
                "contact_last_sync": fields.Datetime.now(),
                "contact_sync_error": error_msg,
            }
        )
