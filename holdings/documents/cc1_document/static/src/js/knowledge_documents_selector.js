/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { KnowledgeDocumentSelector } from '@xb_knowledge/components/media_dialog/knowledge_documents_selector';
import { session } from "@web/session";

patch(KnowledgeDocumentSelector.prototype, {

    get attachmentsDomain() {
        const domain = super.attachmentsDomain;
        if (session.document_workspace_knowledge) {
            domain.unshift('|')
            domain.push(['document_id.workspace_id', 'child_of', session.document_workspace_knowledge])
        }
        return domain
    }
})
