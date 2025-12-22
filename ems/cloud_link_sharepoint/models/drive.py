from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from fs.base import FS
from fs.onedrivefs import OneDriveFS
import logging
import json
from msal import (
    ConfidentialClientApplication,
    SerializableTokenCache,
)
from msal_extensions import persistence, PersistedTokenCache
from odoo.http import request
from requests_oauthlib import OAuth2Session
import contextlib
from typing import Iterator
from os import path
from datetime import datetime
import functools
import tempfile
import atexit

_logger = logging.getLogger(__name__)


class SharePoint(models.Model):
    _name = "cl_link.drive.sharepoint"
    _description = "Sharepoint"

    # Documentation of commonly accessed resources
    # https://learn.microsoft.com/en-us/graph/api/resources/onedrive?view=graph-rest-1.0#commonly-accessed-resources
    sp_resource = fields.Selection(
        [
            ("user", "User's OneDrive"),
            ("drive", "Drive by ID"),
            ("site", "SharePoint Site"),
        ],
        string="Resource",
        required=True,
        default="user",
    )
    sp_user_id = fields.Text(
        "User ID", help="Access a user's OneDrive by using the user's unique ID"
    )
    sp_drive_res_id = fields.Text(
        "Drive ID", help="Access a specific Drive by the drive's ID"
    )
    # Graph Explorer request to get site id:
    # https://developer.microsoft.com/en-us/graph/graph-explorer?request=sites%2Froot%3A%2Fsites%2FSITE_NAME&method=GET&version=v1.0&GraphUrl=https://graph.microsoft.com
    # CREDIT: https://stackoverflow.com/questions/78312458/how-to-fix-the-invalid-hostname-for-this-tenancy-error-when-accessing-files-in-s
    sp_site_id = fields.Text(
        "Site ID", help="Access the default Drive for the given SharePoint site"
    )

    sp_auth_flow = fields.Selection(
        [("auth_code", "Authorization code"), ("credentials", "Client credentials")],
        string="Authentication flow",
        default="auth_code",
        required=True,
    )

    sp_client_id = fields.Text("Client ID", help="Application ID")
    sp_client_secret = fields.Text(
        "Client Secret",
        help="Client credentials",
    )
    sp_tenant = fields.Text("Tenant", help="Directory ID", default="consumers")
    sp_redirct_uri = fields.Text(
        "Redirect URI", help="The redirect URI sent in the request to the login server"
    )

    sp_tokens = fields.Text("Token Cache", default="")
    sp_at = fields.Text(
        "Access Token",
        compute="compute_at",
    )

    @api.depends("sp_tokens")
    def compute_at(self):
        for record in self:
            cache = SerializableTokenCache()
            cache.deserialize(record.sp_tokens)
            record.sp_at = list(cache.search(cache.CredentialType.ACCESS_TOKEN))

    def _cache(self):
        persist = ModelPersistence(self, field="sp_tokens")
        cache = PersistedTokenCache(persistence=persist)

        # Try to initialize the cache from the persistence layer
        try:
            cache.deserialize(persist.load())
        except persistence.PersistenceNotFound:
            _logger.debug("SharePoint._cache(): PersistenceNotFound")
            pass

        return cache

    def _client(self):
        return ConfidentialClientApplication(
            client_id=self.sp_client_id,
            client_credential=self.sp_client_secret,
            authority=f"https://login.microsoftonline.com/{self.sp_tenant}",
            # authority="https://login.microsoftonline.com/consumers",
            token_cache=self._cache(),
        )

    def initiate_auth_code_flow(self, state):
        self.sp_tokens = ""
        auth_code_flow = self._client().initiate_auth_code_flow(
            scopes=["Files.ReadWrite.All", "Sites.ReadWrite.All"],
            redirect_uri=self.sp_redirct_uri,
            state=state,
        )

        request.session.auth_code_flow = auth_code_flow

        return {
            "type": "ir.actions.act_url",
            "url": auth_code_flow["auth_uri"],
            "target": "self",
        }

    def acquire_token_by_auth_code_flow(self, auth_code_flow, auth_response):
        client = self._client()
        client.acquire_token_by_auth_code_flow(
            auth_code_flow=auth_code_flow,
            auth_response=auth_response,
        )

    def resource_arg(self) -> dict:
        if self.sp_resource == "user":
            return {
                "userId": self.sp_user_id
                if self.sp_auth_flow == "credentials"
                else None
            }
        if self.sp_resource == "drive":
            return {"driveId": self.sp_drive_res_id}
        if self.sp_resource == "site":
            return {"siteId": self.sp_site_id}

        return {}

    def sp_fs(self):
        client = self._client()

        if not self.sp_tokens or len(client.get_accounts()) == 0:
            if self.sp_auth_flow == "credentials":
                res = client.acquire_token_for_client(
                    scopes=["https://graph.microsoft.com/.default"]
                )
                if "error" in res:
                    raise ValidationError(
                        f"{res['error']}: {res.get('error_description', '')}"
                    )
            else:
                raise ValidationError("Please authorize the application")

        def acquire_token(auth_flow):
            if auth_flow == "credentials":
                return client.acquire_token_for_client(
                    scopes=["https://graph.microsoft.com/.default"]
                )

            # auth code flow
            account = client.get_accounts()[0]
            return client.acquire_token_silent(
                scopes=["Files.ReadWrite.All", "Sites.ReadWrite.All"], account=account
            )

        session = MSALSession(
            acquire_token=functools.partial(acquire_token, auth_flow=self.sp_auth_flow)
        )
        return OneDriveFS(
            tenant=self.sp_tenant,
            session=session,
            # userId="f03f286b-ff15-4cf0-8ef2-be467cfc258c",
            **self.resource_arg(),
        )


