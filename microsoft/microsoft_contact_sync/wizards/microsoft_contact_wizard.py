# -*- coding: utf-8 -*-
import logging

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)


class MicrosoftContactWizard(models.TransientModel):
    _name = "microsoft.contact.wizard"
    _description = _("MicrosoftContactWizard")

    user_config_id = fields.Many2one(
        "microsoft.user.config", string="User Configuration", required=True
    )
    date_from = fields.Date(string="From date")
    date_to = fields.Date(string="To date")

    contact_ids = fields.Many2many("res.partner", string="Contact to push")

    def action_push_selected_contacts(self):
        self.ensure_one()
        if not self.contact_ids:
            raise UserError("Please select contacts to push")

        for contact in self.contact_ids:
            self.user_config_id._process_push_contact(contact)

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": "Push Complete",
                "message": f"Successfully pushed contacts.",
                "type": "success",
            },
        }
