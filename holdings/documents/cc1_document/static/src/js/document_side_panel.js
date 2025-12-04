/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import SideBar from "@xb_document_base/js/document_right_sidebar_component";

patch(SideBar.prototype, {
    
    _onRequestDocumentsAccess(ev) {
        let doc_ids = this.selected_docs().map((d) => {
            return d.doc_id;
        });
        this.actionService.doAction("cc1_document.document_user_access_request_action_request", {
            additionalContext: {
                default_need_access: true,
                default_document_ids: [[6, 0, doc_ids]],
            }
        });
    }
})