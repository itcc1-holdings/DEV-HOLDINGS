from odoo import models, fields, api
from odoo.exceptions import ValidationError
from fs.base import FS
from odoo.osv import expression
from odoo.tools.safe_eval import safe_eval
from .presets import (
    PRESET_INV,
    PRESET_DISCUSS,
    PRESET_ALL,
    PRESET_PROJECT_TASKS,
    PRESET_PROJECT_UPDATES,
    PRESET_EMPLOYEES,
)
import json


class AttachmentDrive(models.Model):
    _name = "cl_link.drive.attachment"
    _description = "Attachment Drive"

    attachment_include_url_attachments = fields.Boolean(
        "Include URL attachments",
        default=False,
        help="Whether to include attachments created with the module 'Cloudlink - URL Attachment'",
    )

    attachment_folder_ids = fields.One2many(
        "cl_link.drive.attachment.folder",
        "drive_id",
        string="Attachment Folders",
    )

    def _domain(self):
        if not self.attachment_include_url_attachments:
            return [("url", "not like", "cl_link/?")]
        return []


ALLOWED_FIELD_TYPES = [
    "boolean",
    "char",
    "date",
    "datetime",
    "float",
    "integer",
    "selection",
    "text",
]

EXCLUDED_FIELDS = ["access_token", "checksum"]


class AttachmentFolder(models.Model):
    _name = "cl_link.drive.attachment.folder"
    _description = "Attachment Folder"
    _sql_constraints = [
        (
            "dir_unique",
            "unique(dir, drive_id)",
            "The configuration contains duplicate directories.",
        )
    ]

    preset = fields.Selection(
        [
            (json.dumps(PRESET_ALL), "All"),
            (json.dumps(PRESET_EMPLOYEES), "Employees"),
            (json.dumps(PRESET_INV), "Invoices"),
            (json.dumps(PRESET_DISCUSS), "Message Channels"),
            (json.dumps(PRESET_PROJECT_TASKS), "Project Tasks"),
            (json.dumps(PRESET_PROJECT_UPDATES), "Project Updates"),
        ],
        string="Preset",
        compute="_get_preset",
        inverse="_set_preset",
    )

    def _get_preset(self):
        self.preset = False

    def _set_preset(self):
        self.preset = False

    drive_id = fields.Many2one("cl_link.drive.attachment", string="Drive")

    dir = fields.Text(
        "Directory",
        default="",
        help="The selected attachments will be placed in the specified directory. Supports placeholders",
    )

    domain = fields.Text(
        "Attachment Filter",
        default="[]",
        help="Domain to apply on Attachment (ir.attachment) model",
    )

    def _fields_domain(self, model: str):
        return [
            ("model", "=", model),
            ("ttype", "in", ALLOWED_FIELD_TYPES),
            ("name", "not in", EXCLUDED_FIELDS),
            "!",
            ("name", "=like", "\_%"),  # starts with _
        ]

    def _get_attachment_fields(self):
        self.ensure_one()
        return self.env["ir.model.fields"].search(self._fields_domain("ir.attachment"))

    def _get_res_fields(self):
        self.ensure_one()
        # domain = ast.literal_eval(self.domain)
        domain = safe_eval(self.domain)
        res_model = [d[2] for d in domain if d[0] == "res_model" and d[1] == "="]
        if len(res_model) == 0:
            return []
        return self.env["ir.model.fields"].search(self._fields_domain(res_model[0]))

    help = fields.Html("Help", translate=True, sanitize=True, compute="_get_help")

    @api.onchange("domain")
    def _domain_changed(self):
        self._get_help()

    def _get_help(self):
        for folder in self:
            folder.help = self.env["ir.ui.view"]._render_template(
                "cloud_link.attachment_folder_help",
                {
                    "fields": folder._get_attachment_fields(),
                    "res_fields": folder._get_res_fields(),
                },
            )


class Drive(models.Model):
    _inherit = "cl_link.drive"
    _inherits = {
        "cl_link.drive.attachment": "attachment_id",
    }

    attachment_id = fields.Many2one(
        "cl_link.drive.attachment",
        required=True,
        ondelete="restrict",
    )

    def unlink(self):
        attachment_id = self.attachment_id
        res = super().unlink()

        # delete the related settings
        attachment_id.unlink()

        return res

    def _fs_attachment(self) -> FS:
        from ..drives.fs import AttachmentFS

        self.ensure_one()
        fs = AttachmentFS()

        if len(self.attachment_folder_ids) == 0:
            raise ValidationError("Add at least one Attachment Folder")

        for folder in self.attachment_folder_ids:
            domain = expression.AND(
                [
                    safe_eval(folder.domain),
                    self.attachment_id._domain(),
                ]
            )

            fs.add(folder.dir, domain)

        return fs

    def _fs_attachment_validate(self, fs) -> None:
        fs.validate()
