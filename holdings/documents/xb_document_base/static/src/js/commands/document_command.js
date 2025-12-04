/** @odoo-module */

import { Component, onMounted } from "@odoo/owl";
import { HotkeyCommandItem } from "@web/core/commands/default_providers";
import { useService } from "@web/core/utils/hooks";
import { useFileViewer } from "@web/core/file_viewer/file_viewer_hook";


class DocumentCommandFileViewer extends Component {
    setup() {
        this.fileViewer = useFileViewer();
        onMounted(() => {
            this.fileViewer.open(this.props.file);
        });
    }

    static template = 'DocumentCommandFileViewer';
}

export class DocumentCommand extends Component {
    setup() {
        this.store = useService("mail.store");
        this.dialog = useService("dialog");
        this.actionService = useService("action");
    }

    async onCommandClicked(event, index) {
        event.preventDefault();
        // let commandPalette close itself
        // event.stopPropagation();
        const document = this.props.record;
        const file = this.store.Attachment.insert({
            id: document.attachment_id[0],
            filename: document.display_name,
            name: document.display_name,
            mimetype: document.mimetype
        });
        if (file.isViewable) {
            // Hacky to avoid close file viewer when close command palette
            this.dialog.add(DocumentCommandFileViewer, {file: file});
        } else {
            this.actionService.doAction('xb_document_base.ir_actions_server_show_document', {
                additionalContext: {
                    document_ids: [document.id]
                }
            });
        }
    }
}
DocumentCommand.template = 'DocumentCommandTemplate';

// Advanced search command
export class DocumentExtraCommand extends HotkeyCommandItem {}
DocumentExtraCommand.template = 'DocumentExtraCommandTemplate';
