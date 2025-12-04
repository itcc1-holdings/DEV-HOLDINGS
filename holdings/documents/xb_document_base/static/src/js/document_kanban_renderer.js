/**@odoo-module*/

import { KanbanRenderer } from "@web/views/kanban/kanban_renderer";
import { DocumentKanbanRecord } from "@xb_document_base/js/document_kanban_record";
import { SidebarDocumentPropertiesPanel } from "@xb_document_base/js/properties_panel/properties_panel";
import DocumentRightSideBarComponent from "@xb_document_base/js/document_right_sidebar_component";
import { FileUploadProgressContainer } from "@web/core/file_upload/file_upload_progress_container";
import { FileUploadProgressKanbanRecord } from "@web/core/file_upload/file_upload_progress_record";
import { DocumentChatterContainer } from "@xb_document_base/js/chatter/chatter_container";

import { useBus } from "@web/core/utils/hooks";
const { useState } = owl;
// import { bus } from "web.core";

export class DocumentKanbanRenderer extends KanbanRenderer {
    setup() {
        super.setup();
        this.state = useState({
            ...this.state,
            showChatter: false,
            showDocumentProperties: true,
        });
        this.threadModel = "document.document";
        useBus(this.env.bus, "DOCUMENT_ACTION_MANAGER:TOGGLE-CHATTER", () => {
            this.state.showChatter = !this.state.showChatter;
        });
        useBus(this.env.bus, "DOCUMENT_ACTION_MANAGER:SELECTED_RECORD", (ev) => {
            if(ev.detail.select_mode == 'multiple'){
                this.state.showChatter = false;
                this.state.showDocumentProperties = false;
            }
            this.state.webRecord = ev.detail.webRecord;
        });

        useBus(this.env.bus, "DOCUMENT_ACTION_MANAGER:DELETE-RECORD", () => {
            this.state.showChatter = false;
            this.state.showDocumentProperties = false;
        });

    }

    get threadId() {
        let storage_doc = JSON.parse(sessionStorage.getItem("session_storage_doc")) || [];
        if (storage_doc.length == 1) {
            return storage_doc[0].doc_id;
        }
        return null;
    }
}

DocumentKanbanRenderer.components = {
    ...KanbanRenderer.components,
    KanbanRecord: DocumentKanbanRecord,
    RightSideBar: DocumentRightSideBarComponent,
    FileUploadProgressContainer,
    FileUploadProgressKanbanRecord,
    ChatterContainer: DocumentChatterContainer,
    DocumentPropertiesPanel: SidebarDocumentPropertiesPanel
};
DocumentKanbanRenderer.props = [...KanbanRenderer.props, 'removeDocument?', 'restoreDocument?'];

DocumentKanbanRenderer.template = "xb_document_base.DocumentKanbanRenderer";
