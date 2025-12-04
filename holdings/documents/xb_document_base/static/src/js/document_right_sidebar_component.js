/**@odoo-module**/

const { Component, useState, onWillStart } = owl;
import { useBus, useService } from "@web/core/utils/hooks";
import { useFileViewer } from "@web/core/file_viewer/file_viewer_hook";
import { Many2XAutocomplete } from "@web/views/fields/relational_utils";
import { session } from "@web/session";
// import {_t, bus} from "web.core";
import { _t } from "@web/core/l10n/translation";
import { SidebarDocumentPropertiesPanel } from "./properties_panel/properties_panel";

class DocumentOwner extends Component {
    getDomain() {
        return [];
    }
}

DocumentOwner.components = {
    Many2XAutocomplete,
};

DocumentOwner.props = ["username", "onUpdateOwner"];
DocumentOwner.template = "xb_document_base.DocumentOwner";

class DocumentWorkspace extends Component {
    getDomain() {
        return [];
    }
}

DocumentWorkspace.components = {
    Many2XAutocomplete,
};

DocumentWorkspace.props = ["workspace_name", "onUpdateWorkspace"];
DocumentWorkspace.template = "xb_document_base.DocumentWorkspace";

class DocumentTags extends Component {
    _removeTag() {}
    getDomain() {
        return [];
    }
}

DocumentTags.components = {
    Many2XAutocomplete,
};

DocumentTags.props = ["tags", "onUpdateTags", "onRemoveTag"];
DocumentTags.template = "xb_document_base.DocumentTags";


function intersection() {
    var result = [];
    var lists;
  
    if(arguments.length === 1) {
      lists = arguments[0];
    } else {
      lists = arguments;
    }
  
    for(var i = 0; i < lists.length; i++) {
      var currentList = lists[i];
      for(var y = 0; y < currentList.length; y++) {
          var currentValue = currentList[y];
        if(result.indexOf(currentValue) === -1) {
          var existsInAll = true;
          for(var x = 0; x < lists.length; x++) {
            if(lists[x].indexOf(currentValue) === -1) {
              existsInAll = false;
              break;
            }
          }
          if(existsInAll) {
            result.push(currentValue);
          }
        }
      }
    }
    return result;
  }

export default class DocumentRightSideBarComponent extends Component {
    setup() {
        super.setup();
        this.rpc = useService("rpc");
        this.store = useService("mail.store");
        this.fileViewer = useFileViewer();
        this.actionService = useService("action");
        this.dialogService = useService('dialog');
        this.userService = useService("user");
        this.regexWebimage = new RegExp("image.*(gif|jpeg|jpg|png)");
        this.regexPreviewable = new RegExp("(image|video|application/pdf|text)");
        this.selected_docs = () =>
            sessionStorage.getItem("session_storage_doc") !== null
                ? JSON.parse(sessionStorage.getItem("session_storage_doc"))
                : [];
        this.state = useState({
            previewDocuments: this.selected_docs().slice(0, 4),
            countSelectedDocument: this.selected_docs().length,
            canWrite: false,
            actions: [],
            displayNameDoc: null,
            displayUrlDoc: null,
            username: "",
            workspace_name: "",
            tags: [],
            showDocumentProperties: false,
        });
        useBus(this.env.bus, "DOCUMENT_ACTION_MANAGER:UPDATE-SIDEBAR", (ev) => {
            this.updatePreviewDocuments(ev.detail.webRecord);
        });

        useBus(this.env.bus, "DOCUMENT_ACTION_MANAGER:DELETE-RECORD", (ev) => {
            sessionStorage.setItem('session_storage_doc', JSON.stringify([]));
            this.state.countSelectedDocument = 0
        });

        // bus.on("DOCUMENT_ACTION_MANAGER:DELETE-RECORD", this, () => {
        //     sessionStorage.setItem('session_storage_doc', JSON.stringify([]));
        //     this.state.countSelectedDocument = 0
        // });

        onWillStart(async () => {
            await this.userService
                .hasGroup("xb_document_base.document_group_manager")
                .then((hasGroup) => (this.isDocManager = hasGroup));
            // await this.userService
            //     .hasGroup("xb_document_base.document_group_user")
            //     .then((hasGroup) => (this.isDocOfficer = hasGroup));
        });
    }

