/** @odoo-module */

import { registry } from "@web/core/registry";
import { listView } from "@web/views/list/list_view";
import { DocumentListController } from "./document_list_controller";
import { DocumentListRenderer } from "./document_list_renderer";
import { DocumentSearchModel } from "./search_model";
import { DocumentControlPanel } from "./document_control_panel";

export const DocumentListView = {
    ...listView,
    Controller: DocumentListController,
    Renderer: DocumentListRenderer,
    // buttonTemplate: "DocumentKanbanView.Buttons",
    SearchModel: DocumentSearchModel,
    ControlPanel: DocumentControlPanel,
};

registry.category("views").add("document_list", DocumentListView);
