/* @odoo-module */

import { Component, useState } from "@odoo/owl";

import { useService } from "@web/core/utils/hooks";
import { usePopover } from "@web/core/popover/popover_hook";
import { ApprovalActivityRefuseReason } from "./activity_refuse_reason_popover";

/**
 * @typedef {Object} Props
 * @property {import("@mail/core/web/activity_model").Activity} activity
 * @extends {Component<Props, Env>}
 */
export class Approval extends Component {
    static template = "xb_approvals.Approval";
    static props = {
        activity: Object,
        onChange: Function,
    };

    setup() {
        /** @type {import("@mail/core/web/activity_service").ActivityService} */
        this.activityService = useService("mail.activity");
        this.store = useState(useService("mail.store"));
        this.popover = usePopover(ApprovalActivityRefuseReason, { position: "right" });
    }

    async onClickApprove() {
        await this.env.services.orm.call("approval.request.approver", "action_approve", [
            this.props.activity.approval.id,
        ]);
        this.activityService.delete(this.props.activity);
        this.props.onChange();
    }

    async onClickRefuse(ev) {
        if (this.popover.isOpen) {
            this.popover.close();
            return;
        }
        this.popover.open(ev.currentTarget, {
            onRefuse: (reason) => this.refuse(reason),
        });
    }

    async refuse(reason) {
        await this.env.services.orm.call("approval.request.approver", "action_refuse", [
            this.props.activity.approval.id,
            reason,
        ]);
        this.activityService.delete(this.props.activity);
        this.props.onChange();
    }
}
