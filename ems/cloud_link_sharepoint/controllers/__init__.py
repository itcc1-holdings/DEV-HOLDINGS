from odoo.http import request, Controller
from odoo import http, _
import json
from werkzeug.urls import url_encode
from werkzeug import utils


class CloudlinkController(Controller):
    @http.route("/cl_link_sharepoint/token", type="http", auth="user")
    def cl_link(self, state: str | None):
        url_params = {
            "menu_id": request.env.ref("cloud_link.menu_drives").id,
            "action": request.env.ref("cloud_link.action_drive").id,
            "model": "cl_link.drive",
            "view_type": "kanban",
        }

        try:
            state: dict = json.loads(state)
            drive = request.env["cl_link.drive"].search(
                [("id", "=", state.get("drive_id", None)), ("type", "=", "sharepoint")]
            )
            drive = drive[0]
        except Exception:
            url = "/web?#" + url_encode(url_params)
            return request.redirect(url)

        drive.sharepoint_id.acquire_token_by_auth_code_flow(
            request.session.auth_code_flow,
            request.params,
        )
        # drive.test()

        url_params.update({"id": drive.id, "view_type": "form"})
        url = "/web?#" + url_encode(url_params)
        return request.redirect(url)