    updatePreviewDocuments(webRecord) {
        let selected_document = this.selected_docs();
        this.state.previewDocuments = selected_document.slice(0, 4);
        this.state.countSelectedDocument = selected_document.length;
        this.state.canWrite = false;
        this.state.isPrivate = false;
        this.state.canShare = false;
        this.state.canReadData = false;
        this.state.displayDetail = false;
        this.state.showDocumentProperties = false;
        if (selected_document.length == 1) {
            let _doc = selected_document[0];
            this.state.displayNameDoc = _doc.display_name;
            this.state.canWrite = _doc.user_can_write;
            this.state.canReadData = _doc.user_can_read_data;
            this.state.isPrivate = _doc.is_private;
            this.state.displayNote = _doc.description;
            this.state.displayUrlDoc = _doc.url;
            this.state.mimetype = _doc.mimetype;
            this.state.username = _doc.owner_id[1]  // _.last
            this.state.workspace_name = _doc.workspace_id[1]  // _.last
            this.state.workspace_id = _doc.workspace_id[0]  // _.last
            this.state.showDocumentProperties = true;
            // only display detail on file
            if (!_doc.is_illusion_folder){
                this.state.displayDetail = true;
                this.state.canShare = true;
            }
            this.env.bus.trigger("DOCUMENT_ACTION_MANAGER:UPDATE-CHATTER", {
                res_id: _doc.doc_id,
                webRecord: webRecord,
            });
        }else{
            const doc_users = [];
            const doc_workspaces = [];
            let canWrite = true;
            let isPrivate = false;
            let canReadData = true;
            let canUpdateOwner = true;
            for (let index = 0; index < selected_document.length; index++) {
                const _doc = selected_document[index];
                doc_users.push(_doc.owner_id);
                doc_workspaces.push(_doc.workspace_id);
                if (!_doc.user_can_write){
                    canWrite = false;
                }
                if (!_doc.user_can_read_data){
                    canReadData = false;
                }
                if (!_doc.is_illusion_folder){
                    this.state.canShare = true;
                }
                if (_doc.is_private){
                    isPrivate = true;
                }
            }
            this.state.canWrite = canWrite;
            this.state.isPrivate = isPrivate;
            this.state.canReadData = canReadData;
            let users = [...new Set(doc_users.map((u) => u[0]))];
            let workspace = [...new Set(doc_workspaces.map((w) => w[0]))];
            this.state.displayNameDoc = null;
            this.state.displayNote = null;
            this.state.displayUrlDoc = null;
            this.state.mimetype = null;
            if(users.length > 1){
                this.state.username = _t("Multiple values");
            }
            if(workspace.length > 1){
                this.state.workspace_name = _t("Multiple values");
                this.state.workspace_id = false;
            }
        }
        this.state.actions = this._getListAction();
        this.state.tags = this._getListTags();
    }

    _getListAction() {
        let docs_actions = this.selected_docs().map((d) => {
            return d.action_ids;
        });
        let common_action_ids;
        if (docs_actions.length == 1){
            common_action_ids = docs_actions.map((doc_actions) => {
                    return doc_actions.map((a) => {
                        return a.id || 0;
                    });
                })[0]
        } else {
            common_action_ids = intersection(
                ...docs_actions.map((doc_actions) => {
                    return doc_actions.map((a) => {
                        return a.id || 0;
                    });
                })
            );
        }
        let common_actions = [].concat(...docs_actions).filter((t) => {
            return common_action_ids.includes(t.id);
        });
        
        const mapActions = {};
        common_actions.forEach(action => {
            mapActions[action.id] = action
        });
        return Object.values(mapActions);
    }

    _getListTags() {
        let docs_tags = this.selected_docs().map((t) => {
            return t.tag_ids
        })
        let common_tag_ids;
        if (docs_tags.length == 1){
            common_tag_ids = docs_tags.map((doc_tags) => {
                return doc_tags.map(t => {
                    return t.id || 0
                })
            })[0]
        } else {
            common_tag_ids = intersection(
            ...docs_tags.map((doc_tags) => {
                return doc_tags.map(t => {
                    return t.id || 0
                })
            })
        );
        }

        let common_tags = [].concat(...docs_tags).filter((t) => {
            return common_tag_ids.includes(t.id);
        });

        const mapTags = {};
        common_tags.forEach(tag => {
            mapTags[tag.id] = tag
        });
        return Object.values(mapTags);
    }

