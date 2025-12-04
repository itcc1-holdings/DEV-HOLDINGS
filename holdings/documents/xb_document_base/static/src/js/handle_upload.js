/**@odoo-module */
import { session } from "@web/session";
import { formatFloat } from "@web/views/fields/formatters";
import { sprintf } from "@web/core/utils/strings";
import { _t } from "@web/core/l10n/translation";
const DEFAULT_MAX_FILE_SIZE = 128 * 1024 * 1024;


export async function uploadProcessing(obj, ev){
    let max_upload_size = session.max_file_upload_size || DEFAULT_MAX_FILE_SIZE;
    for (const file of ev.target.files) {
        if (file.size > max_upload_size) {
            obj.notification.add(
                sprintf(
                    _t("The selected file exceed the maximum file size of %s."),
                    formatFloat(max_upload_size, { humanReadable: true })
                ),
                {
                    title: _t("File upload"),
                    sticky: true,
                    type: "danger",
                }
            );
            return;
        }
    }
    let result = await obj.fileUploadService.upload("/document/upload_document", ev.target.files, {
        buildFormData: (formData) => {
            formData.append("workspace_id", obj.env.searchModel.active_workspace);
            if (ev.recordId) {
                formData.append("document_id", ev.recordId);
            }
        },
    });
    result.xhr.addEventListener("readystatechange", function () {
        if (this.readyState === 4) {
            let response = JSON.parse(this.response);
            if (response.error != undefined) {
                obj.notification.add(response.error, {
                    title: _t("Upload Error"),
                    sticky: true,
                    type: "danger",
                });
            }
        }
    });
    ev.target.value = "";
}
