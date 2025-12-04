/** @odoo-module **/

import {patch} from "@web/core/utils/patch";
import { SelectCreateDialog } from "@web/views/view_dialogs/select_create_dialog";

patch(SelectCreateDialog.prototype, {
    setup() {
        super.setup(...arguments);
        if(this.props.resModel == 'document.document' && this.props.noCreate && this.props.context.search_allow_control_panel){
            this.baseViewProps = Object.assign(this.baseViewProps, {display: { searchPanel: true }});
        }
    }
});