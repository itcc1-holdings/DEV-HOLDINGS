# -*- coding: utf-8 -*-
import logging
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import datetime

_logger = logging.getLogger(__name__)


class MicrosoftUserConfig(models.Model):
    _name = "microsoft.user.config"
    _description = "Microsoft User Configuration"
    _rec_name = "name"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    # Thêm trường liên kết đến credentials
    credential_id = fields.Many2one(
        "microsoft.client.credentials",
        string="Microsoft Credentials",
        ondelete="cascade",
    )

    name = fields.Char(string="Configuration Name", required=True)
    user_id = fields.Many2one(
        "res.users",
        string="Odoo User",
        required=True,
        help="Odoo user to sync data for",
    )
    email = fields.Char(
        string="Email Address", required=True, help="Microsoft user email address"
    )
    microsoft_user_id = fields.Char(
        string="Microsoft User ID",
        help="Microsoft Graph API User ID",
    )
    # Status fields
    is_active = fields.Boolean(string="Active", default=True)
    is_connected = fields.Boolean(
        string="Is Connected", compute="_compute_is_connected", store=True
    )
    last_connection_test = fields.Datetime(string="Last Connection Test")
    connection_error = fields.Text(string="Connection Error", readonly=True)

    # Sync statistics
    last_sync_date = fields.Datetime(string="Last Sync Date")
    total_sync_count = fields.Integer(string="Total Sync Count", default=0)
    successful_sync_count = fields.Integer(string="Successful Sync Count", default=0)
    failed_sync_count = fields.Integer(string="Failed Sync Count", default=0)

    _sql_constraints = [
        (
            "unique_user_config",
            "UNIQUE(user_id)",
            "Only one configuration per user is allowed!",
        ),
        ("unique_email_config", "UNIQUE(email)", "Email address must be unique!"),
    ]

    @api.depends("microsoft_user_id", "connection_error")
    def _compute_is_connected(self):
        """Compute connection status based on Microsoft user ID and errors"""
        for record in self:
            if record.microsoft_user_id and not record.connection_error:
                record.is_connected = True
            else:
                record.is_connected = False

    # Các hàm liên quan đến credential
    def call_user_graph_api(
        self, endpoint_suffix, method="GET", data=None, params=None
    ):
        """Gọi Microsoft Graph API với endpoint tự động cho user"""
        self.ensure_one()
        if not self.microsoft_user_id:
            raise UserError(_("No Microsoft User ID configured"))

        if not self.credential_id:
            raise UserError(_("No Microsoft credentials configured"))

        # Tự động thêm /users/{user_id} vào endpoint
        user_endpoint = f'/users/{self.microsoft_user_id}/{endpoint_suffix.lstrip("/")}'
        return self.credential_id.call_graph_api(user_endpoint, method, data, params)

    def action_test_connection(self):
        """Test connection to Microsoft Graph API for this user"""
        self.ensure_one()

        try:
            credentials = self.env[
                "microsoft.client.credentials"
            ].get_active_configuration()

            # Test getting user info
            if self.microsoft_user_id:
                user_info = credentials.call_graph_api(
                    f"/users/{self.microsoft_user_id}"
                )
            else:
                # Try to find user by email
                user_info = credentials.call_graph_api(f"/users/{self.email}")

            if user_info:
                self.write(
                    {
                        "microsoft_user_id": user_info.get("id"),
                        "connection_error": False,
                        "last_connection_test": fields.Datetime.now(),
                    }
                )
                self.microsoft_user_id = user_info.get("id")
                self.connection_error = False
                self.last_connection_test = fields.Datetime.now()

                return {
                    "type": "ir.actions.client",
                    "tag": "display_notification",
                    "params": {
                        "title": _("Success"),
                        "message": _("Connection test successful! Found user: %s")
                        % user_info.get("displayName"),
                        "type": "success",
                    },
                }
            else:
                raise UserError(_("User not found in Microsoft Graph API"))

        except Exception as e:
            error_msg = f"Connection test failed: {str(e)}"
            self.write(
                {
                    "connection_error": error_msg,
                    "last_connection_test": fields.Datetime.now(),
                }
            )
            raise UserError(_(error_msg))

    def action_sync_all(self):
        """Sync all configured data for this user"""
        self.ensure_one()

        try:
            # This method will be overridden by child modules
            # Each module will implement its own sync logic
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": _("Info"),
                    "message": _("Sync functionality is implemented in child modules"),
                    "type": "info",
                },
            }
        except Exception as e:
            self.write(
                {
                    "connection_error": str(e),
                    "failed_sync_count": self.failed_sync_count + 1,
                }
            )
            raise UserError(_("Sync failed: %s") % str(e))

    def get_user_configuration(self):
        credentials = self.env[
            "microsoft.client.credentials"
        ].get_active_configuration()

        user_identifier = self.get_microsoft_user_identifier()
        if not user_identifier:
            raise UserError(_("No Microsoft user identifier configured"))

        return credentials, user_identifier

    def get_microsoft_user_identifier(self):
        """Get the Microsoft user identifier (ID or email)"""
        self.ensure_one()
        return self.microsoft_user_id or self.email

    @api.model
    def create(self, vals):
        """Override create to set default name"""
        if not vals.get("name"):
            user = self.env["res.users"].browse(vals.get("user_id"))
            vals["name"] = f"Microsoft Config - {user.name}"
        return super().create(vals)

    @api.onchange("user_id")
    def _onchange_user_id(self):
        """Auto-fill email when user is selected"""
        if self.user_id and self.user_id.email:
            self.email = self.user_id.email

    def _get_graph_info(self):
        """Get Microsoft Graph API information for this user"""
        self.ensure_one()
        credentials = self.env[
            "microsoft.client.credentials"
        ].get_active_configuration()
        user_identifier = self.get_microsoft_user_identifier()

        if not user_identifier:
            raise UserError(_("No Microsoft user identifier configured"))

        return credentials, user_identifier

    def _graph_to_odoo_datetime(self, value):
        """Convert Microsoft Graph datetime (ISO8601 with tz) to Odoo naive UTC datetime"""
        if not value:
            return False
        if isinstance(value, str):
            value = value.replace("Z", "+00:00")
            dt = datetime.fromisoformat(value)
        else:
            dt = value
        return dt.replace(tzinfo=None)
