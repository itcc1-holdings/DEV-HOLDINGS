/** @odoo-module **/

import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { useFileViewer } from "@web/core/file_viewer/file_viewer_hook";
import { useService } from "@web/core/utils/hooks";
import {Many2ManyBinaryField, many2ManyBinaryField} from '@web/views/fields/many2many_binary/many2many_binary_field'
import { standardFieldProps } from "@web/views/fields/standard_field_props";


export class Many2manyAttachmentPreview extends Many2ManyBinaryField {
    static template = 'xb_attachment_preview.Many2ManyBinaryFieldPreview';

    static props = {
        ...standardFieldProps,
        quickPreview: { type: Boolean, optional: true },
    }

    setup(){
        super.setup();
        this.fileViewer = useFileViewer();
        this.store = useService("mail.store");
    }
    get attachments() {
        return this.store.Attachment.insert(this.files.map((file) => ({
            id: file.id,
            name: file.name,
            filename: file.name,
            mimetype: file.mimetype,
        })))
    }

    openPreviewFile(attachment, attachments){
        this.fileViewer.open(attachment, attachments);
    }
}

export const M2MAttachmentPreview = {
    ...many2ManyBinaryField,
    component: Many2manyAttachmentPreview,
    extractProps: ({ attrs, options }) => ({
        quickPreview: options.quick_preview,
    }),
}

registry.category('fields').add('many2many_attachment_preview', M2MAttachmentPreview);
