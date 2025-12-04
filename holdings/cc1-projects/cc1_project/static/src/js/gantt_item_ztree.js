odoo.define('cc1_project.ItemzTree', function (require) {
    "use strict";

    var core = require('web.core');
    var _t = core._t;
    var _lt = core._lt;
    var session = require('web.session');
    var dialogs = require('web.view_dialogs');
    var ItemzTree = require('web_gantt_native.ItemzTree');

    ItemzTree.include({


        start: function () {
            var self = this;
            this._super.apply(this, arguments);
            if (self.$zTree){
                var nodes = self.$zTree.getNodes();
                _.each(nodes, function (node) {
                    var childNodes = self.$zTree.transformToArray(node);
                    _.each(childNodes, function (child) {
                        if (!child["is_group"] && child.assign_to && child.assign_to[0] == session.uid){
                            var aObj = self.$el.find("#" + child.tId + "_span");
                            aObj.css('color', '#287cbf');
                        }
                    })
                });
            }
        },

        open_record: function (event, options) {
            var self = this;
            var res_id = false;
            var res_model = false;
            var res_open = false;
            var start_date = false;
            var readonly = false;
            var buttons = [
                {
                    text: _lt("Save"),
                    classes: 'btn-primary',
                    close: true,
                    click:  function () {
                        this._save().then(
                            self.trigger_up('gantt_refresh_after_change' )
                        );
                    }
                },

                {
                    text: _t("Open in Form View"),
                    classes: 'btn-primary',
                    close: true,
                    click: function() {
                        this.trigger_up('open_record', {res_id: this.res_id, mode: "readonly", model : this.res_model});
                    }},
                {
                    text: _lt("Delete"),
                    classes: 'btn-default',
                    close: true,
                    click: function () {
                        self._rpc({
                                model: this.res_model,
                                method: 'unlink',
                                args: [this.res_id],
                            })
                            .then(function(ev) {
                                self.trigger_up('gantt_refresh_after_change',ev );
                        });
                }},
                {
                    text: _lt("Close"),
                    classes: 'btn-default',
                    close: true,
                    click: function (){
                        self.trigger_up('gantt_refresh_after_change')
                }}
            ];
            
            if (event.data.is_group && event.data.group_field == 'project_id') {
                res_id = event.data.group_id;
                res_model = 'project.project';
                res_open = true;
                readonly = false;
                buttons.splice(1, 1)
            }

            if ( event.data.is_group == false && event.data.id ) {
                res_id = event.data.id;
                res_model = this.__parentedParent.state.modelName;
                res_open = true;
            }

            if (res_open) {
                var self = this.__parentedParent;
                var rowdata = '#task-gantt-timeline-row-'+res_id;
                var rowitem = '#task-gantt-item-'+res_id;
                $(rowdata).addClass("task-gantt-timeline-row-hover");
                $(rowitem).addClass("task-gantt-item-hover");
                self.hover_id = res_id;
                self.TimeToLeft = $('.task-gantt-timeline').scrollLeft();
                self.ScrollToTop = $('.task-gantt').scrollTop();

                this.model = res_model;
                self._rpc({
                    model: 'ir.model.data',
                    method: 'get_object_reference',
                    args: ['cc1_project', 'cc1_all_in_one_project_task_form_view'],
                    kwargs: {context: session.user_context},
                }).then(function(data){
                    new dialogs.FormViewDialog(self.__parentedParent, {
                        res_model: res_model,
                        res_id: res_id,
                        view_id: data[1],
                        // context: self.__parentedParent.state.contexts,
                        readonly: readonly,
                        buttons: buttons,
                    }).open();
                })
                
            } else {
                this.__parentedParent.do_warn("Gannt: Open Only - Project or Task # " + event.data.id);
            }
        },
    });
});
