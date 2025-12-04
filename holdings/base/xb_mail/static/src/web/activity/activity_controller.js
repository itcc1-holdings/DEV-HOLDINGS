/* @odoo-module */

import { ActivityController } from "@mail/views/web/activity/activity_controller";
import { patch } from "@web/core/utils/patch";


patch(ActivityController.prototype, {
    get rendererProps() {
        const props = super.rendererProps;
        props.showColumnsHasActivities = Boolean(this.props.context?.show_columns_has_activities ?? false);
        return props;
    },
})
