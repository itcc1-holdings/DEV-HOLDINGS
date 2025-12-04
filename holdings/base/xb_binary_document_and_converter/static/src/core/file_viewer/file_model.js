/** @odoo-module **/

import { FileModel, FileModelMixin } from "@web/core/file_viewer/file_model";
import { Attachment } from "@mail/core/common/attachment_model";
import { patch } from "@web/core/utils/patch";
import { url } from "@web/core/utils/urls";

// same as convertible mimtypes in backend
const convertibleMimetypes = [
    'application/msword',
    'application/ms-word',
    'application/wps-office.docx',
    'application/vnd.ms-word.document.macroEnabled.12',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/vnd.oasis.opendocument.text',
    'application/mspowerpoint',
    'application/ms-powerpoint',
    'application/vnd.ms-powerpoint',
    'application/vnd.ms-powerpoint.addin.macroEnabled.12',
    'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    'application/vnd.oasis.opendocument.presentation',
    'application/msexcel',
    'application/ms-excel',
    'application/vnd.ms-excel.sheet.macroEnabled.12',
    'application/vnd.ms-excel.sheet.binary.macroEnabled.12',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'application/vnd.oasis.opendocument.spreadsheet',
    'application/vnd.ms-excel',
    'application/wps-office.xlsx',
]


const ConvertPreviewerMixin = () => ({
    isPdfConvertable(){
        return convertibleMimetypes.includes(this.mimetype)
    },

    get isViewable() {
        return super.isViewable || this.isPdfConvertable();
    },

    get isPdf() {
        let isPdf = super.isPdf;
        if (!isPdf && this.isPdfConvertable()){
            isPdf = true;
        }
        return isPdf;
    },

    get defaultSource() {
        if (this.isPdfConvertable()) {
            const route = url(this.getPdfConvertingRoute(), this.urlQueryParams);
            const encodedRoute = encodeURIComponent(route);
            return `/web/static/lib/pdfjs/web/viewer.html?file=${encodedRoute}#pagemode=none`;
        }
        return super.defaultSource;
    },

    getPdfConvertingRoute() {
        return `/web/office/convert_pdf/${this.id}`;
    },
})

patch(FileModel.prototype, ConvertPreviewerMixin());
patch(Attachment.prototype, ConvertPreviewerMixin());