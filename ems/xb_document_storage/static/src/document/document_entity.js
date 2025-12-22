/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import DocumentEntity from "@xb_document_base/js/document_entity";

patch(DocumentEntity.prototype, {
    _extractDocData(doc_data) {
        super._extractDocData(doc_data);
        this.location_id = doc_data.location_id;
        this.root_location_id = doc_data.root_location_id;
        this.holder_id = doc_data.holder_id;
        this.storage_owner_id = doc_data.storage_owner_id;
        this.storage_status = doc_data.storage_status;
        this.expiry_date = doc_data.expiry_date;
    }
})
