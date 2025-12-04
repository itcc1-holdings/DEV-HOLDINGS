/** @odoo-module */

import { ActivityRenderer } from "@mail/views/web/activity/activity_renderer";
import { useEffect, useState } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";
import { patch } from "@web/core/utils/patch";

const { DateTime } = luxon;

patch(ActivityRenderer.prototype, {
    setup() {
        this.showColumns = useState({
            hasActivities: this.props.showColumnsHasActivities ?? false,
        });
        super.setup();
        useEffect((visibleTypes) => {
            if (!this.showColumns.hasActivities) {
                return;
            }
            const activeColumns = this.storageActiveColumns;
            for(const typeId in activeColumns) {
                activeColumns[typeId] = visibleTypes.includes(typeId);
            }
        }, () => [this.visibleActivityTypes]);
    },
    get visibleActivityTypes() {
        if (this.showColumns.hasActivities) {
            const hasActivitiesTypes = new Set(Object.values(this.props.groupedActivities).flatMap(Object.keys));
            return this.props.activityTypes
                .filter(type => hasActivitiesTypes.has(type.id.toString()))
                .map(type => type.id.toString());
        }
        return this.props.activityTypes.map(type => type.id.toString());
    },
    toggleShowColumnsHasActivities() {
        this.showColumns.hasActivities = !this.showColumns.hasActivities;
        const storageActiveColumnsList = browser.localStorage.getItem(this.storageKey)?.split(",");
        const visibleTypes = this.visibleActivityTypes;
        for(const typeId in this.storageActiveColumns) {
            if (this.showColumns.hasActivities) {
                this.storageActiveColumns[typeId] = visibleTypes.includes(typeId);
            } else {
                if (storageActiveColumnsList) {
                    this.storageActiveColumns[typeId] = storageActiveColumnsList.includes(typeId);
                } else {
                    this.storageActiveColumns[typeId] = true;
                }
            }
        }
    },
    setupStorageActiveColumns() {
        super.setupStorageActiveColumns();
        const storageKey = this.storageKey.join(",");
        const lastChanged = browser.localStorage.getItem(`${storageKey}_last_changed`);
        const lastChangedDate = lastChanged ? DateTime.fromISO(lastChanged) : DateTime.now();
        let fixLastChange = false;
        for(const typeId in this.storageActiveColumns) {
            const actType = this.props.activityTypes.find(type => type.id.toString() === typeId);
            if (actType.create_date > lastChangedDate) {
                this.storageActiveColumns[typeId] = true;
                fixLastChange = true;
            }
        }
        if (fixLastChange) {
            browser.localStorage.setItem(
                storageKey,
                Object.keys(this.storageActiveColumns).filter(
                    (activityType) => this.storageActiveColumns[activityType]
                )
            );
            browser.localStorage.setItem(`${storageKey}_last_changed`, new Date().toISOString());
        }
        if (this.showColumns.hasActivities) {
            const visibleTypes = this.visibleActivityTypes;
            for(const typeId in this.storageActiveColumns) {
                this.storageActiveColumns[typeId] = visibleTypes.includes(typeId);
            }
        }
    },
    toggleDisplayColumn(typeId) {
        this.showColumns.hasActivities = false;
        super.toggleDisplayColumn(typeId);
        const storageKey = this.storageKey.join(",");
        if (Object.values(this.storageActiveColumns).every(value => value)) {
            browser.localStorage.removeItem(storageKey);
            browser.localStorage.removeItem(`${storageKey}_last_changed`);
        } else {
            browser.localStorage.setItem(`${storageKey}_last_changed`, new Date().toISOString());
        }
    }
});
ActivityRenderer.props.showColumnsHasActivities = {type: Boolean, optional: true};

