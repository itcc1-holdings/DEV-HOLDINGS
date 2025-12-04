##############################################################################
#
#    Copyright Domiup (<http://domiup.com>).
#
##############################################################################

import logging

from odoo import _, api, fields, models

_logger = logging.getLogger(__name__)


class MultiApproval(models.Model):
    _inherit = "approval.request"

    origin_ref = fields.Reference(string="Origin", selection="_selection_target_model")

    @api.model
    def _selection_target_model(self):
        models = self.env["ir.model"].search([])
        return [(model.model, model.name) for model in models]

    def update_source_obj(self, obj, result="approved", log_msg=""):
        if not obj:
            return False
        obj.write(
            {
                "x_approval_status": result,
            }
        )
        if log_msg and hasattr(obj, "message_post"):
            obj.message_post(body=log_msg)

    def finalize_related_document(self):
        log_msg = _("{} has approved this document !").format(self.env.user.name)
        self.update_source_obj(self.origin_ref, log_msg=log_msg)

    def get_next_move(self):
        if not self.approval_type_id.model_id or not self.approval_type_id.next_move_ids:
            return None
        types = self.env["approval.request.type"]._get_types(self.approval_type_id.model_id)
        if not types:
            return None
        types = types & self.approval_type_id.next_move_ids
        approval_type = self.env["approval.request.type"].filter_type(
            types, self.approval_type_id.model_id, self.origin_ref.id
        )
        return approval_type

    def _after_state_change(self):
        super()._after_state_change()
        for request in self.filtered('origin_ref'):
            if request.state == 'approved':
                request.set_approved()
            elif request.state == 'refused':
                request.set_refused()
            elif request.state == 'pending':
                request.set_pending()
            elif request.state == 'cancel':
                request.set_cancel()

    def set_pending(self):
        if not self.origin_ref:
            return False
        self.update_source_obj(self.origin_ref, "pending", '')
        res = self.approval_type_id.run(self, self.origin_ref, "pending")
        if res:
            return res

    def set_cancel(self):
        if not self.origin_ref:
            return False
        self.update_source_obj(self.origin_ref, "cancel", '')
        res = self.approval_type_id.run(self, self.origin_ref, "cancel")
        if res:
            return res

    def set_approved(self, send_mail=True):
        # customized code
        # 1. Write a log on the source document
        # 2. Call the callback action when approved
        # Note: always update the x_has_approved first !
        # if not self.origin_ref:
        #     return super().set_approved(send_mail)
        res = self.approval_type_id.run(self, self.origin_ref)
        next_move = self.get_next_move()
        if next_move and next_move.line_ids and self.approval_type_id.next_move_policy:
            send_mail = False
            if self.approval_type_id.next_move_policy == "auto":
                new_approval = self.sudo().copy({"approval_type_id": next_move.id})
                new_approval.action_submit()
            elif self.approval_type_id.next_move_policy == "manu":
                # update x_has_approval_request
                self.env["approval.request.type"].update_x_field(
                    self.origin_ref, "x_has_approval_request", False
                )
                # update x_potential_approval_type_id
                self.env["approval.request.type"].update_x_field(
                    self.origin_ref,
                    "x_potential_approval_type_id",
                    next_move.id,
                    raise_if_not_exist=False,
                )
        else:
            self.finalize_related_document()
        # super().set_approved(send_mail)
        if res:
            return res

    def set_refused(self, reason="", send_mail=True):
        # super().set_refused(reason, send_mail)

        # customized code
        # 1. Write a log on the source document
        # 2. Call the callback action when refused
        # Note: always update the x_has_approved first !
        if not self.origin_ref:
            return False
        log_msg = _(
            "{name} has refused this document due to this reason: {reason}"
        ).format(name=self.env.user.name, reason=reason)
        self.update_source_obj(self.origin_ref, "refused", log_msg)
        res = self.approval_type_id.run(self, self.origin_ref, "refuse")
        if res:
            return res

    @api.model
    def open_request(self):
        ctx = self._context
        model_name = ctx.get("active_model")
        res_id = ctx.get("active_id")
        origin_ref = f"{model_name},{res_id}"
        return {
            "name": "My Requests",
            "type": "ir.actions.act_window",
            "res_model": "approval.request",
            "view_type": "list",
            "view_mode": "list,form",
            "target": "current",
            "domain": [("origin_ref", "=", origin_ref)],
        }
