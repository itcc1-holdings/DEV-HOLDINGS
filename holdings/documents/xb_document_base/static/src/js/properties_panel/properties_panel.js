/** @odoo-module **/

import { registry } from '@web/core/registry';
import { standardWidgetProps } from '@web/views/widgets/standard_widget_props';

import { PropertiesField } from '@web/views/fields/properties/properties_field';
import { DocumentPropertiesField } from './document_properties_field';

import { Component, useRef, useState, useExternalListener } from '@odoo/owl';

export class DocumentPropertiesPanel extends Component {
    static template = 'DocumentDataProperties';
    static props = { ...standardWidgetProps };
    static components = { PropertiesField : PropertiesField };

    setup() {
        this.state = useState({
            displayPropertyPanel: false,
        });
        this.properties_field_name = 'document_properties';
        this.root = useRef('root');
    }

    get showNoContentHelper() {
        return this.props.record.data[this.properties_field_name].every((prop) => prop.definition_deleted);
    }

}

export class SidebarDocumentPropertiesPanel extends DocumentPropertiesPanel {
    static components = { PropertiesField : DocumentPropertiesField };
    setup() {
        super.setup();
        this.root = useRef('root');
        this.properties_field_name = this.props.record.data.is_illusion_folder ? 'workspace_properties' : 'document_properties';
        useExternalListener(document, "click", this.onGlobalClick.bind(this));
    }

    onGlobalClick(ev) {
        if (ev.target.closest(".v_document_content") || ev.target.closest(".o_property_field_popover")) {
            return;
        }
        this._onSaveDocumentProperties();
    }

    async _onSaveDocumentProperties() {
        if (await this.props.record.isDirty()) {
            await this.props.record.save();
        }
    }
}

export const documentPropertiesPanel = {
    component: DocumentPropertiesPanel,
    additionalClasses: [
        'col-12',
        'position-relative',
        'p-0',
    ]
};

registry.category('view_widgets').add('document_properties_panel', documentPropertiesPanel);


