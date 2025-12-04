# -*- coding: utf-8 -*-
import logging
from odoo import api, fields, models, _
from odoo.exceptions import UserError


_logger = logging.getLogger(__name__)


class ResPartner(models.Model):
    _inherit = "res.partner"

    first_name = fields.Char(string="First Name")
    middle_name = fields.Char(string="Middle Name")
    last_name = fields.Char(string="Last Name")
    nick_name = fields.Char(string="Nick Name")
    function = fields.Char(string="Job Title")

    microsoft_created_date = fields.Datetime(string="Created Date", readonly=True)
    microsoft_last_modified_date = fields.Datetime(
        string="Last Modified Date", readonly=True
    )
    microsoft_change_key = fields.Char(string="Microsoft Change Key", readonly=True)
    microsoft_personal_notes = fields.Text(string="Personal Notes", readonly=True)
    # Microsoft Contact integration fields
    microsoft_contact_id = fields.Char(string="Microsoft Contact ID", index=True)
    microsoft_contact_web_link = fields.Char(string="Microsoft Contact Web Link")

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

    @api.depends("microsoft_contact_id", "microsoft_sync_error")
    def _compute_microsoft_sync_status(self):
        """Compute Microsoft sync status based on contact ID and errors"""
        for record in self:
            if record.microsoft_contact_id:
                record.microsoft_sync_status = "synced"
            elif record.microsoft_sync_error:
                record.microsoft_sync_status = "sync_error"
            else:
                record.microsoft_sync_status = "not_synced"

    def _get_user_config(self):
        self.ensure_one()
        # if not self.todo_id.user_id:
        #     _logger.debug("Task %s has no associated user.", self.name)
        #     return False

        return self.env["microsoft.user.config"].search(
            [("user_id", "=", self.env.user.id), ("sync_contact", "=", True)],
            limit=1,
        )

    def create(self, vals_list):
        if isinstance(vals_list, dict):
            vals_list = [vals_list]

        records = super().create(vals_list)
        for contact in records:
            config = contact._get_user_config()
            if config and config.sync_contact:
                _logger.debug(
                    f"Syncing newly created contact {contact.name} to Microsoft Contacts",
                )
                try:
                    self.env["res.partner.service"]._sync_user_contact_to_ms(
                        config, contact
                    )
                except Exception as e:
                    _logger.error(
                        f"Failed to sync new contact {contact.name} to Microsoft Contacts: {e}",
                    )
                    contact._mark_sync_error(str(e))
        return records

    def write(self, vals):
        _logger.debug(f"Write called on contact {self.name} with vals: {vals}")

        self.ensure_one()
        res = super().write(vals)
        try:
            config = self._get_user_config()
            if config and config.sync_contact:
                _logger.debug(
                    f"Syncing newly created contact {self.name} to Microsoft Contacts",
                )
                self.env["res.partner.service"]._sync_user_contact_to_ms(config, self)
        except Exception as e:
            _logger.error(
                f"Failed to sync new contact {self.name} to Microsoft Contacts: {e}",
            )
            self._mark_sync_error(str(e))
        return res

    def unlink(self):
        for contact in self:
            try:
                config = contact._get_user_config()
                if contact.microsoft_contact_id and config and config.sync_contact:
                    _logger.debug(
                        "Deleting contact %s (MS_ID %s) from Microsoft Contacts",
                        contact.name,
                        contact.microsoft_contact_id,
                    )
                    self.env["res.partner.service"]._delete_contact_to_ms(
                        config, contact
                    )
            except Exception as e:
                _logger.error(
                    "Failed to delete contact %s (MS_ID %s) from Microsoft Contacts: %s",
                    contact.name,
                    contact.microsoft_contact_id,
                    e,
                )
                contact._mark_sync_error(str(e))
        return super().unlink()

    def _mark_not_synced(self):
        super().write(
            {
                "microsoft_sync_status": "not_synced",
                "microsoft_last_sync": fields.Datetime.now(),
                "microsoft_sync_error": False,
            }
        )

    def _mark_sync_error(self, error):
        super().write(
            {
                "microsoft_sync_status": "sync_error",
                "microsoft_last_sync": fields.Datetime.now(),
                "microsoft_sync_error": str(error),
            }
        )

    def _mark_synced(self):
        super().write(
            {
                "microsoft_sync_status": "synced",
                "microsoft_last_sync": fields.Datetime.now(),
                "microsoft_sync_error": False,
            }
        )
