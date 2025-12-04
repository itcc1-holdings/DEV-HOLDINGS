odoo.define(
  "@mail/core/web/activity_menu",
  [
    "@odoo/owl",
    "@mail/utils/common/hooks",
    "@web/core/dropdown/dropdown",
    "@web/core/registry",
    "@web/core/utils/hooks",
    "@web/core/domain",
    "@web/core/network/rpc_service",
    "@web/core/domain",
  ],
  (require) => {
    const { Component, useState } = require("@odoo/owl");

    const { useDiscussSystray } = require("@mail/utils/common/hooks");

    const { Dropdown } = require("@web/core/dropdown/dropdown");
    const { registry } = require("@web/core/registry");
    const { useService } = require("@web/core/utils/hooks");
    const { Domain } = require("@web/core/domain");
    const { RPCError } = require("@web/core/network/rpc_service");

    class ActivityMenu extends Component {
      static components = { Dropdown };
      static props = [];
      static template = "mail.ActivityMenu";

      setup() {
        this.discussSystray = useDiscussSystray();
        this.store = useState(useService("mail.store"));
        this.action = useService("action");
        this.userId = useService("user").userId;
        this.ui = useState(useService("ui"));
        this.fetchSystrayActivities();
      }

      async fetchSystrayActivities() {
        const groups = await this.env.services.orm.call(
          "res.users",
          "systray_get_activities"
        );
        let total = 0;
        for (const group of groups) {
          total += group.total_count || 0;
        }
        this.store.activityCounter = total;
        this.store.activityGroups = groups;
        this.sortActivityGroups();
      }

      /**
       * Sort by model ID ASC but always place the activity group for "mail.activity" model at the end (other activities).
       */
      sortActivityGroups() {
        const getSortId = (activityGroup) =>
          activityGroup.model === "mail.activity"
            ? Number.MAX_VALUE
            : activityGroup.id;
        this.store.activityGroups.sort(
          (g1, g2) => getSortId(g1) - getSortId(g2)
        );
      }

      onBeforeOpen() {
        this.fetchSystrayActivities();
      }

      availableViews(group) {
        if (group.views) {
          return group.views;
        }
        return [
          [false, "kanban"],
          [false, "list"],
          [false, "form"],
          [false, "activity"],
        ];
      }

      openActivityGroup(group, filter = "all") {
        document.body.click(); // hack to close dropdown
        let context = {
          // Necessary because activity_ids of mail.activity.mixin has auto_join
          // So, duplicates are faking the count and "Load more" doesn't show up
          force_search_count: 1,
        };
        if (group.model === "mail.activity") {
          this.action
            .doAction("mail.mail_activity_without_access_action", {
              additionalContext: {
                active_ids: group.activity_ids,
              },
            })
            .catch((error) => {
              if (error instanceof RPCError) {
                this.action.doAction("mail.mail_activity_action", {
                  additionalContext: {
                    active_ids: group.activity_ids,
                  },
                });
              }
            });
          return;
        }

        if (filter === "all") {
          context["search_default_activities_overdue"] = 1;
          context["search_default_activities_today"] = 1;
          if (group.include_planned_in_all) {
            context["search_default_activities_upcoming_all"] = 1;
          }
        } else if (filter === "overdue") {
          context["search_default_activities_overdue"] = 1;
        } else if (filter === "today") {
          context["search_default_activities_today"] = 1;
        } else if (filter === "upcoming_all") {
          context["search_default_activities_upcoming_all"] = 1;
        }

        let domain = [["activity_user_id", "=", this.userId]];
        if (group.domain) {
          domain = Domain.and([domain, group.domain]).toList();
        }

        if (group.action_id) {
          return this.action.loadAction(group.action_id).then((action) => {
            const actionContext = action.context = action.context || {};
            Object.keys(actionContext).forEach((x) => {
              if (x === "group_by" || x.startsWith("search_default_")) {
                  delete actionContext[x];
              }
            });
            actionContext.create = false;
            Object.keys(context).forEach((x) => {
              actionContext[x] = context[x];
            });

            action.domain = Domain.and([domain, action.domain]).toList();
            return this.action.doAction(action, {
              clearBreadcrumbs: true,
              viewType: group.view_type,
            });
          });
        }

        const views = this.availableViews(group);

        this.action.doAction(
          {
            context,
            domain,
            name: group.name,
            res_model: group.model,
            search_view_id: [false],
            type: "ir.actions.act_window",
            views,
          },
          {
            clearBreadcrumbs: true,
            viewType: group.view_type,
          }
        );
      }
    }

    registry
      .category("systray")
      .add("mail.activity_menu", { Component: ActivityMenu }, { sequence: 20 });

    return {
        ActivityMenu,
    };
  }
);
