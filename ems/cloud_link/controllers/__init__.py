from odoo.http import request, Controller, _dispatchers
from odoo import http, _
from odoo.exceptions import AccessError
from ..models.drive import Drive
from werkzeug.datastructures import ImmutableMultiDict
from vuefinder import VuefinderApp
import traceback
from ..errors import DriveNotFound
import json


class StorageController(Controller):
    @http.route("/cl_link", auth="user")
    def cl_link(self):
        httprequest = request.httprequest
        drive = httprequest.args.get("drive", None)
        adapter = httprequest.args.get("adapter", None)
        etype = httprequest.args.get("etype", "json")

        try:
            return self._cl_link(drive, adapter)
        except Exception as exc:
            if etype == "json":
                traceback.print_exc()
                return self.handle_json_error(exc)
            raise exc

    def _cl_link(self, drive_id=None, adapter=None):
        httprequest = request.httprequest
        drives = request.env["cl_link.drive"].search(
            [("active", "=", True), ("error", "=", "")]
        )
        drive = self._resolve_drive(drives, drive_id, adapter)

        # resolve adapter
        if drive:
            httprequest.args = ImmutableMultiDict(
                {
                    **httprequest.args,
                    **{"adapter": drive.name},
                }
            )

        return self._dispatch_request(drives)

    def _resolve_drive(self, drives: list, drive_id=None, adapter=None):
        if len(drives) == 0:
            raise AccessError(
                _("Either there are no drives or you do not have access to any of them")
            )

        drive: Drive | None = None
        adapter = adapter if adapter and adapter != "null" else None

        if drive_id:
            filtered = drives.filtered_domain([("id", "=", int(drive_id))])
            drive = filtered[0] if len(filtered) > 0 else None
        elif adapter:
            filtered = drives.filtered_domain([("name", "=", adapter)])
            drive = filtered[0] if len(filtered) > 0 else None
        elif not drive_id and not adapter:
            drive = drives[0]

        if drive is None:
            raise DriveNotFound(_("Drive '%s' not found", adapter or drive_id))
        return drive

    def _dispatch_request(self, drives: list[Drive]):
        app = VuefinderApp()
        for drive in drives:
            fs = drive.fs()
            if fs is None:
                continue
            app.add_fs(drive.name, fs)

        return app.dispatch_request(request.httprequest)

    def handle_json_error(self, exc: Exception):
        dispatcher = _dispatchers["json"](request)
        json_response = dispatcher.handle_error(exc)
        json_response.status = 400

        # add fields to make the response compatible with error handlers of vuefinder
        json_response.data = json.dumps(
            {
                **json_response.json,
                "status": 400,
                "message": str(exc),
            }
        )
        return json_response