    _onDownloadDocument(ev) {
        let selected_docs = this.selected_docs();
        let doc_ids = selected_docs.map((d) => {
            return d.doc_id;
        });
        if (doc_ids.length > 1) {
            window.location = `/document/download?model=document.document&ids=${doc_ids.toString()}&download=true`;
        } else if (doc_ids.length === 1) {
            if (selected_docs[0].url) {
                window.open(selected_docs[0].url, "_blank");
            } else {
                window.location = `/web/content/document.document/${doc_ids[0]}/datas?download=true`;
            }
        }
    }

    // Action buttons

    _onShareDocument(ev) {
        let ctx = {};
        let doc_ids = this.selected_docs().map((d) => {
            return d.doc_id;
        });
        this.actionService.doAction({
            name: _t("Share Documents URL"),
            type: "ir.actions.act_window",
            res_model: "document.share",
            target: "new",
            views: [[false, "form"]],
            context: Object.assign({}, ctx, {
                default_document_ids: [[6, 0, doc_ids]],
            }),
        });
    }

    _onChangeDocumentName(ev) {
        this.state.displayNameDoc = ev.target.value;
        this._updateDocument(["name"], {
            name: {
                data: ev.target.value,
                action: "CHANGE",
            },
        });
    }

    _onChangeDocumentNote(ev) {
        this.state.displayNote = ev.target.value;
        this._updateDocument(["description"], {
            description: {
                data: ev.target.value,
                action: "CHANGE",
            },
        });
    }

    _onPrintDocumentQrCode(ev) {
        let doc_ids = this.selected_docs().map((d) => {
            return d.doc_id;
        });
        this.actionService.doAction("xb_document_base.action_report_document_document_qr_code", {
            additionalContext: {
                active_ids: doc_ids,
                active_id: doc_ids[0],
                active_model: 'document.document'
            }
        });
    }

    _onUpdateDocumentOwner(ev) {
        // let doc_ids = this.selected_docs().map((d) => {
        //     return d.doc_id;
        // });
        let doc_ids = [];
        let owner_map = {};
        const selected_docs = this.selected_docs();
        for (let index = 0; index < selected_docs.length; index++) {
            const doc = selected_docs[index];
            if (doc.user_can_write){
                doc_ids.push(doc.doc_id);
                owner_map[doc.owner_id[0]] = 1;
            }
        }
        const owner_ids = Object.keys(owner_map);

        this.actionService.doAction("xb_document_base.document_update_wizard_action_update_owner", {
            additionalContext: {
                default_document_ids: [[6, 0, doc_ids]],
                default_new_owner_id: owner_ids.length == 1 ? +owner_ids[0] : false,
            }
        });
    }

    _onGrantDocumentAccess(ev) {
        let doc_ids = this.selected_docs().map((d) => {
            return d.doc_id;
        });
        this.actionService.doAction("xb_document_base.document_document_action_server_grant_access", {
            additionalContext: {
                active_ids: doc_ids,
                document_id: doc_ids[0],
                active_id: doc_ids[0],
                active_model: 'document.document'
            }
        });
    }

    // update data

    _onChangeDocumentUrl(ev) {}

    _onToggleChatter(ev) {
        this.env.bus.trigger("DOCUMENT_ACTION_MANAGER:TOGGLE-CHATTER");
    }

    onUpdateOwner(value) {
        if (!value) {
            return;
        }
        this._updateDocument(["owner_id"], {
            owner_id: {
                id: value[0].id,
                action: "CHANGE",
            },
        });
    }

    onUpdateWorkspace(value) {
        if (!value) {
            return;
        }
        this._updateDocument(["workspace_id"], {
            workspace_id: {
                id: value[0].id,
                action: "CHANGE",
            },
        });
    }

