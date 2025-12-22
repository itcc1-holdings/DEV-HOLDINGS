from odoo import models, fields, api, _
from odoo.tools.config import config
from fs.osfs import OSFS
from os import path
from odoo.exceptions import ValidationError
from fs.base import FS


class LocalDrive(models.Model):
    _name = "cl_link.drive.local"
    _description = "Local Drive"

    local_dir = fields.Text(
        "Directory",
        help="Path to local directory, which should be used as a drive",
        default="",
    )


class Drive(models.Model):
    _inherit = "cl_link.drive"
    _inherits = {
        "cl_link.drive.local": "local_id",
    }

    local_id = fields.Many2one(
        "cl_link.drive.local",
        required=True,
        ondelete="restrict",
    )

    def unlink(self):
        local_id = self.local_id
        res = super().unlink()

        # delete the related settings
        local_id.unlink()

        return res

    def _fs_local(self) -> FS:
        self.ensure_one()
        self._check_local_dir()
        return OSFS(self.local_dir)

    def _check_local_dir(self):
        if self.type != "local":
            return

        cl_config = config.misc.get("cloudlink", {})
        if "local_root" not in cl_config:
            return

        root = path.normpath(path.abspath(cl_config["local_root"]))
        for drive in self:
            if drive.type != "local":
                continue
            npath: str = path.normpath(path.abspath(drive.local_dir))
            if not npath.startswith(root):
                raise ValidationError(_("Directory must be inside %s", root))
