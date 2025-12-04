# -*- coding: utf-8 -*-
import logging
import requests
import json
from datetime import datetime, timedelta
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from contextlib import contextmanager

_logger = logging.getLogger(__name__)


@contextmanager
def microsoft_client_credentials_token(credentials):
    """Context manager for Microsoft Client Credentials token"""
    yield credentials._get_valid_access_token()


class MicrosoftClientCredentials(models.Model):
    _name = "microsoft.client.credentials"
    _description = "Microsoft Client Credentials Configuration"
    _inherit = ["mail.thread"]
    _rec_name = "name"

    user_count = fields.Integer(string="User Count", compute="_compute_user_count")
    user_config_ids = fields.One2many(
        "microsoft.user.config", "credential_id", string="User Configurations"
    )

    name = fields.Char(
        string="Configuration Name",
        required=True,
        default="Microsoft Client Credentials",
    )
    client_id = fields.Char(
        string="Client ID", required=True, help="Azure App Registration Client ID"
    )
    client_secret = fields.Char(
        string="Client Secret",
        required=True,
        help="Azure App Registration Client Secret",
    )
    tenant_id = fields.Char(string="Tenant ID", required=True, help="Azure Tenant ID")

    # Scopes for Microsoft Graph API
    scopes = fields.Text(
        string="Scopes",
        default="https://graph.microsoft.com/.default",
        help="Space-separated list of scopes. Use .default for application permissions.",
    )

    # Token management
    access_token = fields.Text(string="Access Token", readonly=True)
    token_expires_at = fields.Datetime(string="Token Expires At", readonly=True)

    # Status fields
    is_active = fields.Boolean(string="Active", default=True)
    is_connected = fields.Boolean(
        string="Is Connected", compute="_compute_is_connected", store=True
    )
    last_token_refresh = fields.Datetime(string="Last Token Refresh", readonly=True)
    connection_error = fields.Text(string="Connection Error", readonly=True)

    # Microsoft Graph API configuration
    graph_api_base = fields.Char(
        string="Graph API Base URL",
        default="https://graph.microsoft.com/v1.0",
        readonly=True,
    )

    # Application permissions (for reference)
    application_permissions = fields.Text(
        string="Application Permissions",
        readonly=True,
        help="List of granted application permissions from Azure",
    )

    microsoft_api_type = fields.Selection([
        ('graph', 'Graph API'),
        ('dataverse', 'Dataverse API'),
    ], string='Microsoft API Type', default='graph', required=True, tracking=True)

    dataverse_api_base = fields.Char(
        string="Dataverse API Base URL",
        default="https://{{Business Unit}}.crm5.dynamics.com/api/data/v9.2/",
        readonly=False,
    )

    dataverse_scopes = fields.Text(
        string="Dataverse API Scopes",
        default="https://{{Business Unit}}.crm5.dynamics.com/.default",
        help="Space-separated list of scopes. Use .default for application permissions.",
    )



    _sql_constraints = [
        (
            "unique_microsoft_api_type_config",
            "UNIQUE(microsoft_api_type)",
            "Only one Microsoft API Type configuration is allowed!",
        )
    ]

    @api.depends("user_config_ids")
    def _compute_user_count(self):
        for record in self:
            record.user_count = len(record.user_config_ids)

    # Smart button actions
    def action_view_users(self):
        """View mapped Microsoft users"""
        self.ensure_one()
        return {
            "name": _("Microsoft Users"),
            "type": "ir.actions.act_window",
            "res_model": "microsoft.user.config",
            "view_mode": "tree,form",
            "domain": [("credential_id", "=", self.id)],
            "context": {"default_credential_id": self.id},
        }

    def action_discover_users(self):
        """Open wizard to discover and map Microsoft users"""
        self.ensure_one()

        # Check if connected
        if not self.is_connected:
            raise UserError(_("Please connect to Microsoft first."))

        return {
            "name": _("Discover Microsoft Users"),
            "type": "ir.actions.act_window",
            "res_model": "microsoft.user.mapping.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"active_id": self.id},
        }

    @api.depends("access_token", "token_expires_at")
    def _compute_is_connected(self):
        """Compute connection status based on token validity"""
        for record in self:
            if record.access_token and record.token_expires_at:
                record.is_connected = datetime.now() < record.token_expires_at
            else:
                record.is_connected = False

    def action_test_connection(self):
        """Test the connection to Microsoft Graph API"""
        self.ensure_one()

        try:
            # Get valid access token
            token = self._get_valid_access_token()

            # Test API call
            headers = {
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            }

            # Test with a simple API call
            url_request = f"{self.graph_api_base}/users" if self.microsoft_api_type == "graph" else f"{self.dataverse_api_base}"
            response = requests.get(
                f"{url_request}", headers=headers, timeout=30
            )

            if response.status_code == 200:
                self.write(
                    {
                        "connection_error": False,
                        "last_token_refresh": fields.Datetime.now(),
                    }
                )
                return {
                    "type": "ir.actions.client",
                    "tag": "display_notification",
                    "params": {
                        "title": _("Success"),
                        "message": _("Connection test successful!"),
                        "type": "success",
                    },
                }
            else:
                error_msg = f"API test failed: {response.status_code} - {response.text}"
                self.write({"connection_error": error_msg})
                raise UserError(_(error_msg))

        except Exception as e:
            error_msg = f"Connection test failed: {str(e)}"
            self.write({"connection_error": error_msg})
            raise UserError(_(error_msg))

    def action_refresh_token(self):
        """Manually refresh the access token"""
        self.ensure_one()

        try:
            self._get_valid_access_token(force_refresh=True)
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": _("Success"),
                    "message": _("Token refreshed successfully!"),
                    "type": "success",
                },
            }
        except Exception as e:
            raise UserError(_("Token refresh failed: %s") % str(e))

    def action_disconnect(self):
        """Disconnect and clear tokens"""
        self.ensure_one()

        self.write(
            {
                "access_token": False,
                "token_expires_at": False,
                "last_token_refresh": False,
                "connection_error": False,
            }
        )

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Success"),
                "message": _("Disconnected successfully!"),
                "type": "success",
            },
        }

    def _get_valid_access_token(self, force_refresh=False, delegated=False):
        """Get a valid access token, refreshing if necessary"""
        self.ensure_one()

        # Check if token is expired or will expire soon (within 5 minutes)
        if (
            force_refresh
            or not self.access_token
            or not self.token_expires_at
            or datetime.now() > (self.token_expires_at - timedelta(minutes=5))
        ):

            self._refresh_access_token(delegated)

        return self.access_token

    def _refresh_access_token(self, delegated=False):
        """Refresh the access token using client credentials flow"""
        self.ensure_one()

        token_url = (
            f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token"
        )

        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "grant_type": "client_credentials" if not delegated else "authorization_code",
            "scope": self.scopes if self.microsoft_api_type == "graph" else self.dataverse_scopes,
        }

        try:
            response = requests.post(token_url, data=data, timeout=30)

            if response.status_code == 200:
                token_data = response.json()
                expires_in = token_data.get("expires_in", 3600)

                self.write(
                    {
                        "access_token": token_data.get("access_token"),
                        "token_expires_at": datetime.now()
                        + timedelta(seconds=expires_in),
                        "last_token_refresh": datetime.now(),
                        "connection_error": False,
                    }
                )

                _logger.info("Access token refreshed successfully for %s", self.name)

            else:
                error_msg = (
                    f"Token refresh failed: {response.status_code} - {response.text}"
                )
                self.write({"connection_error": error_msg})
                _logger.error(error_msg)
                raise ValidationError(_(error_msg))

        except Exception as e:
            error_msg = f"Token refresh error: {str(e)}"
            self.write({"connection_error": error_msg})
            _logger.error(error_msg)
            raise ValidationError(_(error_msg))

    def get_api_headers(self, delegated=False):
        """Get headers for Microsoft Graph API calls"""
        self.ensure_one()

        token = self._get_valid_access_token(delegated=delegated)
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    def call_graph_api(
        self, endpoint, method="GET", data=None, params=None, prebuilt_url=False, delegated=False
    ):
        """Make a call to Microsoft Graph API"""
        self.ensure_one()

        headers = self.get_api_headers(delegated)
        url = f"{self.graph_api_base}{endpoint}"
        if prebuilt_url or str(endpoint).startswith("http"):
            url = endpoint
        else:
            url = f"{self.graph_api_base}{endpoint}"
        try:
            if method.upper() == "GET":
                response = requests.get(url, headers=headers, params=params, timeout=30)
            elif method.upper() == "POST":
                response = requests.post(url, headers=headers, json=data, timeout=30)
            elif method.upper() == "PATCH":
                response = requests.patch(url, headers=headers, json=data, timeout=30)
            elif method.upper() == "DELETE":
                response = requests.delete(url, headers=headers, timeout=30)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            response.raise_for_status()
            return response.json() if response.content else None

        except requests.exceptions.RequestException as e:
            _logger.error("Graph API call failed: %s", str(e))
            raise UserError(_("Graph API call failed: %s") % str(e))

    def call_dataverse_api(self, endpoint, method="GET", data=None, params=None, prebuilt_url=False, delegated=False
    ):
        """Make a call to Microsoft Dataverse API"""
        self.ensure_one()

        headers = self.get_api_headers(delegated)
        url = f"{self.dataverse_api_base}{endpoint}"
        if prebuilt_url or str(endpoint).startswith("http"):
            url = endpoint
        else:
            url = f"{self.dataverse_api_base}{endpoint}"
        try:
            if method.upper() == "GET":
                response = requests.get(url, headers=headers, params=params, timeout=30)
            elif method.upper() == "POST":
                response = requests.post(url, headers=headers, json=data, timeout=30)
            elif method.upper() == "PATCH":
                response = requests.patch(url, headers=headers, json=data, timeout=30)
            elif method.upper() == "DELETE":
                response = requests.delete(url, headers=headers, timeout=30)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            response.raise_for_status()
            return response.json() if response.content else None

        except requests.exceptions.RequestException as e:
            _logger.error("Dataverse API call failed: %s", str(e))
            raise UserError(_("Dataverse API call failed: %s") % str(e))
        

    @api.model
    def get_active_configuration(self):
        """Get the active configuration"""
        config = self.search([("is_active", "=", True)], limit=1)
        if not config:
            raise UserError(
                _("No active Microsoft Client Credentials configuration found")
            )
        return config

    @api.model
    def create(self, vals):
        """Override create to ensure only one active configuration"""
        if vals.get("is_active"):
            # Deactivate other configurations
            self.search([("is_active", "=", True),("microsoft_api_type", "=", self.microsoft_api_type)]).write({"is_active": False})
        return super(MicrosoftClientCredentials, self).create(vals)

    def write(self, vals):
        """Override write to ensure only one active configuration"""
        if vals.get("is_active"):
            # Deactivate other configurations
            self.search([("is_active", "=", True), ("id", "not in", self.ids), ("microsoft_api_type", "=", self.microsoft_api_type)]).write(
                {"is_active": False}
            )
        return super(MicrosoftClientCredentials, self).write(vals)
