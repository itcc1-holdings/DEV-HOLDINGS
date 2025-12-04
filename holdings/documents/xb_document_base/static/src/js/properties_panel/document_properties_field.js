/** @odoo-module **/

import { PropertiesField } from '@web/views/fields/properties/properties_field';

export class DocumentPropertiesField extends PropertiesField {
    async _checkDefinitionAccess() {
        const result = await super._checkDefinitionAccess();
        if (!this.props.record.data.is_illusion_folder) {
            this.state.canChangeDefinition = false;
        }
        return result;
    }
}

