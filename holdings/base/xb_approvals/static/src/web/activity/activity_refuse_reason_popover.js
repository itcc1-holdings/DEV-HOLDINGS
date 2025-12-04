/* @odoo-module */

import { Component, onMounted, useExternalListener, useRef, useState, onWillDestroy } from "@odoo/owl";

export class ApprovalActivityRefuseReason extends Component {
    static template = "xb_approvals.ApprovalActivityRefuseReason";
    static props = ["close?", "onRefuse"];


    setup() {
        this.textArea = useRef("textarea");
        this.state = useState({ reason: "" });
        onMounted(() => {
            this.textArea.el.focus();
        });
        this.timer = null;
        onWillDestroy(() => {
            if (this.timer) {
                clearTimeout(this.timer);
            }
        });
        useExternalListener(window, "keydown", this.onKeydown);
    }

    onKeydown(ev) {
        if (ev.key === "Escape" && this.props.close) {
            this.props.close();
        }
    }

    async onClickRefuse() {
        if (this.timer) {
            clearTimeout(this.timer);
            this.timer = null;
        }
        if (!this.state.reason) {
            this.textArea.el.focus();
            this.textArea.el.classList.add("is-invalid");
            this.timer = setTimeout(() => {
                this.textArea.el.classList.remove("is-invalid");
                this.timer = null;
            }, 1000);
            return;
        }
        this.props.onRefuse(this.state.reason);
    }
}
