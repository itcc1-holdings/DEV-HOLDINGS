/* @odoo-module */

import { Component } from "@odoo/owl";

export class BryntumGanttRenderer extends Component {
  static components = {};
  static props = {
    id: { type: String, optional: true },
  };
  static template = "bryntum_gantt.BryntumGanttRenderer";
  setup() {
    console.log("Bypassing Setup in renderer with noop override");
  }
}

BryntumGanttRenderer.template = "bryntum_gantt.Renderer";
