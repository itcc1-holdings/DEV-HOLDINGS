/** @odoo-module */

import { ListController } from "@web/views/list/list_controller";
const { useState, useRef } = owl;
import { useBus, useService } from "@web/core/utils/hooks";
import { DocumentViewControllerMixin } from "./document_view_controller_mixin";

export class DocumentListController extends DocumentViewControllerMixin(ListController) {
    setup() {
        super.setup();
        this.uploadFileInputRef = useRef("uploadFileInput");
        this.notification = useService("notification");

        useBus(this.env.bus, "DOCUMENT_ACTION_MANAGER:UPDATE_DOCUMENT", async (ev) => {
            await this.model.root.load();
            this.model.update_from_side_bar = true
            this.model.notify();
        });
        this.state = useState({
            is_add_document: !!this.env.searchModel.active_workspace && this.env.searchModel.isActiveWritableFolder(),
        });
        useBus(this.env.searchModel, "update", () => {
            this.state.is_add_document = !!this.env.searchModel.active_workspace && this.env.searchModel.isActiveWritableFolder();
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

}
