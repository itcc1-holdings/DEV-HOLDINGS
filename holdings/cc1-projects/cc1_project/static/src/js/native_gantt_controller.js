odoo.define('cc1_project.NativeGanttController', function (require) {
    "use strict";

    var NativeGanttController = require('web_gantt_native.NativeGanttController');
    
    NativeGanttController.include({
    
        Zoom1hClick: function() {
            this._super.apply(this, arguments);
            this.ClickToday();
        },
        Zoom2hClick: function() {
            this._super.apply(this, arguments);
            this.ClickToday();
        },
        Zoom4hClick: function() {
            this._super.apply(this, arguments);
            this.ClickToday();
        },
        Zoom8hClick: function() {
            this._super.apply(this, arguments);
            this.ClickToday();
        },
        ZoomDaysClick: function() {
            this._super.apply(this, arguments);
            this.ClickToday();
        },
    });
});