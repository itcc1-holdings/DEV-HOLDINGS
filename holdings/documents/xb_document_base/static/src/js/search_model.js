/** @odoo-module */

import { SearchModel } from "@web/search/search_model";
import { session } from "@web/session";
import { _t } from "@web/core/l10n/translation";
import { browser } from "@web/core/browser/browser";
import { parseHash } from "@web/core/browser/router_service";
import { useSetupAction } from "@web/webclient/actions/action_hook";

// Helpers
const isFolderCategory = (s) => s.type === "category" && s.fieldName === "workspace_id";
const isTagFilter = (s) => s.type === "filter" && s.fieldName === "tag_ids";

const mergeArraysByKey = (...arrays) => {
    const mergedMap = new Map();

    // Process each array, later arrays will override earlier ones
    for (const array of arrays) {
        if (!Array.isArray(array)) continue;

        for (const item of array) {
            if (item && typeof item === 'object' && 'id' in item) {
                mergedMap.set(item.id, item);
            }
        }
    }

    return Array.from(mergedMap.values());
};

export class DocumentSearchModel extends SearchModel {
    /**@override */
    setup(services) {
        super.setup(...arguments);
        this.active_workspace = session.document_workspace_root_id;
        this.workspaceHistory = [];
        this.categoryTreeCached = {};
        useSetupAction({
            beforeLeave: () => {
                this._updateRouteState({ workspace_id: undefined }, false);
            },
        });
    }

    /**@override */
    toggleCategoryValue(sectionId, valueId) {
        super.toggleCategoryValue(sectionId, valueId);
        this.workspaceHistory.push(this.active_workspace);
        this.active_workspace = valueId;
        const { fieldName } = this.sections.get(sectionId);
        if (fieldName === "workspace_id") {
            this._updateRouteState({ workspace_id: valueId}, true);
        }
        sessionStorage.setItem("session_storage_doc", JSON.stringify([]));
        this.env.bus.trigger("DOCUMENT_ACTION_MANAGER:UPDATE-SIDEBAR", {
            webRecord: null,
        });
    }

    backToPreviousWorkspace(){
        const workspaceId = this.workspaceHistory.pop();
        if (workspaceId !== undefined){
            this.toggleWorkspaceCategoryValue(workspaceId);
            // pop the workspace was just added to history in above line.
            this.workspaceHistory.pop();
        }
    }

    toggleWorkspaceCategoryValue(workspaceId) {
        const folderSection = this.getSections(isFolderCategory)[0];
        this.toggleCategoryValue(folderSection.id, workspaceId);
        this.trigger("workspace_update");
    }

    storeWorkspaceSearchPanelState() {
        localStorage.setItem("storedSearchPanelTreeCategories", JSON.stringify(this.categoryTreeCached));
    }

    getStoredWorkspaceSearchPanelState() {
        const storedSearchPanelTreeCategories = localStorage.getItem("storedSearchPanelTreeCategories") || "{}";
        localStorage.removeItem("storedSearchPanelTreeCategories");
        return JSON.parse(storedSearchPanelTreeCategories);
    }

    _getDomain(params = {}) {
        let activeTrash = false;
        for (const category of this.categories) {
            const field = this.searchViewFields[category.fieldName];
            if (category.activeValueId == session.document_workspace_trash_id && field.type === "many2one" && category.fieldName == 'workspace_id'){
                activeTrash = true;
                break;
            }
        }
        if (activeTrash){
            params.withGlobal = false
        }
        return super._getDomain(params);
    }

    _getCategoryModelDomain(category) {
        if (category.fieldName == 'workspace_id') {
            const fetchId = category.activeValueId || false;
            return ['|', ['parent_id', '=', fetchId], ['parent_id.parent_id', '=', fetchId]];
        }
        return [];
    }

    _updateRouteState(state, lock) {
        this.env.services.router.pushState(state, { lock: lock });
    }

    _syncWithCategoryTreeCached(category, result) {
        if (category.fieldName != 'workspace_id') {
            return;
        }
        const storedSearchPanelTreeCategories = this.getStoredWorkspaceSearchPanelState()[category.id] || [];
        const cachedCategoryTreeValues = this.categoryTreeCached[category.id] || [];

        // merge to final result
        result.values = mergeArraysByKey(
            storedSearchPanelTreeCategories,
            cachedCategoryTreeValues,
            result.values
        );

        this.categoryTreeCached[category.id] = result.values;
    }

