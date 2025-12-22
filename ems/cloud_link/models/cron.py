from odoo import models, api, fields, _
from odoo.exceptions import UserError
import contextlib
import threading
from ..drives.local import local_env
import traceback
from werkzeug.urls import url_encode
from datetime import datetime, timezone
from odoo.addons.base.models.ir_cron import _intervalTypes


class ir_cron(models.Model):
    _inherit = "ir.cron"

    # The current operation, required to compute Sync.running
    _op = fields.Text(string="Operation", compute="_compute_op")

    def _compute_op(self):
        self._op = None

    def _set_op(self, operation, vals):
        for cron in self:

            def clear_op():
                cron._op = None

            if "_op" not in vals:
                vals["_op"] = operation
                cron.env.cr.precommit.add(clear_op)

    def write(self, vals):
        self._set_op("write", vals)
        return super().write(vals)


class CronMixin(models.AbstractModel):
    _name = "cl_link.cron.mixin"
    _description = "Cloudlink Cron mixin"

    error = fields.Text("Error", default="")
    stacktrace = fields.Text("Stacktrace", default="", store=False)

    status = fields.Text("Status", compute="_get_status")
    running = fields.Boolean("Running", compute="_compute_running")
    ir_cron_id = fields.Many2one("ir.cron", ondelete="restrict", delegate=True)

    notification_type = fields.Selection(
        [("none", "None"), ("email", "Email")],
        string="Notification Type",
        help="Send a notification when a run fails",
        default="none",
        required=True,
    )
    recipient = fields.Many2one("res.partner", "Recipient", ondelete="cascade")

    @contextlib.contextmanager
    def _with_new_env(self):
        uid = self.env.uid
        context = self.env.context

        with self.pool.cursor() as cr:
            env = api.Environment(cr, uid, context)
            yield self.with_env(env)

    def _is_running(self) -> bool:
        self.ensure_one()

        if (
            not self.ir_cron_id
            or isinstance(self.ir_cron_id.id, models.NewId)
            # Lock has been aquired by ir_cron.write(), therefore cron can not be running
            or self.ir_cron_id._op == "write"
        ):
            return False

        # Run in sub-transaction, so only the sub-transaction
        # is rolled back if an exception is raised
        with self._with_new_env() as job:
            try:
                job.ir_cron_id._try_lock()
                return False
            except UserError:
                return True

    def _compute_running(self):
        for job in self:
            job.running = job._is_running()

    @api.depends("active", "error", "running")
    def _get_status(self):
        for job in self:
            if job.running:
                job.status = _("Running")
            elif not job.active:
                job.status = _("Disabled")
            elif job.error:
                job.status = _("Error")
            else:
                job.status = _("Enabled")

    def _action_model_id(self):
        return self.env.ref("cloud_link.model_cl_link_sync").id

    def _new_scheduled_action(self, name):
        action = self.env["ir.actions.server"].create(
            {
                "name": name,
                "usage": "ir_cron",
                "state": "code",
                "model_id": self._action_model_id(),
            }
        )

        cron = self.env[
            "ir.cron"
        ].create(
            {
                "ir_actions_server_id": action.id,
                "name": name,
                "user_id": 1,  # Odoo Bot https://www.odoo.com/es_ES/forum/ayuda-1/find-the-id-of-odoobot-218864
                "numbercall": -1,
            }
        )

        return cron

    @api.model_create_multi
    def create(self, vals_list):
        for val in vals_list:
            val["ir_cron_id"] = self._new_scheduled_action(
                f"{self._name} - {val['name']}"
            ).id
        res = super().create(vals_list)
        for record in res:
            action = record.ir_cron_id.ir_actions_server_id
            action.sudo().code = (
                f"env['{self._name}'].search([('id', '=', {record.id})]).run()"
            )
        return res

    def unlink(self):
        cron = self.ir_cron_id
        action = cron.ir_actions_server_id
        res = super().unlink()
        cron.unlink()
        action.sudo().unlink()
        return res

    def _run(self):
        pass

    def run(self):
        for job in self:
            try:
                with local_env(self.env):
                    job._run()
                job.error = ""
            except Exception as exc:
                # open new transaction to commit error to job record
                with self._with_new_env() as j:
                    j.error = f"{exc}"
                    j.stacktrace = traceback.format_exc()
                    j._send_mail_notification()
                raise exc

    @contextlib.contextmanager
    def _activated(self):
        self.ensure_one()
        active = self.active
        try:
            self.active = True
            yield
        finally:
            self.active = active

    def _run_in_thread(self):
        with self._with_new_env() as job:
            with job._activated():
                job.ir_cron_id.method_direct_trigger()

    def method_direct_trigger(self):
        self.ensure_one()
        self.error = ""
        self.env.cr.commit()

        t = threading.Thread(target=self._run_in_thread)
        t.start()

    def _mail_template(self):
        return self.env.ref("cloud_link.mail_sync_failed")

    def _send_mail_notification(self):
        if self.notification_type == "none":
            return

        template = self._mail_template()
        return template.send_mail_batch([self.id])

    def get_full_url(self, model="cl_link.sync"):
        self.ensure_one()
        base_url = self.env["ir.config_parameter"].get_param("web.base.url")

        url_params = {"id": self.id, "view_type": "form", "model": model}
        return base_url + "/web?#" + url_encode(url_params)

    @api.onchange("interval_number", "interval_type")
    def _check_nextcall(self):
        """Check if ir_cron_id.nextcall should be updated"""
        now = datetime.now()
        nextcall = self.nextcall
        interval = _intervalTypes[self.interval_type](self.interval_number)

        if nextcall <= (now + interval):
            return

        self.nextcall = now + interval
