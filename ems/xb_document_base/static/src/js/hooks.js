/**@odoo-module */
import { _t } from "@web/core/l10n/translation";
import { useBus, useService } from "@web/core/utils/hooks";
import { escape } from "@web/core/utils/strings";
import { memoize } from "@web/core/utils/functions";
import { formatFloat } from "@web/views/fields/formatters";
import { FormViewDialog } from "@web/views/view_dialogs/form_view_dialog";
import { useSetupView } from "@web/views/view_hook";
import { x2ManyCommands } from "@web/core/orm_service";
import { EventBus, onWillStart, markup, useComponent, useEnv, useRef, useSubEnv } from "@odoo/owl";


export function useDocumentUploadFromView() {
    const component = useComponent();
    const env = useEnv();
    const uploadService = useService('upload');
    const bus = env.documentsViewBus;
    const notification = useService("notification");
    const fileUpload = useService("file_upload");

    const handleUploadError = (result) => {
        notification.add(result.error, {
            title: _t("Error"),
            sticky: true,
        });
    };

    let wasUsingSampleModel = false;
    useBus(fileUpload.bus, "FILE_UPLOAD_ADDED", () => {
        if (component.model.useSampleModel) {
            wasUsingSampleModel = true;
            component.model.useSampleModel = false;
        }
    });

    useBus(fileUpload.bus, "FILE_UPLOAD_ERROR", async (ev) => {
        const { upload } = ev.detail;
        if (wasUsingSampleModel) {
            wasUsingSampleModel = false;
            component.model.useSampleModel = true;
        }
        if (upload.state !== "error") {
            return;
        }
        handleUploadError({
            error: _t("An error occured while uploading."),
        });
    });

    useBus(fileUpload.bus, "FILE_UPLOAD_LOADED", async (ev) => {
        wasUsingSampleModel = false;
        const { upload } = ev.detail;
        const xhr = upload.xhr;
        const uploadFileIds = upload.uploadFileIds || [];
        const result =
            xhr.status === 200
                ? JSON.parse(xhr.response)
                : { error: _t("status code: %s, message: %s", xhr.status, xhr.response) };
        if (result.error) {
            handleUploadError(result);
        } else {
            component.model.useSampleModel = false;
            if (uploadFileIds.length){
                for (let index = 0; index < uploadFileIds.length; index++) {
                    const fId = uploadFileIds[index];
                    const fileProgressToast = uploadService.progressToast.files[fId];
                    if (fileProgressToast){
                        fileProgressToast.progress = 100;
                        uploadService.deleteFile(fId);
                    }
                }
            }
            await component.model.load(component.props);
            if (!result.ids) {
                return;
            }
            const records = component.model.root.records;
            let count = 0;
            for (const record of records) {
                if (!result.ids.includes(record.resId)) {
                    continue;
                }
                record.onRecordClick(null, {
                    isKeepSelection: count++ !== 0,
                    isRangeSelection: false,
                });
            }
        }
    });

    const uploadFiles = async ({ files, folderId, recordId, context, fullPath }) => {
        const validFiles = component.maxUploadSize
            ? [...files].filter((file) => file.size <= component.maxUploadSize)
            : files;
        if (validFiles.length !== 0) {

            const fId = ++uploadService.fileId;
            const uploadFileProgress = uploadService.addFile({
                id: fId,
                name: validFiles[0].name,
                size: formatFloat(validFiles[0].size, { humanReadable: true }),
            })
            const upload = await fileUpload.upload("/document/upload_document", validFiles, {
                buildFormData: (formData) => {
                    formData.append("workspace_id", folderId);
                    formData.append("full_path", fullPath || '/');
                    // formData.append("workspace_id", obj.env.searchModel.active_workspace);
                    if (recordId) {
                        formData.append("document_id", recordId);
                    }
                    if (context) {
                        for (const key of [
                            "default_owner_id",
                            "default_res_id",
                            "default_res_model",
                        ]) {
                            if (context[key]) {
                                formData.append(key.replace("default_", ""), context[key]);
                            }
                        }
                    }
                },
                displayErrorNotification: false,
            });
            upload.uploadFileIds = [fId];
            // Progress Bar
            upload.xhr.upload.addEventListener("progress", async (ev) => {
                const progress = ev.loaded / ev.total * 100;
                uploadFileProgress.progress = progress;
            });
        }
        if (validFiles.length < files.length) {
            const message = _t(
                "Some files could not be uploaded (max size: %s).",
                formatFloat(component.maxUploadSize, { humanReadable: true })
            );
            return notification.add(message, { type: "danger" });
        }
    };

    useBus(bus, "document-upload-files", (ev) => {
        ev.detail.context = ev.detail.context || component.props.context;
        component.uploadFiles(ev.detail);
    });

    return {
        uploadFiles,
        onFileInputChange: async (ev) => {
            if (!ev.target.files.length) {
                return;
            }
            await component.uploadFiles({
                files: ev.target.files,
                folderId: env.searchModel.getSelectedFolderId(),
                recordId: false,
                context: component.props.context,
                // tagIds: env.searchModel.getSelectedTagIds(),
            });
            ev.target.value = "";
        },
    };
}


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
