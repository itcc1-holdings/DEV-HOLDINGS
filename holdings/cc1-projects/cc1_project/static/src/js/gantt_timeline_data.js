odoo.define('cc1_project.TimeLineData', function (require) {
    "use strict";

    var core = require('web.core');
    var _t = core._t;
    var session = require('web.session');
    var GanttTimeLineData = require('web_gantt_native.TimeLineData');
    
    GanttTimeLineData.include({
        
        BarSave: function(r_id, type){
            var bar_info = this.GetGanttBarPlanPxTime();
            var parent = this.parent;
            var $zTree = parent.widget_ztree.$zTree;
            var match_task_id = $zTree.getNodeByParam('id', r_id);
            var record_parent = this.record.getParentNode();
            var check_change = record_parent.schedule_mode == 'manual' && 
                (record_parent.task_start > bar_info.task_start || record_parent.task_stop < bar_info.task_end ) ? false : true
            if (type === "bar"){
                if (match_task_id) {
                    match_task_id.date_deadline = check_change ? bar_info.task_end : this.record.date_deadline;
                }
    
                $zTree.selectNode(match_task_id);
            }

            this._super.apply(this, arguments);
        },

        done_bar_gen: function (deadline_lag) {
            var done_slider = this._super.apply(this, arguments);
            if (done_slider.length && deadline_lag){
                if (deadline_lag[0] == "-"){
                    done_slider.find('a').text('+' + deadline_lag.substring(1))
                } else {
                    done_slider.find('a').text('-' + deadline_lag.substring(1))
                }
            }
            return done_slider
        },

        deadline_bar_gen: function (get_possition, deadline_lag) {
            var deadline_bar = this._super.apply(this, arguments);
            if (!deadline_lag && this.record.date_deadline) {
                var deadline_left = this.lag_any(moment(), this.record.date_deadline, "-  ", "+ ", true);
                if (deadline_left) {
                    let bar_dl = deadline_bar.find('div.task-gantt-bar-deadline-info');
                    if (bar_dl.length && deadline_left.includes('-')){
                        bar_dl.css({'color': 'red'});
                    }

                    if (deadline_left && deadline_left[0] == "-"){
                        bar_dl.text('+' + deadline_left.substring(1))
                    } else {
                        bar_dl.text('-' + deadline_left.substring(1))
                    }
                }
            }
            return deadline_bar
        },

        lag_any: function (first_date, second_date, lag_pos, lag_neg, left_position) {

            var lag_result = false;
    
            if (first_date && second_date){
    
                var m_diff = moment(first_date).diff(moment(second_date));
                var m_duration = moment.duration(m_diff);
    
                var duration_seconds = parseInt(m_duration.asSeconds());
                let lang = session.user_context && session.user_context.lang && session.user_context.lang.split('_')[0] || 'en'
                lag_result = humanizeDuration(duration_seconds*1000,{ units: "d",  maxDecimalPoints: 2, language: lang});
    
                var pos_neg = lag_pos;
    
                if (duration_seconds < 0){
                    pos_neg = lag_neg
                }
    
                if (left_position){
                    lag_result = pos_neg+lag_result;
                }
                else{
                    lag_result = lag_result+pos_neg;
                }
            }
    
            return lag_result
    
        },
    })

});