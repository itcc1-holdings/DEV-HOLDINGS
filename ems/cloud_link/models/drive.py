from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from fs.base import FS
from fs.wrap import WrapReadOnly
import logging
import json
import re
from threading import RLock
from typing import Callable, Any
from ..drives.local import local_env

_logger = logging.getLogger(__name__)
FALSY_DOMAIN = json.dumps([(0, "=", 1)])

RE_NAME = re.compile(r"[^\w_. \-#()\[\]]")


class RecordCache(object):
    def __init__(self, hash: Callable[[Any], Any]):
        self._cache: dict = {}
        self._lock = RLock()
        self._hash = hash

    def _cached_value(self, record):
        with self._lock:
            if record.id not in self._cache:
                return None, False
            value, hash = self._cache[record.id]
            if hash != self._hash(record):
                return None, False
            _logger.debug(f"Cache hit {record.id}")
            return value, True

    def cache(self, fn):
        def wrapper(record, *args, **kwargs):
            sudo_record = record.sudo()
            value, hit = self._cached_value(sudo_record)
            if not hit:
                value = fn(record, *args, **kwargs)
                with self._lock:
                    self._cache[record.id] = value, self._hash(sudo_record)
            return value

        return wrapper

    def delete(self, id) -> None:
        with self._lock:
            if id in self._cache:
                del self._cache[id]


def drive_hash(drive):
    # type: (Drive) -> int
    config = getattr(drive, f"{drive.type}_id")
    return hash(
        f"{drive.type}:{config.write_date.timestamp()}:{drive.readonly}:{drive.error}"
    )


fs_cache = RecordCache(drive_hash)


