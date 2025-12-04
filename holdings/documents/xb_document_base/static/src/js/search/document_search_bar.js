/**@odoo-module**/

import { SearchBar } from "@web/search/search_bar/search_bar";
const { useRef, useState, onMounted } = owl;

export class DocumentKanbanSearchBar extends SearchBar {
    setup() {
        super.setup();
        onMounted(() => {
            this.inputRef.el.focus();
        });
    }
}