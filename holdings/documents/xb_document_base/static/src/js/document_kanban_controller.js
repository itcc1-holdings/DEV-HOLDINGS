/**@odoo-module**/
import { _t } from "@web/core/l10n/translation";
import { KanbanController } from "@web/views/kanban/kanban_controller";
import { useBus, useService } from "@web/core/utils/hooks";
const { useRef, useState, onMounted } = owl;
import { DocumentViewControllerMixin } from "./document_view_controller_mixin";
import { x2ManyCommands }from "@web/core/orm_service";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { DocumentKanbanSearchBar } from "./search/document_search_bar";



export class DocumentKanbanController extends DocumentViewControllerMixin(KanbanController) {
    setup() {
        super.setup();
        this.actionService = useService("action");
        this.rpc = useService("rpc");
        this.notification = useService("notification");
        this.uploadFileInputRef = useRef("uploadFileInput");
        this.searchBarToggler.state.showSearchBar = this.env.searchModel.facets.length > 0 || this.props.context.search_mode === 'advanced';

        useBus(this.env.bus, "DOCUMENT_ACTION_MANAGER:UPDATE_DOCUMENT", async (ev) => {
            await this.model.load();
        });
        this.state = useState({
            is_add_document: !!this.env.searchModel.active_workspace && this.env.searchModel.isActiveWritableFolder(),
        });

        useBus(this.env.searchModel, "update", () => {
            this.state.is_add_document = !!this.env.searchModel.active_workspace && this.env.searchModel.isActiveWritableFolder();
        });

        useBus(this.env.bus, "DOCUMENT_ACTION_MANAGER:SHOW-SEARCH-BAR", (ev) => {
            this._triggerSearchAdvancedMode()
        });
    }

    get addLinkDocument() {
        this.actionService.doAction("xb_document_base.document_document_add_link_action", {
            additionalContext: {
                default_workspace_id: this.env.searchModel.active_workspace,
            },
            onClose: async () => {
                await this.model.root.load();
                this.model.notify();
            },
        });
    }

    // custom

    onBackToPreviousWorkspace(){
        return this.env.searchModel.backToPreviousWorkspace();
    }

    _triggerSearchAdvancedMode(){
        // toggleSearchBar only work on small screen
        this.searchBarToggler.state.showSearchBar = true;
        // this.env.searchModel.trigger("focus-search");
    }

    doSearchDocument(){
        const activeWorkspace = this.env.searchModel.active_workspace;
        this.env.services.command.openMainPalette({
            searchValue: '>',
            commandStateByNamespace: {
                '>': {
                    activeWorkspace
                }
            }
        });
    }

    // Listeners
    onClickDocumentRequest(){
        this.actionService.doAction("xb_document_base.action_request_document_form", {
            additionalContext: {
                default_partner_id: this.props.context.default_partner_id || false,
                default_workspace_id: this.env.searchModel.getSelectedFolderId() || this.env.searchModel.getFolders()[1].id,
                // default_tag_ids: [x2ManyCommands.set(this.env.searchModel.getSelectedTagIds())],
                default_res_id: this.props.context.default_res_id || false,
                default_res_model: this.props.context.default_res_model || false,
            },
            fullscreen: this.env.isSmall,
            onClose: async () => {
                await this.model.root.load();
                this.model.useSampleModel = this.model.root.records.length === 0;
                this.model.notify();
            },
        });
    }

    async openDeleteConfirmationDialog(callback, isDelete) {
        const body = _t("Are you sure you want to remove the document(s)?");
        const dialogProps = {
            title: isDelete ? _t("Delete permanently") : _t("Move to trash"),
            body: body,
            confirmLabel: isDelete ? _t("Delete permanently") : _t("Move to trash"),
            cancelLabel: _t("Discard"),
            confirm: async () => {
                await callback();
                await this.model.root.load();
                this.env.bus.trigger("DOCUMENT_ACTION_MANAGER:DELETE-RECORD",{
                    webRecord: null
                });
            },
            cancel: () => {},
        };
        this.dialog.add(ConfirmationDialog, dialogProps);
    }

    async openRestoreConfirmationDialog(callback) {
        const body = _t("Are you sure you want to restore the document(s)?");
        const dialogProps = {
            title: _t("Restore documents"),
            body: body,
            confirmLabel: _t("Ok"),
            cancelLabel: _t("Discard"),
            confirm: async () => {
                await callback();
                await this.model.root.load();
            },
            cancel: () => {},
        };
        this.dialog.add(ConfirmationDialog, dialogProps);
    }

    removeDocument(isDelete) {
        const callback = async () => {
            const selected_docs = sessionStorage.getItem("session_storage_doc") !== null
                    ? JSON.parse(sessionStorage.getItem("session_storage_doc"))
                    : [];
            if (!selected_docs.length) return;
            await this.rpc("/document/remove", {
                document_ids: selected_docs.map((r) => r.doc_id),
            })
            await this.env.searchModel._reloadSearchModelWorkspace();
        };
        return this.openDeleteConfirmationDialog(callback, isDelete);
    }

    restoreDocument(){
        const callback = async () => {
            const selected_docs = sessionStorage.getItem("session_storage_doc") !== null
                    ? JSON.parse(sessionStorage.getItem("session_storage_doc"))
                    : [];
            if (!selected_docs.length) return;
            await this.rpc("/document/restore", {
                document_ids: selected_docs.map((r) => r.doc_id),
            })
            await this.env.searchModel._reloadSearchModelWorkspace();
        };
        return this.openRestoreConfirmationDialog(callback);
    }

    // new workspace

    onClickDocumentCreateWorkspace(){
        this.actionService.doAction("xb_document_base.document_workspace_action_view_create_edit", {
            additionalContext: {
                default_parent_id: this.env.searchModel.getSelectedFolderId() || this.env.searchModel.getFolders()[1].id,
                // default_workspace_id: this.env.searchModel.getSelectedFolderId() || this.env.searchModel.getFolders()[1].id,
            },
            fullscreen: this.env.isSmall,
            onClose: async () => {
                await this.model.root.load();
                await this.env.searchModel._reloadSearchModelWorkspace();
                this.model.useSampleModel = this.model.root.records.length === 0;
                // this.model.notify();
            },
        });
    }

    // create from template

    onClickDocumentCreateFromTemplate(){
        this.actionService.doAction("xb_document_base.action_document_create_from_template_wizard_view", {
            additionalContext: {
                default_workspace_id: this.env.searchModel.getSelectedFolderId() || this.env.searchModel.getFolders()[1].id,
                // default_workspace_id: this.env.searchModel.getSelectedFolderId() || this.env.searchModel.getFolders()[1].id,
            },
            fullscreen: this.env.isSmall,
            onClose: async () => {
                await this.model.root.load();
                await this.env.searchModel._reloadSearchModelWorkspace();
            },
        });

    }

    hasShareDocuments(){
        return true
    }
}

DocumentKanbanController.components = {
    ...KanbanController.components,
    SearchBar: DocumentKanbanSearchBar,
}
DocumentKanbanController.template = "xb_document_base.DocumentKanbanView"
