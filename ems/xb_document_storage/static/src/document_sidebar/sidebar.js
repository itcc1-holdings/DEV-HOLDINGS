/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import SideBar from "@xb_document_base/js/document_right_sidebar_component";

patch(SideBar.prototype, {
    updatePreviewDocuments(webRecord) {
        super.updatePreviewDocuments();
        const selected_document = this.selected_docs();
        let storage_location = false;
        let root_location = false;
        let storage_owner = false;
        let holder = false;
        let storage_status = false;
        let expiry_date = false;
        if (selected_document.length == 1) {
            storage_location = selected_document[0].location_id && selected_document[0].location_id[1] || false;
            root_location = selected_document[0].root_location_id && selected_document[0].root_location_id[1] || false;
            storage_owner = selected_document[0].storage_owner_id && selected_document[0].storage_owner_id[1] || false;
            holder = selected_document[0].holder_id && selected_document[0].holder_id[1] || false;
            expiry_date = selected_document[0].expiry_date && new Date(selected_document[0].expiry_date).toLocaleDateString() || false;
            storage_status = selected_document[0].storage_status || false;
        }
        this.state.storage_location = storage_location;
        this.state.root_location = root_location;
        this.state.storage_owner = storage_owner;
        this.state.holder = holder;
        this.state.expiry_date = expiry_date;
        this.state.storage_status = storage_status;
    },

    _onShowDocumentTransferHistory(ev) {
        let doc_ids = this.selected_docs().map((d) => {
            return d.doc_id;
        });
        this.actionService.doAction("xb_document_storage.document_document_action_server_view_transfer_history", {
            additionalContext: {
                active_ids: doc_ids,
                document_id: doc_ids[0],
                active_id: doc_ids[0],
                active_model: 'document.document'
            }
        });
    }
})