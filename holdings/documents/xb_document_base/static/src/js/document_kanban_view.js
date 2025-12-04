/**@odoo-module**/

import { registry } from "@web/core/registry";

import { kanbanView } from "@web/views/kanban/kanban_view";
import { DocumentKanbanController } from "@xb_document_base/js/document_kanban_controller";
import { DocumentKanbanRenderer } from "@xb_document_base/js/document_kanban_renderer";
import { DocumentSearchModel } from "./search_model";
import { DocumentKanbanModel } from "./document_kanban_model";
import { DocumentSearchPanel } from "./document_kanban_panel";
import { DocumentControlPanel } from "./document_control_panel";

export const DocumentKanbanView = {
    ...kanbanView,
    Controller: DocumentKanbanController,
    Renderer: DocumentKanbanRenderer,
    buttonTemplate: "DocumentKanbanView.Buttons",
    ControlPanel: DocumentControlPanel,
    SearchModel: DocumentSearchModel,
    SearchPanel: DocumentSearchPanel,
    Model: DocumentKanbanModel,
};

registry.category("views").add("document_kanban", DocumentKanbanView);