    // override to fetch categories with comodel_domain
    async _fetchCategories(categories) {
        const filterDomain = this._getFilterDomain();
        const searchDomain = this.searchDomain;
        await Promise.all(
            categories.map(async (category) => {
                const result = await this.orm.call(
                    this.resModel,
                    "search_panel_select_range",
                    [category.fieldName],
                    {
                        category_domain: this._getCategoryDomain(category.id),
                        comodel_domain: this._getCategoryModelDomain(category),
                        context: this.globalContext,
                        enable_counters: category.enableCounters,
                        expand: category.expand,
                        filter_domain: filterDomain,
                        hierarchize: category.hierarchize,
                        limit: category.limit,
                        search_domain: searchDomain,
                    }
                );
                this._syncWithCategoryTreeCached(category, result);
                this._createCategoryTree(category.id, result);
            })
        );
    }

    async load(config) {
        await super.load(...arguments);

        const urlHash = parseHash(browser.location.hash);
        let folderId = urlHash.workspace_id || this.context.base_active_workspace_id || this.getSelectedFolderId();

        if (folderId) {
            const folderSection = this.getSections(isFolderCategory)[0];
            if (folderSection) {
                if (!folderSection.values.has(folderId)) {
                    folderId = false;
                }
                this.toggleCategoryValue(folderSection.id, folderId);
            }
        }
    }

    _getCategoryDomain(excludedCategoryId) {
        const domain = [];
        for (const category of this.categories) {
            if (category.id === excludedCategoryId || !category.activeValueId) {
                continue;
            }
            const field = this.searchViewFields[category.fieldName];
            const operator = field.type === "many2one" && (category.parentField && category.fieldName != 'workspace_id')  ? "child_of" : "=";
            if (category.activeValueId == session.document_workspace_trash_id && field.type === "many2one" && category.fieldName == 'workspace_id'){
                domain.push(['active', '=', false]);
            }
            domain.push([category.fieldName, operator, category.activeValueId]);
        }
        return domain;
    }

    async _fetchSections(categoriesToLoad, filtersToLoad) {
        for (let index = 0; index < categoriesToLoad.length; index++) {
            const category = categoriesToLoad[index];
            // default category to our root workspace
            if (category.fieldName == "workspace_id" && this.context.document_searchpanel_workspace_id) {
                category.activeValueId = this.context.document_searchpanel_workspace_id;
                category.values.delete(false);
            }
        }
        await super._fetchSections(categoriesToLoad, filtersToLoad);
    }

    _ensureCategoryValue(category, valueIds) {
        if (category.fieldName == "workspace_id" && this.context.document_searchpanel_workspace_id) {
            // remove `false` in rootIds
            category.rootIds.splice(0, 1);
        }
        super._ensureCategoryValue(category, valueIds);
    }

    _shouldWaitForData(searchDomainChanged) {
        return true;
    }

    async _reloadSearchModelWorkspace() {
        // const searchModel = this.env.searchModel;
        // By default the category is not reloaded.
        await this._fetchSections(
            this.getSections(
                (s) => s.type === "category" && s.fieldName === "workspace_id"
            ),
            []
        );
        await this._notify();
        this.trigger("update");
    }

    /**
     * Returns the id of the current selected folder, if any, false
     * otherwise.
     * @returns {number | false}
     */
    getSelectedFolderId() {
        const sections = this.getSections(isFolderCategory)
        if (!sections.length) {
            return -1;
        }
        const { activeValueId } = sections[0];
        return activeValueId;
    }

    isActiveWritableFolder() {
        const selectedFolder = this.getSelectedFolder()
        return selectedFolder && selectedFolder.can_write || false;
    }

    /**
     * Returns the current selected folder, if any, false otherwise.
     * @returns {Object | false}
     */
    getSelectedFolder() {
        const sections = this.getSections(isFolderCategory)
        if (!sections.length) {
            return false;
        }
        const folderSection = sections[0];
        const folder = folderSection && folderSection.values.get(folderSection.activeValueId);
        return folder || false;
    }

    getFolders() {
        const sections = this.getSections(isFolderCategory)
        if (!sections.length) {
            return []
        }
        const { values } = sections[0];
        return [...values.values()];
    }
}
