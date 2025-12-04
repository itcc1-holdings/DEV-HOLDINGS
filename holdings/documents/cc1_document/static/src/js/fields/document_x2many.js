/** @odoo-module **/

import { registry } from "@web/core/registry";
// import { ListRenderer } from "@web/views/list/list_renderer";
import { X2ManyField, x2ManyField } from "@web/views/fields/x2many/x2many_field";
// import { useEffect } from "@odoo/owl";
import { DocumentKanbanRenderer } from "@xb_document_base/js/document_kanban_renderer";

export class X2ManyDocumentKanbanRenderer extends DocumentKanbanRenderer {}
X2ManyDocumentKanbanRenderer.template = "web.KanbanRenderer"


export class DocumentX2ManyKanban extends X2ManyField {}
DocumentX2ManyKanban.components = {
    ...X2ManyField.components,
    KanbanRenderer: X2ManyDocumentKanbanRenderer,
};

export const sectionFieldOne2Many = {
    ...x2ManyField,
    component: DocumentX2ManyKanban,
    additionalClasses: [...x2ManyField.additionalClasses || [], "o_field_document_x2many_kanban"],
};

registry.category("fields").add("document_many2many_kanban", sectionFieldOne2Many);
