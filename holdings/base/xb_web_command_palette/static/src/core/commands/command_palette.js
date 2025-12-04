/** @odoo-module */

import { CommandPalette } from "@web/core/commands/command_palette";
import { patch } from "@web/core/utils/patch";

patch(CommandPalette.prototype, {
    async setCommandPaletteConfig(config) {
        this.commandStateByNamespace = config.commandStateByNamespace || {};
        return super.setCommandPaletteConfig(config);
    },
    async setCommands(namespace, options = {}) {
        const commandState = this.commandStateByNamespace[namespace] || {};
        if (commandState) {
            const state = {
                ...commandState,
                ...options
            }
            Object.assign(options, state);
        }
        return super.setCommands(namespace, options);
    }
});
