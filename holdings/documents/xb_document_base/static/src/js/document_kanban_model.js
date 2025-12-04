/** @odoo-module **/

import { RelationalModel } from "@web/model/relational_model/relational_model";

export class DocumentKanbanModel extends RelationalModel {

}
export class DocumentKanbanModelRecord extends RelationalModel.Record {

    async onReplaceDocument(ev) {
        if (!ev.target.files.length) {
            return;
        }
        await this.model.env.documentsViewBus.trigger("document-upload-files", {
            files: ev.target.files,
            folderId: this.data.workspace_id && this.data.workspace_id[0],
            recordId: this.resId,
            // tagIds: this.model.env.searchModel.getSelectedTagIds(),
        });
        ev.target.value = "";
    }

}

DocumentKanbanModel.Record = DocumentKanbanModelRecord;
