/**@odoo-module */

import { EventBus, useSubEnv } from "@odoo/owl";
import { useDocumentUploadFromView } from "./hooks";
import { useService } from "@web/core/utils/hooks";
import { session } from "@web/session";
const DEFAULT_MAX_FILE_SIZE = 128 * 1024 * 1024;
import { useDropzone } from "@mail/core/common/dropzone_hook";
import { isDragSourceExternalFile } from "@mail/utils/common/misc";
import { _t } from "@web/core/l10n/translation";

const parseUploadEventData = async (ev)=>{
    const self = this;
    let uploadFiles = {};
    const queue = [];
    const folderPath = {};

    function processFile(files, folder) {
        let fullPath = '';
        let key = '/';
        // TODO: empty folder path
        if (folder){
            fullPath = folder.fullPath;
            let keyArrays = fullPath.split('/');
            keyArrays.pop();
            key = keyArrays.join("/");
            folderPath[key]= 1;
            if (!folder.isFile) {
                folderPath[folder.fullPath]= 1;
            }
        }
        if (!uploadFiles[key]){
            uploadFiles[key] = []
        }
        uploadFiles[key] = uploadFiles[key].concat(files);
    }

    async function addDirectory(item) {
        if (item.isDirectory) {
            var directoryReader = item.createReader();
            // var defFolders = new Deferred();

            const dirQueue = [];
            const results = await new Promise((resolve, reject) => {
                directoryReader.readEntries(resolve, reject);
            });
            if (!results.length) {
                return
            }

            for (const entry of results) {
                await addDirectory(entry)
            }
        } else {
            await new Promise((resolve, reject) => {
                item.file(function(file){
                    processFile([file], item);
                    resolve();
                }, reject)
            });
        }
    }

    async function addFiles(e){
        // if directory support is available
        if(e.dataTransfer && e.dataTransfer.items)
        {
            var items = e.dataTransfer.items;
            for (var i=0; i<items.length; i++) {
                var item = items[i].webkitGetAsEntry();
                if (item) {
                    await addDirectory(item);
                }
            }
            return;
        }

        // Fallback
        var files = e.target.files || e.dataTransfer.files;
        if (!files.length)
        {
            alert('File type not accepted');
            return;
        }
        processFile(files);
    }

    await addFiles(ev);

    return {
        folderPath: folderPath,
        uploadFiles: uploadFiles
    }
}

export const DocumentViewControllerMixin = (Controller) =>
    class extends Controller {
        setup() {
            useSubEnv({
                documentsViewBus: new EventBus(),
            });
            super.setup();
            Object.assign(this, useDocumentUploadFromView())
            this.maxUploadSize = session.max_file_upload_size || DEFAULT_MAX_FILE_SIZE;
            const self = this;
            const notification = useService("notification");
            useDropzone(
                this.rootRef,
                async (ev) => {
                    const folder = this.env.searchModel.getSelectedFolder();
                    if (!folder.id){
                        notification.add(_t('You cannot upload here. Please choice a specific folder before upload'), {
                            title: _t("Upload Error"),
                            sticky: true,
                            type: "danger",
                        });
                        return;
                    }
                    if (isDragSourceExternalFile(ev.dataTransfer)) {
                        const uploadData = await parseUploadEventData(ev);
                        const folderPaths = Object.keys(uploadData.folderPath);

                        let canUpload = true;
                        if (folderPaths.length){
                            const validationInfo = await this.rpc("/document/validate_and_process_workspace_paths", {
                                folder_paths: folderPaths,
                                workspace_id: this.env.searchModel.getSelectedFolderId()
                            })
                            if (validationInfo.status == 'error'){
                                canUpload = false
                                notification.add(validationInfo.message, {
                                    title: _t("Upload Error"),
                                    sticky: true,
                                    type: "danger",
                                });
                                return;
                            }
                        }
                        if (canUpload){
                            const readyToUploadFiles = uploadData.uploadFiles;
                            for (const key in readyToUploadFiles) {
                                if (Object.hasOwnProperty.call(readyToUploadFiles, key)) {
                                    // ev.dataTransfer.files
                                    self.uploadFiles({
                                        files: readyToUploadFiles[key],
                                        folderId: self.env.searchModel.getSelectedFolderId(),
                                        recordId: false,
                                        context: self.props.context,
                                        fullPath: key,
                                    });
                                }
                            }
                        }
                    }
                },
                "o-document-dropzone"
            );
        }
    }
