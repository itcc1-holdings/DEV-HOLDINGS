from odoo import models, fields
from fs.base import FS
from fs.subfs import SubFS
from fs.errors import ResourceNotFound, FSError
from ..drives.mirror import mirror


class Sync(models.Model):
    # Mirror files/directories from one drive to another

    _name = "cl_link.sync"
    _description = "Cloudlink Sync Jobs"
    _inherit = ["cl_link.cron.mixin"]

    name = fields.Text("Name", required=True, default="Sync")

    src_drive_id = fields.Many2one(
        "cl_link.drive", "Source drive", ondelete="cascade", required=True
    )
    src_path = fields.Text("Source path", default="/", required=True)

    dst_drive_id = fields.Many2one(
        "cl_link.drive", "Destination drive", ondelete="cascade", required=True
    )
    dst_path = fields.Text("Destination path", default="/", required=True)

    sync_date = fields.Datetime("Last synced", related="ir_cron_id.lastcall")

    def _run(self):
        self.ensure_one()

        src_fs: FS = self.src_drive_id._fs()
        dst_fs: FS = self.dst_drive_id._fs()

        if not src_fs:
            raise FSError(f'Failed to mount "{self.src_drive_id.name}"')
        if not dst_fs:
            raise FSError(f'Failed to mount "{self.dst_drive_id.name}"')

        if not src_fs.exists(self.src_path):
            raise ResourceNotFound(f"{self.src_drive_id.name}:/{self.src_path}")

        src = SubFS(src_fs, self.src_path)
        dst = SubFS(dst_fs, self.dst_path)

        mirror(src, dst)
