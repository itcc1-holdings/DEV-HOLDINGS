/** @odoo-module **/

import { ControlPanel } from "@web/search/control_panel/control_panel";

export class DocumentControlPanel extends ControlPanel {
    onViewClicked(viewType) {
        this.env.searchModel.storeWorkspaceSearchPanelState();
        super.onViewClicked(viewType);
    }
}

DocumentControlPanel.template = "document.ControlPanel";
