/** @odoo-module **/

import { SearchPanel } from "@web/search/search_panel/search_panel";
import { useBus } from "@web/core/utils/hooks";


export class DocumentSearchPanel extends SearchPanel {
    setup() {
        super.setup();
        useBus(this.env.searchModel, "workspace_update", async () => {
            await this.env.searchModel.sectionsPromise;
            this.expandDefaultValue();
        });
    }
}