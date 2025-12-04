/** @odoo-module */

import { usePopover } from "@web/core/popover/popover_hook";
import { useService } from "@web/core/utils/hooks";
import { ActionApprovalInfos } from "@xb_web_approval/approval_infos";
import { Component, onWillUnmount, useRef } from "@odoo/owl";

function useOpenExternal() {
    const closeFns = [];
    function open(_open) {
        const close = _open();
        closeFns.push(close);
        return close;
    }

    onWillUnmount(() => {
        closeFns.forEach((cb) => cb());
    });
    return open;
}

export class ActionApproval extends Component {
    setup() {
        this.dialog = useService("dialog");
        this.popover = usePopover(ActionApprovalInfos);
        this.rootRef = useRef("root");
        this.openExternal = useOpenExternal();
    }

    get approval() {
        return this.props.approval;
    }

    get state() {
        return this.approval.state;
    }

    toggleApprovalInfo() {
        if (this.env.isSmall) {
            if (this.isOpened) {
                this.closeInfos();
                this.closeInfos = null;
                return;
            }
            const onClose = () => {
                this.isOpened = false;
            };
            this.closeInfos = this.openExternal(() =>
                this.dialog.add(ActionApprovalInfos, { approval: this.approval }, { onClose })
            );
        } else {
            this.popover.open(this.rootRef.el, { approval: this.approval, isPopover: true });
        }
    }

    getEntry(ruleId) {
        return this.state.entries.find((e) => e.rule_id[0] === ruleId);
    }
}
ActionApproval.props = {
    approval: Object,
};
ActionApproval.template = "ActionApproval";
