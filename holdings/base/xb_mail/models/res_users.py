from odoo import modules, api, _
from odoo.addons.mail.models.res_users import Users as MailUsers
from collections import defaultdict
from ast import literal_eval


@api.model
def systray_get_activities(self):
    """
    Override to allow custom groups in the systray

    Example:
        from odoo import models, api, _

        class AccountMove(models.Model):
            _inherit = 'account.move'

            def _systray_activity_groups(self):
                if self.move_type == 'out_invoice':
                    return self.env.ref('account.action_account_move_out_invoice_tree')
                if self.move_type == 'in_invoice':
                    return self.env.ref('account.action_account_move_in_invoice_tree')
                return False

    """
    get_param = self.env['ir.config_parameter'].sudo().get_param
    search_limit = int(get_param('mail.activity.systray.limit', 1000))
    include_planned_in_all = literal_eval(get_param('mail.activity.systray.include_planned_in_all', 'False'))
    activities = self.env["mail.activity"].search(
        [("user_id", "=", self.env.uid)], order='id desc', limit=search_limit)
    activities_by_record_by_model_name = defaultdict(lambda: defaultdict(lambda: self.env["mail.activity"]))
    for activity in activities:
        record = self.env[activity.res_model].browse(activity.res_id)
        activities_by_record_by_model_name[activity.res_model][record] += activity


    # Group activities by model and action
    activities_by_group = defaultdict(lambda: self.env["mail.activity"])
    for model_name, activities_by_record in activities_by_record_by_model_name.items():
        Model = self.env[model_name]
        if Model.check_access_rights('read', raise_exception=False):
            res_ids = [r.id for r in activities_by_record]
            allowed_records = Model.browse(res_ids)._filter_access_rules('read')
        else:
            allowed_records = Model

        for record, activities in activities_by_record.items():
            if record not in allowed_records:
                activities_by_group[('mail.activity', False)] += activities
            else:
                action_id = False
                if hasattr(record, '_systray_activity_action'):
                    action_id = record._systray_activity_action()
                activities_by_group[(model_name, int(action_id) or False)] += activities

    model_ids = [self.env["ir.model"]._get_id(name) for (name, _g) in activities_by_group]
    action_ids = [action_id for (_model_name, action_id) in activities_by_group if action_id]

    user_activities = {}
    for group_key, activities in activities_by_group.items():

        (model_name, action_id) = group_key
        Model = self.env[model_name]
        module = Model._original_module
        icon = module and modules.module.get_module_icon(module)
        model = self.env["ir.model"]._get(model_name).with_prefetch(model_ids)
        action = self.env['ir.actions.act_window'].browse(action_id).with_prefetch(action_ids)
        name = action.name if action else model.name

        user_activities[group_key] = {
            "id": model.id,
            "name": name,
            "model": model_name,
            "type": "activity",
            "icon": icon,
            "total_count": 0,
            "today_count": 0,
            "overdue_count": 0,
            "planned_count": 0,
            "view_type": getattr(Model, '_systray_view', 'list'),
            'include_planned_in_all': include_planned_in_all,
        }
        if model_name == 'mail.activity':
            user_activities[group_key]['name'] = _("Other activities")
            user_activities[group_key]['activity_ids'] = activities.ids
        if action_id:
            user_activities[group_key]['action_id'] = action_id
            # View only activities with the action
            # also view new activities created after the action is opened
            user_activities[group_key]['domain'] = [
                '|',
                ('activity_ids', 'in', activities.ids),
                ('activity_ids.res_action_id', '=', action_id)
            ]
        for activity in activities:
            user_activities[group_key]["%s_count" % activity.state] += 1
            if activity.state in ("today", "overdue") or (include_planned_in_all and activity.state == "planned"):
                user_activities[group_key]["total_count"] += 1
    return list(user_activities.values())

MailUsers.systray_get_activities = systray_get_activities