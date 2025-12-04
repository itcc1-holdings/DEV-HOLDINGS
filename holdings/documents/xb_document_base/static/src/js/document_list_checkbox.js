/** @odoo-module */

import { CheckBox } from "@web/core/checkbox/checkbox";
import DocumentEntity from "./document_entity";
const { onMounted } = owl;

export class DocumentListCheckbox extends CheckBox {
    /**@override */
    setup() {
        super.setup();
        onMounted(() => {
            if (this.props.record && DocumentEntity.isDocInSessionStorage(this.props.record.resId)) {
                this.props.record.defaultContext = {first_load : true};
                this.rootRef.el.click();
            }
        });
    }
}

DocumentListCheckbox.props = {
    ...CheckBox.props,
    record: {
        type: Object,
        optional: true,
    },
};
