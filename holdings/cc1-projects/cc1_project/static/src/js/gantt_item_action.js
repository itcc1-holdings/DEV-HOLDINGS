odoo.define('cc1_project.ItemAction', function (require) {
"use strict";

var GanttListAction = require('web_gantt_native.ItemAction');

var core = require('web.core');
var session = require('web.session');

var _t = core._t;

GanttListAction.include({



    start: function() {

        var self = this;
        var $zTree = this.$zTree;

        var nodes = $zTree.getNodes();

         _.each(nodes, function (node) {

             var childNodes = $zTree.transformToArray(node);

             _.each(childNodes, function (child) {

                var item_action = $('<div class="item-action"/>');


                var id = child["zt_id"];

                if (id !== undefined) {
                    item_action.prop('id', "item-action-" + id + "");
                    item_action.attr('data-id', id);
                }


                item_action.append('<span class="action-focus"><i class="fa fa-crosshairs fa-1x"></i></span>');

                if (child.id){
                    let $icon_checklist = $('<span>', {class: 'action-checklist'}).append('<i class="fa fa-check-square-o fa-1x"></i>')
                    if (child.qty_total){
                        if (child.qty_done == child.qty_total){
                            item_action.append($icon_checklist.addClass('done'));
                        } else {
                            item_action.append($icon_checklist);
                        }
                    } else {
                        item_action.append($icon_checklist.addClass('zero'));
                    }
                    
                    $icon_checklist.click(function(ev){
                        self._rpc({
                            model: 'ir.model.data',
                            method: 'get_object_reference',
                            args: ['xb_project_checklist', 'view_project_task_form_only_checklist'],
                            kwargs: {context: session.user_context},
                        }).then(function(data){
                            self.do_action({
                                name: _t('Checklist: ' + child.value_name),
                                res_model: 'project.task',
                                res_id: child.id,
                                views: [[data[1] || false, 'form']],
                                type: 'ir.actions.act_window',
                                target: 'new'
                            }, {
                                on_close: function () {
                                    self.trigger_up('gantt_refresh_after_change');
                                },
                            });
                        })
                    
                    })
                }
                
                if(child.count_project_issues){

                    let $icon_issue = $('<span>', {class: 'action-issue'}).append('<i class="fa fa-exclamation-triangle fa-1x"></i>')
                    if (child.count_done_issues == child.count_project_issues){
                        item_action.append($icon_issue.addClass('done'));
                    } else {
                        item_action.append($icon_issue);
                    }
                    $icon_issue.click(function(ev){
                        self.do_action({
                            name: _t('Issues: ' + child.value_name),
                            res_model: 'project.issue',
                            domain: [['id', 'in', child.issue_ids]],
                            views: [[false, 'list'], [false, 'form']],
                            type: 'ir.actions.act_window',
                            context: {'create': false},
                            target: 'new'
                        });
                    })

                }

                if (child["plan_action"]) {
                    item_action.append('<span class="action-plan"><i class="fa fa-exclamation"></i></span>');
                }

                var fold = child["fold"];
                if (fold) {
                    item_action.css({'display': 'none'});
                }

                self.$el.append(item_action);

             });

         });

    },

});

});