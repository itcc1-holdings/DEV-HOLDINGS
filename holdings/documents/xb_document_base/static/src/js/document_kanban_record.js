/**@odoo-module**/

import { KanbanRecord } from "@web/views/kanban/kanban_record";
import { useFileViewer } from "@web/core/file_viewer/file_viewer_hook";
import { DocumentKanbanCompiler } from "./document_kanban_compiler";
import { useBus, useService } from "@web/core/utils/hooks";
import { FileUploadProgressBar } from "@web/core/file_upload/file_upload_progress_bar";
import DocumentEntity from "./document_entity";
const { useState, onWillRender } = owl;

export class DocumentKanbanRecord extends KanbanRecord {
    setup() {
        super.setup();
        // this.messaging = useService("mail.messaging");
        this.state = useState({
            isSelected: false,
        });
        this.store = useService("mail.store");
        this.fileViewer = useFileViewer();
        const { uploads } = useService("file_upload");
        this.documentUploads = uploads;
        useBus(this.env.bus, "DOCUMENT_ACTION_MANAGER:SELECTED_RECORD", (ev) => {
            /**-Only highlight with selected record */
            if (ev.detail.select_mode == "single") {
                if (ev.detail.res_id != this.props.record.data.id) {
                    this.state.isSelected = false;
                } else {
                    this.state.isSelected = !this.state.isSelected;
                }
            } else {
                if (ev.detail.res_id == this.props.record.data.id) {
                    this.state.isSelected = !this.state.isSelected;
                }
            }
        });

        /**@override */
        onWillRender(() => {
            let record_data = this.props.record.data;
            this.doc = new DocumentEntity({
                doc_id: record_data.id,
                active: record_data.active,
                is_illusion_folder: record_data.is_illusion_folder,
                is_illusion_active: record_data.is_illusion_active,
                mimetype: record_data.mimetype,
                display_name: record_data.name,
                attachment_id: record_data.attachment_id[0],
                workspace_id: record_data.workspace_id,
                tag_ids: record_data.tag_ids.records.map((t) => {
                    return {...t._values, id: t.resId};
                }),
                action_ids: record_data.action_ids.records.map((act) => {
                    return {...act._values, id: act.resId};
                }),
                owner_id: record_data.owner_id,
                url: record_data.url,
                ytb_video_id: record_data.ytb_video_id,
            });
            this.doc._extractDocData(record_data);
            if (this.doc.isDocInSessionStorage(this.doc.doc_id)) {
                this.state.isSelected = true;
            }
        });
    }

    /**@override */
    onGlobalClick(ev) {
        /**
         * When click record:
         * - highlight/ unhighlight record was selected.
         * - show document information of selelected record in sidebar.
         * - use session storage to synchonize display between list and kanban.
         */
        // Preview is clicked
        if (ev.target.closest(".o_kanban_previewer") && this.props.record.data.attachment_id) {
            const attachment = this.store.Attachment.insert({
                id: this.props.record.data.attachment_id[0],
                filename: this.props.record.data.name,
                name: this.props.record.data.name,
                mimetype: this.props.record.data.mimetype,
            });
            this.fileViewer.open(attachment);
            return;
        }
        if (ev.target.closest("div[name='document_preview']")) {
            ev.stopPropagation();
            this._onOpenPreviewDocument(ev)
            return;
            // if (ev.cancelBubble) {
            //     return;
            // }
        }
        this.doc._updateSessionStorageSelectedDocuments({ action: "clear" });
        if (this.doc.isDocInSessionStorage(this.doc.doc_id)) {
            this.doc._updateSessionStorageSelectedDocuments({ action: "remove" });
        } else {
            this.doc._updateSessionStorageSelectedDocuments({ action: "reset" });
        }
        this.env.bus.trigger("DOCUMENT_ACTION_MANAGER:UPDATE-SIDEBAR", {
            webRecord: this.props.record,
        });
        this.env.bus.trigger("DOCUMENT_ACTION_MANAGER:SELECTED_RECORD", {
            res_id: this.props.record.data.id,
            select_mode: "single",
            webRecord: this.props.record,
        });
    }

    _onOpenPreviewDocument(ev) {
        if (this.props.record.data.type === "empty"){
            if (!this.doc.user_can_write){
                return
            }
            ev.target.querySelector(".o_kanban_replace_document").click();
        } else if (this.props.record.data.type === "folder"){
            this.env.searchModel.toggleWorkspaceCategoryValue(this.props.record.data.illusion_folder_id[0]);
        }
    }

    /**@override */
    getRecordClasses() {
        let classes = super.getRecordClasses();
        if (this.state.isSelected) {
            classes += " border-success";
        }
        return classes;
    }

    _onClickSelectedRecord(ev) {
        /**
         * - Select multiple record
         * - Keep highlight on records was selected before
         */
        ev.stopPropagation();
        let record_data = this.props.record.data;
        let doc = new DocumentEntity({
            doc_id: record_data.id,
            active: record_data.active,
            is_illusion_folder: record_data.is_illusion_folder,
            is_illusion_active: record_data.is_illusion_active,
            mimetype: record_data.mimetype,
            display_name: record_data.name,
            attachment_id: record_data.attachment_id[0],
            workspace_id: record_data.workspace_id,
            tag_ids: record_data.tag_ids.records.map((t) => {
                return {...t._values, id: t.resId};
            }),
            action_ids: record_data.action_ids.records.map((act) => {
                return {...act._values, id: act.resId};
            }),
            owner_id: record_data.owner_id,
            url: record_data.url,
            ytb_video_id: record_data.ytb_video_id,
        });
        doc._extractDocData(record_data);
        if (doc.isDocInSessionStorage(doc.doc_id)) {
            doc._updateSessionStorageSelectedDocuments({ action: "remove" });
        } else {
            doc._updateSessionStorageSelectedDocuments({ action: "add" });
        }
        this.env.bus.trigger("DOCUMENT_ACTION_MANAGER:UPDATE-SIDEBAR", {
            webRecord: this.props.record,
        });
        this.env.bus.trigger("DOCUMENT_ACTION_MANAGER:SELECTED_RECORD", {
            res_id: this.props.record.data.id,
            select_mode: "multiple",
            webRecord: this.props.record,
        });
    }

    /**
     * Get the current file upload for this record if there is any
     */
    getFileUpload() {
        return Object.values(this.documentUploads).find(
            (upload) => upload.data.get("document_id") == this.props.record.resId
        );
    }
}

DocumentKanbanRecord.components = {
    ...KanbanRecord.components,
    FileUploadProgressBar,
};
DocumentKanbanRecord.Compiler = DocumentKanbanCompiler
DocumentKanbanRecord.template = "xb_document_base.DocumentKanbanRecord";
