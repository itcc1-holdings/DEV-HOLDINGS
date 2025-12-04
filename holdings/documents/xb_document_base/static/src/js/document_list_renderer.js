/** @odoo-module */

import { ListRenderer } from "@web/views/list/list_renderer";
import DocumentRightSideBarComponent from "@xb_document_base/js/document_right_sidebar_component";
import { DocumentListCheckbox } from "./document_list_checkbox";
import { DocumentChatterContainer } from "@xb_document_base/js/chatter/chatter_container";
import { useBus, useService } from "@web/core/utils/hooks";
// import { bus } from "web.core";

import DocumentEntity from "./document_entity";

export class DocumentListRenderer extends ListRenderer {
    setup() {
        super.setup();
        this.rpc = useService("rpc");
        Object.assign(this.state, {
            showChatter: false,
        });
        this.threadModel = "document.document";
        useBus(this.env.bus, "DOCUMENT_ACTION_MANAGER:TOGGLE-CHATTER", (ev) => {
            this.state.showChatter = !this.state.showChatter;
        });

        useBus(this.env.bus, "DOCUMENT_ACTION_MANAGER:UPDATE-SIDEBAR", (ev) => {
            let storage_doc = JSON.parse(sessionStorage.getItem("session_storage_doc")) || [];
            if (storage_doc.length != 1) {
                this.state.showChatter = false;
            }
            this.state.webRecord = ev.detail.webRecord;
        });

        useBus(this.env.bus, "DOCUMENT_ACTION_MANAGER:DELETE-RECORD", () => {
            this.state.showChatter = false;
        });

        // bus.on("DOCUMENT_ACTION_MANAGER:DELETE-RECORD", this, () => {
        //     this.state.showChatter = false;
        // });
    }

    /**@override */
    toggleSelection() {
        const list = this.props.list;
        let self = this;
        this.rpc("/document/read", {
            document_ids: list.records.map((r) => r.resId),
            fields: ["id", "name", "mimetype", "attachment_id", "workspace_id", "tag_ids", "owner_id"],
        }).then(function (res) {
            if (list.selection.length === list.records.length) {
                // Deselect all records.
                list.records.forEach((record) => {
                    record.toggleSelection(false);
                    list.selectDomain(false);
                });
                sessionStorage.setItem("session_storage_doc", JSON.stringify([]));
            } else {
                // Select all records.
                let storage_documents = [];
                list.records.forEach((record) => {
                    record.toggleSelection(true);
                });
                res.forEach((element) => {
                    let doc = new DocumentEntity(element);
                    storage_documents = [...storage_documents, doc];
                    sessionStorage.setItem("session_storage_doc", JSON.stringify(storage_documents));
                });
            }
            self.env.bus.trigger("DOCUMENT_ACTION_MANAGER:UPDATE-SIDEBAR", {
                webRecord: null,
            });
        });
    }

    /**@override */
    toggleRecordSelection(record) {
        super.toggleRecordSelection(record);
        let self = this;
        this.rpc("/document/read", {
            document_ids: [record.resId],
            fields: ["id", "name", "mimetype", "attachment_id", "workspace_id", "tag_ids", "owner_id"],
        }).then(function (res) {
            res.forEach((element) => {
                let doc = new DocumentEntity(element);
                // Only trigger this process when the click event is manually triggered.
                if (!!document) {
                    if (record.defaultContext && record.defaultContext.first_load) {
                        record.defaultContext = null;
                    } else {
                        if (doc.isDocInSessionStorage(doc.doc_id)) {
                            doc._updateSessionStorageSelectedDocuments({ action: "remove" });
                        } else {
                            doc._updateSessionStorageSelectedDocuments({ action: "add" });
                        }
                    }
                }
            });
            if(!record.model.update_from_side_bar){
                self.env.bus.trigger("DOCUMENT_ACTION_MANAGER:UPDATE-SIDEBAR", {
                    webRecord: record,
                });
            }else{
                delete record.model.update_from_side_bar;
            }
        });
    }

    /**@override */
    onCellClicked(record, column, ev) {
        // when clicking on a cell, we want open right sidebar
        super.onCellClicked(record, column, ev);
        this.toggleRecordSelection(record);
    }

    get threadId() {
        let storage_doc = JSON.parse(sessionStorage.getItem("session_storage_doc")) || [];
        if (storage_doc.length == 1) {
            return storage_doc[0].doc_id;
        }
        return null;
    }
}

DocumentListRenderer.components = {
    ...ListRenderer.components,
    CheckBox: DocumentListCheckbox,
    RightSideBar: DocumentRightSideBarComponent,
    ChatterContainer: DocumentChatterContainer,
};
DocumentListRenderer.template = "xb_document_base.DocumentListRenderer";
DocumentListRenderer.recordRowTemplate = "xb_document_base.ListRenderer.RecordRow";