class Drive(models.Model):
    _name = "cl_link.drive"
    _description = "Drive Config"
    _sql_constraints = [
        ("name_unique", "unique(name)", "A drive with the same name already exists")
    ]

    name = fields.Text("Drive name", required=True)

    type = fields.Selection(
        [("local", "Local"), ("attachment", "Attachments")],
        string="Drive Type",
        required=True,
        default="attachment",
    )

    docs_url = fields.Text("Documentation", compute="_compute_docs_url")

    @api.depends("type")
    def _compute_docs_url(self):
        for drive in self:
            drive.docs_url = f"https://abichinger.github.io/odoo_cloud_link_docs/17.0/drives/{drive.type}"

    _readonly = fields.Boolean("Readonly", default=False)
    readonly = fields.Boolean("Readonly", compute="_get_readonly")

    active = fields.Boolean(default=True)
    error = fields.Text("Error", default="")

    groups = fields.Many2many(
        "res.groups",
        "drive_group_rel",
        "drive_id",
        "group_id",
        string="Allowed Groups",
        ondelete="restrict",
    )

    def _model_id(self):
        return (
            self.sudo()
            .env["ir.model"]
            .search([("model", "=", "cl_link.drive")], limit=1)
            .id
        )

    def _drive_domain(self):
        self.ensure_one()
        return json.dumps([("id", "=", self.id)])

    def _delete_access_rules(self):
        self_sudo = self.sudo()
        model_id = self_sudo._model_id()
        self.ensure_one()
        self_sudo.env["ir.rule"].search(
            [
                ("name", "like", "rule.cl_link.drive"),
                ("model_id", "=", model_id),
                ("perm_read", "=", True),
                ("domain_force", "=", self._drive_domain()),
            ]
        ).unlink()

    def _grant_access(self):
        self_sudo = self.sudo()
        model_id = self_sudo._model_id()
        self.ensure_one()
        self_sudo._delete_access_rules()
        for group in self.groups:
            self_sudo._allow_group(group, model_id)

    def _allow_group(self, group, model_id):
        self.ensure_one()

        # grant read access rights for cl_link.drive
        grantCount = self.env["ir.model.access"].search_count(
            [
                ("model_id", "=", model_id),
                ("group_id", "=", group.id),
                ("perm_read", "=", True),
            ]
        )
        if grantCount == 0:
            self.env["ir.model.access"].create(
                {
                    "name": f"access.cl_link.drive(group:{group.id})",
                    "model_id": model_id,
                    "group_id": group.id,
                    "perm_read": True,
                    "perm_write": False,
                    "perm_create": False,
                    "perm_unlink": False,
                }
            )

        # restrict read access for all records in cl_link.drive
        restrictCount = self.env["ir.rule"].search_count(
            [
                ("model_id", "=", model_id),
                ("perm_read", "=", True),
                ("groups", "=", group.id),
                ("domain_force", "=", FALSY_DOMAIN),
            ]
        )
        if restrictCount == 0:
            self.env["ir.rule"].create(
                {
                    "name": f"restrict.cl_link.drive(group:{group.id})",
                    "model_id": model_id,
                    "groups": [group.id],
                    "domain_force": FALSY_DOMAIN,
                    "perm_read": True,
                    "perm_write": True,
                    "perm_create": True,
                    "perm_unlink": True,
                }
            )

        # grant read access for the current record
        domain = self._drive_domain()
        ruleCount = self.env["ir.rule"].search_count(
            [
                ("model_id", "=", model_id),
                ("perm_read", "=", True),
                ("groups", "=", group.id),
                ("domain_force", "=", domain),
            ]
        )
        if ruleCount == 0:
            self.env["ir.rule"].create(
                {
                    "name": f"rule.cl_link.drive(group:{group.id},drive:{self.name})",
                    "model_id": model_id,
                    "groups": [group.id],
                    "domain_force": domain,
                    "perm_read": True,
                    "perm_write": False,
                    "perm_create": False,
                    "perm_unlink": False,
                }
            )

    @api.depends("type", "_readonly")
    def _get_readonly(self):
        for drive in self:
            if drive.type == "attachment":
                drive.readonly = True
            else:
                drive.readonly = drive._readonly

    @api.model_create_multi
    def create(self, vals):
        res = super().create(vals)
        self.env.cr.flush()
        for drive in res:
            drive._grant_access()
            if drive.active:
                drive.test()
        return res

    @api.model
    def write(self, vals):
        if "error" in vals:
            return super().write(vals)

        res = super().write(vals)
        self.env.cr.flush()
        for drive in self:
            drive._grant_access()
            if drive.active:
                drive.test()
        return res

    def unlink(self):
        for drive in self:
            self._delete_access_rules()
            fs_cache.delete(drive.id)
        return super().unlink()

    def test(self):
        self._fs()

    @fs_cache.cache
    def fs(self) -> FS | None:
        sudo_self = self.sudo()
        return sudo_self._fs()

    def _fs(self) -> FS | None:
        self.ensure_one()
        constructor = getattr(self, "_fs_%s" % self.type, None)
        if not constructor:
            self.error = f"The function to load drives of type '{self.type}' has not been implemented."
            return

        fs = None
        try:
            fs = constructor()
            self._validate(fs)
        except Exception as exc:
            _logger.warning(f"Failed to mount drive {self.name}")
            _logger.warning(exc, exc_info=True)
            self.error = f"{exc}"
            return

        self.error = ""
        if self.readonly:
            return WrapReadOnly(fs)
        return fs

    def _validate(self, fs: FS) -> None:
        fs.listdir("/")
        validator = getattr(self, "_fs_%s_validate" % self.type, None)
        if validator:
            validator(fs)

    @api.constrains("name")
    def _check_name(self):
        for drive in self:
            if RE_NAME.search(drive.name):
                raise ValidationError(
                    _("Drive name can only contain A-Z, a-z, 0-9, _-.#()[] and space")
                )

    def add_missing_drive_options(self, module: str, field: str):
        with local_env(self.env):
            for drive in self.env["cl_link.drive"].search([(field, "=", None)]):
                setattr(drive, field, self.env[module].create([{}])[0])
