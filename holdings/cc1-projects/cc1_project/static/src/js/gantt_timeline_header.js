odoo.define('cc1_project.TimeLineHeader', function (require) {
"use strict";

var GanttTimeLineHeader = require('web_gantt_native.TimeLineHeader');

GanttTimeLineHeader.include({
    start: function(){

        var self = this;
        this._super.apply(this, arguments);
        var el = self.$el;

        if (this.timeType == 'month_week') {
            var idx = 0;
            _.each(this.first_scale, function(range_date , rdate){
                _.each(range_date, function(week, index){
                    var week_string =  moment(week).format("W");
                    if (self.TODAY.format("W") == week_string){
                        let div_cell = el.find('.timeline-gantt-scale-secondary .task-gantt-bottom-column:eq('+ ((idx * (range_date.length)) + index) +')');
                        div_cell.addClass('task-gantt-today-column');
                    }
                });
                idx += 1;
            });
        }

        if (this.timeType == 'quarter') {
            var idx = 0;
            _.each(this.first_scale, function(range_date , rdate){
                _.each(range_date, function(quarter, index){
                    var quarter_string =  moment(quarter).format("Q");
                    if (self.TODAY.format("Q") == quarter_string){
                        let div_cell = el.find('.timeline-gantt-scale-secondary .task-gantt-bottom-column:eq('+ ((idx * (range_date.length)) + index) +')');
                        div_cell.addClass('task-gantt-today-column');
                    }
                });
                idx += 1;
            });
        }

        if (this.timeType == 'year_month') {
            var idx = 0;
            _.each(this.first_scale, function(range_date , rdate){
                _.each(range_date, function(year, index){
                    var year_string = moment(year).format("MMM");
                    if (self.TODAY.format("MMM") == year_string){
                        let div_cell = el.find('.timeline-gantt-scale-secondary .task-gantt-bottom-column:eq('+ ((idx * (range_date.length)) + index) +')');
                        div_cell.addClass('task-gantt-today-column');
                    }
                });
                idx += 1;
            });
        }
    }

});

return GanttTimeLineHeader;

});