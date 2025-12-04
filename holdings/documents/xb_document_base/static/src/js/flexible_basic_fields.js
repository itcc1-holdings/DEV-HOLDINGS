/**@odoo-module*/
import { registry } from "@web/core/registry";
import { ImageField } from "@web/views/fields/image/image_field";
import { PdfViewerField } from "@web/views/fields/pdf_viewer/pdf_viewer_field";
import { BinaryField } from "@web/views/fields/binary/binary_field";

const { Component } = owl;

class FlexibleBinaryField extends Component {
    setup() {
        super.setup();
        this.BinaryComponent = () => {
            let mimetype = this.props.record.data.mimetype;
            if (mimetype == "application/pdf") {
                return PdfViewerField;
            } else if (/^image\//.test(mimetype)) {
                return ImageField;
            } else {
                return BinaryField;
            }
        };
    }
}

FlexibleBinaryField.template = "xb_document_base.FlexibleBinaryField";
FlexibleBinaryField.components = {
    PdfViewerField,
    ImageField,
    BinaryField,
};

registry.category("fields").add("flexible_binary", {component: FlexibleBinaryField});
