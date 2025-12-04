# -*- encoding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, tools, _


class ProjectProject(models.Model):
    _inherit = 'project.project'

    members = fields.Many2many('res.users', 'project_members', 'project_id', 'user_id', 'Extra Members',
                               help="""Project's members are users who can have an access to the tasks related to this project.""", tracking=True)

    def _message_auto_subscribe_followers(self, updated_values, default_subtype_ids):
        new_subscriptions = super(ProjectProject, self)._message_auto_subscribe_followers(
            updated_values, default_subtype_ids)
        if self.members:
            fnames = []
            for name, field in self._fields.items():
                if name == 'members' and updated_values.get(name) and getattr(field, 'tracking', False) or getattr(field, 'track_visibility', False):
                    if field.comodel_name == 'res.users':
                        fnames.append(name)

            for fname in fnames:
                field_value = updated_values[fname]
                if field_value and fname == "members":
                    new_pids = self.env['res.partner'].sudo().search([
                        ('user_ids', 'in', [i[1] for i in field_value]),
                        ('active', '=', True)
                    ]).ids
                    for new_pid in new_pids:
                        new_subscriptions.append(
                            (new_pid, default_subtype_ids, 'xb_project.message_add_member_project' if new_pid != self.env.user.partner_id.id else False))

        return new_subscriptions

    def show_action_tasks(self):
        self.ensure_one()
        action = self.env.ref(
            'project.act_project_project_2_project_task_all').read()[0]
        if self.label_tasks:
            label = self.label_tasks + ' of ' + self.name
        else:
            label = self.name
        action['name'] = _(label)
        action['display_name'] = _(label)
        action['domain'] = "[('project_id', '=', active_id)]"
        return action


class ProjectTask(models.Model):
    _inherit = "project.task"

    creator_id = fields.Many2one('res.partner', 'Created by', tracking=True)
    members = fields.Many2many('res.users', compute="_compute_members", compute_sudo=True)
    # domain for field `user_ids`, add on view
    user_ids_domain = fields.Json(compute='_compute_user_ids_domain')
    date_deadline = fields.Datetime('Deadline', required=True)
    date_finished = fields.Datetime('Done Date')
    code = fields.Char('Code', tracking=True)
    supporter_ids = fields.Many2many('res.partner', 'task_supporter', 'task_id',
                                     'partner_id', string="Supporters", tracking=True)
    privacy_visibility = fields.Selection(related="project_id.privacy_visibility", string='Privacy')

    active = fields.Boolean(tracking=True)

    @api.depends_context('uid')
    @api.depends('members')
    def _compute_user_ids_domain(self):
        for rec in self:
            domain = [('id', 'in', self.members.ids)] if self.members else [('share', '=', False), ('active', '=', True)]
            rec.user_ids_domain = domain

    @api.depends('project_id.members')
    def _compute_members(self):
        for record in self:
            if record.project_id and record.project_id.members:
                record.members = [(6, 0, record.project_id.members.ids)]
            else:
                record.members = [(6, 0, [])]

    def _track_template(self, tracking):
        res = super()._track_template(tracking)
        test_task = self[0]
        if 'active' in tracking and test_task.stage_id.mail_template_id:
            res['active'] = (test_task.stage_id.mail_template_id, {
                'auto_delete_keep_log': True,
                'subtype_id': self.env['ir.model.data']._xmlid_to_res_id('mail.mt_note'),
                'email_layout_xmlid': 'mail.mail_notification_light'
            })
        return res

    def _message_auto_subscribe_followers(self, updated_values, default_subtype_ids):
        new_subscriptions = super(ProjectTask, self)._message_auto_subscribe_followers(
            updated_values, default_subtype_ids)
        fnames = []
        if 'supporter_ids' in updated_values:
            updating_supporters = self._fields['supporter_ids'].convert_to_cache(updated_values.get('supporter_ids', []), self.env['project.task'], validate=False)
            for new_pid in self.env['res.partner'].browse(updating_supporters).ids:
                new_subscriptions.append(
                    (new_pid, default_subtype_ids, 'xb_project.message_user_supports' if new_pid != self.env.user.partner_id.id else False))
        if updated_values.get("creator_id"):
            new_subscriptions.append(
                (updated_values['creator_id'], default_subtype_ids, 'xb_project.message_user_create' if updated_values['creator_id'] != self.env.user.partner_id.id else False))
        return new_subscriptions

    def update_date_end(self, stage_id):
        # Override this hard know logic
        # project_task_type = self.env['project.task.type'].browse(stage_id)
        # if project_task_type.fold:
        #     return {'date_end': fields.Datetime.now()}
        # return {'date_end': False}
        return {}

    def action_subtask(self):
        action = self.env.ref('project.project_task_action_sub_task').read()[0]
        ctx = self.env.context.copy()
        ctx.update({
            'default_parent_id': self.id,
            'default_project_id': self.env.context.get('project_id', self.project_id.id),
            'default_name': self.env.context.get('name', self.name) + ':',
            'default_partner_id': self.env.context.get('partner_id', self.partner_id.id),
            'search_default_project_id': self.env.context.get('project_id', self.project_id.id),
        })
        action['context'] = ctx
        action['domain'] = [('parent_id', '=', self.id)]
        return action


class ProjectTaskType(models.Model):
    _inherit = 'project.task.type'

    is_closed = fields.Boolean(
        'Is a close stage', help="Tasks in this stage are considered as closed.")
