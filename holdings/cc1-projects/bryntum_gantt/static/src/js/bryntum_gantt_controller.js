/** @odoo-module */

import { Component, onWillUnmount, onWillStart, useEffect } from "@odoo/owl";
import { Layout } from "@web/search/layout";
import { loadJS } from "@web/core/assets";
import { standardViewProps } from "@web/views/standard_view_props";
import { useService } from "@web/core/utils/hooks";
import { uuid } from "@web/views/utils";
import { _lt } from "@web/core/l10n/translation";

export class BryntumGanttController extends Component {
  static components = { Layout };
  static props = {
    ...standardViewProps,
    Renderer: Function,
    Model: {
      type: Function,
      optional: true,
    },
  };
  async setup() {
    /*
            Orm : used orm instead of getting data using _rpc method
            controller is loaded first so, vue files are loaded asynchronously first using loadJS method.
        */
    this.domain = 0;
    if (this.props && this.props.domain.length > 0) {
      this.domain = this.props.domain[2][2];
    }

    this.moduleId = `bryntum_gantt-${uuid()}`;

    this.orm = useService("orm");

    onWillStart(async () => {
      var val = await this.get_response_values();
      await this.load_libs(val);
      this.val = val;
    });
    useEffect(
      () => {
        const val = this.val;
        if (this.domain > 0) {
          window.o_gantt.projectID = this.domain;
        } else {
          window.o_gantt.projectID = 0;
        }
        window.o_gantt.moduleID = `#${this.moduleId}`;
        try {
          const week_start = parseInt(val.week_start, 10);
          if (!isNaN(week_start)) {
            window.o_gantt.week_start = week_start;
          }
          window.o_gantt.readOnly = val.bryntum_readonly_project;
          window.o_gantt.saveWbs = val.bryntum_save_wbs;
          window.o_gantt.companyIds = val.companyIds;
          window.o_gantt.lang = val.lang;
          eval("window.o_gantt.config = " + val.bryntum_gantt_config); // eslint-disable-line no-eval
          if (Object.keys(window.o_gantt.config).length === 0){
            window.o_gantt.config = {
              features : {
                  taskMenu : {
                      items : {
                          testTask: {
                              text: _lt('Task Detail'),
                              weight: 100,
                              icon: 'b-fa b-fa-fw b-icon-link',
                              cls: "b-separator",
                              onItem({ taskRecord }) {
                                  let task_id = taskRecord.id.split('_')[1];
                                  const location = `${window.location.origin}/web#id=${task_id}&model=project.task&view_type=form`;
                                  window.open(location, '_blank');
                              }
                          },
                      },
                  }
              },
              columns: [{
                type: "wbs",
                field: 'kpiNote',
                text:  "Nº",
                persist: true,
                id: 'br_column_1_1'
              }, {
                type: "name",
                width: 350,
                id: 'br_column_2'
              }, {
                type: "completeddate",
                id: 'br_column_4_1'
              }, {
                type: "enddate",
                id: 'br_column_4'
              }, {
                type: "resourceassignment",
                text:  "Responsibility (Person)",
                width: 250,
                showAvatars: false,
                id: 'br_column_5',
              }, {
                type: "percentdone",
                field: 'resultNote',
                showCircle: true,
                width: 70,
                id: 'br_column_6'
              }, {
                type: "addnew",
                id: 'br_column_13'
              }]
            }
          }
          window.o_gantt.bryntum_auto_scheduling = val.bryntum_auto_scheduling;
        } catch (err) {
          console.log("Gantt configuration object not valid");
        }
        window.o_gantt.run = true;
      },
      () => [],
    );

    onWillUnmount(() => {
      window.o_gantt.run = false;
    });
  }

  /*
            Getting Values on Initialization from a separate function
        */

  async load_libs(val) {
    console.log("Loading gantt library version " + val.lib_version);
    const r1 = await loadJS(
      "/bryntum_gantt/static/gantt_src/js/app.js?" + val.lib_version,
    );
    const r2 = await loadJS(
      "/bryntum_gantt/static/gantt_src/js/chunk-vendors.js?" + val.lib_version,
    );
    return [r1, r2];
  }

  async get_response_values() {
    const response = await this.orm.call(
      "project.project",
      "get_bryntum_values",
      [],
    );
    return response;
  }
}

/*
    Controller has separate view, so need to create its view with layout component
*/
BryntumGanttController.template = "bryntum_gantt.ControllerView";