    onUpdateTags(value) {
        if (!value) {
            return;
        }
        let tag = this.state.tags.find((t) => {
            return t.id == value[0].id;
        });
        if (!!!tag) {
            this._updateDocument(["tag_ids"], {
                tag_ids: {
                    id: value[0].id,
                    action: "ADD_NEW",
                },
            });
        }
    }

    onRemoveTag(ev) {
        ev.stopPropagation();
        let tag_id = parseInt($(ev.target).attr("data-tag-id"));
        let index = this.state.tags.findIndex((item) => item.id === tag_id);
        this.state.tags.splice(index, 1);
        this._updateDocument(["tag_ids"], {
            tag_ids: {
                id: tag_id,
                action: "REMOVE",
            },
        });
    }

    /**
     * Update document.
     * @param {*} fields
     * @param {*} value
     */
    _updateDocument(fields, value) {
        let self = this;
        let doc_ids = this.selected_docs().map((d) => {
            return d.doc_id;
        });
        if (!this.state.canWrite){
            return
        }
        this.rpc("/document/update", {
            data: {
                document_ids: doc_ids,
                fields,
                value,
            },
        }).then(function (result) {
			if (result.length) {
				let _doc = result[0]
		        self.state.workspace_name = _doc.workspace_id.display_name;
		        self.state.tags = _doc.tag_ids
		        self.state.username = _doc.owner_id.display_name;
		    }
            self.env.bus.trigger("DOCUMENT_ACTION_MANAGER:UPDATE_DOCUMENT");
        });
    }

    _onHandleAction(ev) {
        var self = this;
        let doc_ids = this.selected_docs().map((d) => {
            return d.doc_id;
        });
        this.rpc("/document/handle_action", {
            document_ids: doc_ids,
            action_id: ev.target.getAttribute("data-action-id"),
        }).then(function (result) {
            if (result.documents.length) {
                let _doc = result.documents[0];
                self.state.displayNameDoc = _doc.display_name;
                self.state.displayNote = _doc.description;
                self.state.displayUrlDoc = _doc.url;
                self.state.mimetype = _doc.mimetype;
                self.state.actions = self._getListAction();
                self.state.username = _doc.owner_id.display_name;
                self.state.workspace_name = _doc.workspace_id.display_name;
                self.state.tags = _doc.tag_ids;
                self.env.bus.trigger("DOCUMENT_ACTION_MANAGER:REFRESH_CHATTER");
                self.env.bus.trigger("DOCUMENT_ACTION_MANAGER:UPDATE_DOCUMENT");
            }
        });
    }

    _onPreviewDocument(doc) {
        if (!doc.user_can_read_data){
            return;
        }
        let binaryPreviewable = this.regexPreviewable.test(doc.mimetype)
        let webimage = this.regexWebimage.test(doc.mimetype)
        let attachment_id = doc.attachment_id
        if (attachment_id && (binaryPreviewable || webimage)) {
            const attachment = this.store.Attachment.insert({
                id: attachment_id,
                filename: doc.display_name,
                name: doc.display_name,
                mimetype: doc.mimetype,
            });
            this.fileViewer.open(attachment);
            return;
        }
    }

    _openWorkspace(ev){
        this.updatePreviewDocuments({});
        this.env.searchModel.toggleWorkspaceCategoryValue(this.state.workspace_id);
    }

    _onArchiveDocument(ev) {
        if (this.props.removeDocument){
            return this.props.removeDocument(false);
        }
    }
    _onDeleteDocument(ev) {
        if (this.props.removeDocument){
            return this.props.removeDocument(true);
        }
    }

    _onUnarchiveDocument(ev) {
        if (this.props.restoreDocument){
            return this.props.restoreDocument();
        }
    }

}
DocumentRightSideBarComponent.props = {
    removeDocument: { type: Function, optional: true },
    restoreDocument: { type: Function, optional: true },
    showDocumentProperties: { type: Boolean, optional: true },
    webRecord: { type: Object, optional: true },
};
DocumentRightSideBarComponent.components = {
    DocumentOwner,
    DocumentWorkspace,
    DocumentTags,
    DocumentPropertiesPanel: SidebarDocumentPropertiesPanel,
};

DocumentRightSideBarComponent.template = "xb_document_base.DocumentRightSideBarComponent";
