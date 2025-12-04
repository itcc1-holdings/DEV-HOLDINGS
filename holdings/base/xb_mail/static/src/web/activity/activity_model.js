/* @odoo-module */

import { patch } from "@web/core/utils/patch";
import { ActivityModel } from "@mail/views/web/activity/activity_model";
import {
    parseDateTime
} from "@web/core/l10n/dates";

patch(ActivityModel.prototype, {
    async fetchActivityData(params) {
        await super.fetchActivityData(params);
        for(const act_type of this.activityData.activity_types) {
            act_type.create_date = parseDateTime(act_type.create_date);
        }
    },
});