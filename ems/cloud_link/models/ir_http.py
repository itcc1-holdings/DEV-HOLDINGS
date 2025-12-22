# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, models
from ..tools.config import config


class Http(models.AbstractModel):
    _inherit = "ir.http"

    def session_info(self):
        session_info = super().session_info()
        session_info["cloudlink"] = {"show_thumbnails": config.show_thumbnails}
        return session_info
