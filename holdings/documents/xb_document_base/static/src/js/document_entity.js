/**@odoo-module**/
export default class DocumentEntity {
    constructor(doc_data) {
        this.doc_id = doc_data.doc_id;
        this.active = doc_data.active;
        this.is_illusion_folder = doc_data.is_illusion_folder;
        this.is_illusion_active = doc_data.is_illusion_active;
        this.mimetype = doc_data.mimetype;
        this.display_name = doc_data.display_name;
        this.attachment_id = doc_data.attachment_id;
        this.workspace_id = doc_data.workspace_id;
        (this.tag_ids = doc_data.tag_ids),
            (this.action_ids = doc_data.action_ids),
            (this.owner_id = doc_data.owner_id),
            (this.url = doc_data.url),
            (this.ytb_video_id = doc_data.ytb_video_id);
    }

    _extractDocData(doc_data){
        // Place holder for inherit
        this.description = doc_data.description;
        this.user_can_write = doc_data.user_can_write;
        this.user_can_read_data = doc_data.user_can_read_data;
        this.is_private = doc_data.is_private;
    }

    isDocInSessionStorage() {
        let storage_documents =
            sessionStorage.getItem("session_storage_doc") !== null
                ? JSON.parse(sessionStorage.getItem("session_storage_doc"))
                : [];
        let self = this;
        let exist_index = storage_documents.findIndex(function (doc) {
            return doc.doc_id == self.doc_id;
        });
        return exist_index != -1 ? true : false;
    }

    /**
     *
     * Update session storage when a document was selected or deselected.
     */
    _updateSessionStorageSelectedDocuments({ action }) {
        let storage_documents =
            sessionStorage.getItem("session_storage_doc") !== null
                ? JSON.parse(sessionStorage.getItem("session_storage_doc"))
                : [];
        let self = this;
        switch (action) {
            case "add":
                storage_documents = [...storage_documents, self];
                break;
            case "remove":
                storage_documents = storage_documents.filter((d) => d.doc_id !== self.doc_id);
                // _.reject(storage_documents, function (d) {
                //     return d.doc_id === self.doc_id;
                // });
                break;
            case "reset":
                storage_documents = [self];
                break;
            case "clear":
                storage_documents = storage_documents.filter((d) => d.doc_id !== self.doc_id);
                // _.reject(storage_documents, function (d) {
                //     return d.doc_id !== self.doc_id;
                // });
                break;
        }
        sessionStorage.setItem("session_storage_doc", JSON.stringify(storage_documents));
    }

    static _updateSessionStorageSelectedDocumentByIds({action, ids}){
        
    }

    static isDocInSessionStorage(docId) {
        let storage_documents =
            sessionStorage.getItem("session_storage_doc") !== null
                ? JSON.parse(sessionStorage.getItem("session_storage_doc"))
                : [];
        let exist_index = storage_documents.findIndex(function (doc) {
            return doc.doc_id == docId;
        });
        return exist_index != -1 ? true : false;
    }
}
