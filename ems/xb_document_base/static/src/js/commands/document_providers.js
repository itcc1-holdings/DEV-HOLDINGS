/** @odoo-module */

import { _t } from "@web/core/l10n/translation";
import { memoize } from "@web/core/utils/functions";
import { registry } from "@web/core/registry";
import { uuid } from "@web/views/utils";
import { DocumentCommand, DocumentExtraCommand } from "./document_command";

const commandSetupRegistry = registry.category("command_setup");
commandSetupRegistry.add(">", {
    debounceDelay: 500,
    name: _t("documents"),
    emptyMessage: _t("Nothing found"),
    placeholder: _t("Search for a document..."),
});

const commandProviderRegistry = registry.category("command_provider");

function getMatchedDescription(description, searchValue) {
    const pos = description.indexOf(searchValue);
    const start = Math.max(pos - 50, 0);
    const end = Math.min(pos + searchValue.length + ((pos === -1 || !searchValue) ? 100 : 50), description.length);
    return `${pos === 0 ? '' : '...'}${description.slice(start, end)}${end === description.length ? '' : '...'}`;
}

commandProviderRegistry.add("document_fast_search", {
    debounceDelay: 300,
    namespace: ">",
    async provide(env, { searchValue }) {
        let exactMatch = false;
        if (searchValue.startsWith("/")) {
            exactMatch = true;
            searchValue = searchValue.slice(1);
        }

        let domain = [
            '|',
            '&',
            ['active', '=', true],
            ['is_illusion_folder', '=', false],
            '&',
            '&',
            ['active', '=', false],
            ['is_illusion_active', '=', true],
            ['is_illusion_folder', '=', true]
        ];
        if (searchValue) {
            domain = [
                '|',
                ['name', 'ilike', searchValue],
                ['description', 'ilike', searchValue],
            ].concat(domain)
        }

        const records = await env.services.orm.searchRead("document.document", domain, [
            'workspace_id',
            "is_illusion_folder",
            "user_can_read_data",
            "user_can_write",
            "display_name",
            "type",
            "mimetype",
            "description"
        ], {
            order: "is_illusion_folder, name",
            limit: 20,
        });
        const result = records.map((document) => ({
            Component: DocumentCommand,
            async action() {
                env.services.action.doAction('xb_document_base.ir_actions_server_show_document', {
                    additionalContext: {
                        document_ids: [document.id],
                    }
                });
            },
            name: document.display_name,
            props: {
                record: document,
                matchedDescription: document.description ? getMatchedDescription(document.description, searchValue) : null,
            },
        }));
        result.push({
            Component: DocumentExtraCommand,
            action() {
                if (env.services.action.currentController.action.xml_id === "xb_document_base.document_document_action") {
                    env.bus.trigger("DOCUMENT_ACTION_MANAGER:SHOW-SEARCH-BAR");
                } else {
                    env.services.action.doAction("xb_document_base.document_document_action", {
                        additionalContext: {
                            search_mode: 'advanced',
                        },
                        // stackPosition: 'replaceCurrentAction', // NOTE: replaceCurrentAction is good?
                    });
                }
            },
            category: "document_extra",
            name: _t("Advanced Search"),
            props: {
                hotkey: "alt+B",
            },
        });
        return result;
    },
});
