# -*- coding: utf-8 -*-
import logging
from odoo import fields, models

_logger = logging.getLogger(__name__)


class ResPartnerService(models.AbstractModel):
    _name = "res.partner.service"
    _description = "Res Partner Service"
    _inherit = "microsoft.graph.service"

    def _sync_user_contacts(self, user_config):
        user_config.ensure_one()
        params = {}
        delta_endpoint = f"contacts/delta"
        _, user_identifier = user_config.get_user_configuration()
        delta_link = user_config.contact_delta_link or ""

        response = (
            self._graph(delta_link, params=params, prebuilt_url=True)
            if delta_link and delta_link.startswith("http")
            else self._user_graph(user_identifier, delta_endpoint, params=params)
        )
        if not response:
            _logger.error("No response received for contacts sync.")
            return

        for contact_value in response.get("value", []):
            _logger.debug("Processing contact: %s", contact_value)
            if not contact_value.get("id"):
                _logger.warning("Skipping contact with no ID: %s", contact_value)
                continue
            self._apply_contact(user_config, contact_value)
        user_config.contact_delta_link = response.get("@odata.deltaLink", False)
        user_config._mark_sync_contact_success()

    def _sync_user_contact_to_ms(self, user_config, contact_data):
        # TODO: implement sync to MS
        user_config.ensure_one()
        _, user_identifier = user_config.get_user_configuration()
        endpoint = f"/contacts"

        data = self._map_contact_to_ms(contact_data)

        if contact_data.microsoft_contact_id:
            # Update existing task
            _logger.debug(
                "Updating Task in Microsoft Contact with ID: %s",
                data,
            )
            _logger.debug("Updating Task in Microsoft Contact: %s", data)
            self._user_graph(
                user_identifier,
                f"{endpoint}/{contact_data.microsoft_contact_id}",
                method="PATCH",
                data=data,
            )
        else:
            # Create new task
            _logger.debug("Creating new Task in Microsoft Contact: %s", data)
            _logger.debug(
                "Creating Task in Microsoft Contact with data: %s",
                data,
            )
            response = self._user_graph(
                user_identifier, endpoint, method="POST", data=data
            )
            if response and response.get("id"):
                contact_data.microsoft_contact_id = response["id"]

        contact_data._mark_synced()

    def _delete_contact_to_ms(self, user_config, contact_data):
        user_config.ensure_one()

        if not contact_data.microsoft_contact_id:
            _logger.warning(
                "Contact %s has no Microsoft Contact ID, skipping deletion in MS Contacts",
                contact_data.name,
            )
            return

        _, user_identifier = user_config.get_user_configuration()
        endpoint = f"/contacts/{contact_data.microsoft_contact_id}"

        _logger.debug(
            "Deleting contact in Microsoft Contacts with ID: %s",
            contact_data.microsoft_contact_id,
        )
        self._user_graph(user_identifier, endpoint, method="DELETE")

    def _apply_contact(self, user_config, contact_data):
        PARTNER_ENV = self.env["res.partner"]
        vals = self._map_contact_from_ms(user_config, contact_data)
        existing = PARTNER_ENV.search(
            [("microsoft_contact_id", "=", contact_data["id"])], limit=1
        )
        if existing:
            _logger.debug(
                "Updating existing contact %s for user %s",
                existing.name,
                user_config.user_id.name,
            )
            if contact_data.get("@removed"):
                _logger.debug("Contact %s marked as removed, archiving.", existing.name)
                vals["active"] = False
                return

            existing.write(vals)
        else:
            _logger.debug(
                "Creating new contact %s for user %s",
                vals["name"],
                user_config.user_id.name,
            )
            PARTNER_ENV.create(vals)

    def _map_contact_from_ms(self, user_config, contact_data):
        _logger.debug("Mapping contact data from MS: %s", contact_data)
        return {
            "name": contact_data.get("displayName", "Unnamed Contact"),
            "email": contact_data.get("primaryEmailAddress", {}).get("address"),
            # "phone": contact_data.get("businessPhones", [None])[0] or "",
            "microsoft_contact_id": contact_data.get("id"),
            # "microsoft_created_date": super()._parse_ms_datetime(
            #     contact_data.get("createdDateTime")
            # ),
            # "microsoft_last_modified_date": super()._parse_from_ms_datetime(
            #     contact_data.get("lastModifiedDateTime")
            # ),
            "user_id": user_config.user_id.id,
            "first_name": contact_data.get("givenName", ""),
            "last_name": contact_data.get("surname", ""),
            "middle_name": contact_data.get("middleName", ""),
            "nick_name": contact_data.get("nickName", ""),
        }

    def _map_contact_to_ms(self, contact):
        """
        Map Odoo contact to Microsoft Graph contact format
        {
            "givenName": "Pavel",
            "surname": "Bansky",
            "emailAddresses": [
                {
                    "address": "pavelb@fabrikam.onmicrosoft.com",
                    "name": "Pavel Bansky"
                }
            ],
            "businessPhones": [
                "+1 732 555 0102"
            ]
        }
        """
        _logger.debug("Mapping contact data to MS: %s", contact)
        first_name, last_name = self._split_vietnamese_name(contact.name)
        return {
            "givenName": first_name,
            "surname": last_name,
            "middleName": contact.middle_name or "",
            "nickName": contact.nick_name or "",
            "displayName": contact.name,
            "emailAddresses": (
                [{"address": contact.email, "name": contact.name}]
                if contact.email
                else []
            ),
            "businessPhones": [contact.phone] if contact.phone else [],
        }

    @staticmethod
    def _split_vietnamese_name(full_name: str) -> dict:
        """
        Split a Vietnamese full name into first_name and last_name.
        Rule: The last word is the first_name, all preceding words form the last_name.
        """
        # Normalize whitespace
        parts = full_name.strip().split()

        if not parts:
            _logger.warning("Spliting Vietnamese name has error")
            return "", ""

        # First name = last word
        first_name = parts[-1]

        # Last name (Vietnamese family + middle name) = everything before
        last_name = " ".join(parts[:-1]) if len(parts) > 1 else ""

        return first_name, last_name