class Drive(models.Model):
    _inherit = "cl_link.drive"
    _inherits = {
        "cl_link.drive.sharepoint": "sharepoint_id",
    }

    type = fields.Selection(
        selection_add=[("sharepoint", "SharePoint/OneDrive")],
        ondelete={"sharepoint": "cascade"},
    )

    sharepoint_id = fields.Many2one(
        "cl_link.drive.sharepoint",
        required=True,
        ondelete="restrict",
    )

    def unlink(self):
        sharepoint_id = self.sharepoint_id
        res = super().unlink()

        # delete the related settings
        sharepoint_id.unlink()

        return res

    def _fs_sharepoint(self) -> FS:
        return self.sharepoint_id.sp_fs()

    def sp_initiate_auth_code_flow(self):
        self.ensure_one()

        return self.sharepoint_id.initiate_auth_code_flow(
            json.dumps({"drive_id": self.id})
        )

    @api.onchange("sp_auth_flow")
    def _onchange_sp_auth_flow(self):
        self.sp_tokens = ""
        self.sharepoint_id.sp_tokens = ""


prefix = "cloud_link_sharepoint_"
_tempdir = tempfile.TemporaryDirectory(prefix=prefix)
atexit.register(_tempdir.cleanup)


class ModelPersistence(persistence.BasePersistence):
    _last_modified = {}

    def __init__(self, record: models.Model, field):
        self.record = record
        self.field = field
        self._tempdir = _tempdir

    @contextlib.contextmanager
    def _with_new_env(self) -> Iterator[models.Model]:
        uid = self.record.env.uid
        context = self.record.env.context

        with self.record.pool.cursor() as cr:
            env = api.Environment(cr, uid, context)
            yield self.record.with_env(env)

    def time_last_modified(self):
        _logger.debug("ModelPersistence.time_last_modified()")
        return ModelPersistence._last_modified.get(self.record.id, 1)

    def update_last_modified(self):
        ModelPersistence._last_modified[self.record] = datetime.now().timestamp()

    def save(self, content):
        # type: (str) -> None
        """Save the content into this persistence"""
        _logger.debug(f"ModelPersistence.save(content={content})")
        with self._with_new_env() as record:
            self.update_last_modified()
            return setattr(record, self.field, content)

    def load(self):
        # type: () -> str
        """Load content from this persistence"""
        _logger.debug("ModelPersistence.load()")
        return self._load()

    def _load(self):
        # type: () -> str
        content = None
        with self._with_new_env() as record:
            content = getattr(record, self.field, None)

        if content is None or len(content) == 0:
            raise persistence.PersistenceNotFound(
                message=("Persistence not initialized. "),
            )

        return content

    def get_location(self):
        """Return the file path which this persistence stores (meta)data into"""
        return self._tempdir.name


class MSALSession(OAuth2Session):
    def __init__(self, acquire_token):
        super().__init__()
        self.acquire_token = acquire_token

    def request(self, *args, **kwargs):
        tokens = self.acquire_token()
        if tokens is None or "access_token" not in tokens:
            raise ValidationError("Failed to acquire Access Token")

        self.token = tokens

        res = super().request(*args, **kwargs)
        error_codes = [400, 401, 402, 403]
        if res.status_code in error_codes or res.status_code >= 500:
            raise ValidationError(res.text)

        return res
