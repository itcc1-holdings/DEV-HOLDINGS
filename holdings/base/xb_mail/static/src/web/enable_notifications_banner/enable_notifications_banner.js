/* @odoo-module */

import { Component, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { registry } from "@web/core/registry";

export class EnableNotificationsBanner extends Component {
    static template = "xb_mail.EnableNotificationsBanner";
    setup() {
        super.setup();
        this.notification = useState(useService("mail.notification.permission"));
        this.state = useState({
            canOpen: true,
        })
    }

    get show() {
        return this.notification.permission === "prompt";
    }

    enableNotifications(ev) {
        ev.preventDefault();
        this.notification.requestPermission();
        this.state.canOpen = false; // Disable the banner after the user has clicked on it
    }
}

registry.category("main_components").add("mail.EnableNotificationsBanner", { Component: EnableNotificationsBanner });
