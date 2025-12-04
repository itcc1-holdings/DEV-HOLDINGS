# -*- coding: utf-8 -*-
import pytz
from pytz import timezone

import odoo.tools
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
from odoo import models, fields, api, Command
from odoo.tools.misc import format_date
from odoo.exceptions import UserError, ValidationError
import dateutil.parser
from ..tools.odoo_utils import is_enterprise
from datetime import datetime, timedelta
from ..tools.date_utils import get_gantt_date
import logging

_logger = logging.getLogger(__name__)

if not is_enterprise():
    class Task(models.Model):
        _inherit = "project.task"

        planned_date_begin = fields.Datetime("Start date", tracking=True)
        planned_date_begin_formatted = fields.Char(compute='_compute_planned_date_begin')
        planned_date_end = fields.Datetime("End date", tracking=True)

        _sql_constraints = [
            ('planned_dates_check', "CHECK ((planned_date_begin <= planned_date_end))",
             "The planned start date must be prior to the planned end date."),
            ('date_finished_check', "CHECK ((planned_date_begin <= date_finished))",
             "The planned start date must be prior to the completed date."),
        ]

        @api.depends('planned_date_begin')
        def _compute_planned_date_begin(self):
            for task in self:
                task.planned_date_begin_formatted = format_date(self.env,
                                                                task.planned_date_begin) if task.planned_date_begin else None
else:
    class Task(models.Model):
        _inherit = "project.task"

        def _get_recurrence_start_date(self):
            return fields.Date.today()


def check_gantt_date(value):
    if isinstance(value, str):
        return dateutil.parser.parse(value, ignoretz=True)
    else:
        return value


class ProjectTask(models.Model):
    _inherit = 'project.task'

    duration = fields.Integer(string="Duration (days)", default=-1)
    duration_unit = fields.Char(string="Duration Unit", default='d')

    percent_done = fields.Integer(string="Done %", default=0, tracking=True)
    parent_index = fields.Integer(string="Parent Index", default=0)

    assigned_ids = fields.Many2many('res.users', relation='assigned_resources', string="Assigned resources")
    assigned_resources = fields.One2many('project.task.assignment',
                                         inverse_name='task',
                                         string='Assignments')
    baselines = fields.One2many('project.task.baseline',
                                inverse_name='task',
                                string='Baselines')

    segments = fields.One2many('project.task.segment',
                               inverse_name='task',
                               string='Segments')

    effort = fields.Integer(string="Effort (hours)", default=0)

    gantt_calendar_flex = fields.Char(string="Gantt Calendar Ids")
    linked_ids = fields.One2many('project.task.linked',
                                 inverse_name='to_id',
                                 string='Linked')
    scheduling_mode = fields.Selection([
        ('Normal', 'Normal'),
        ('FixedDuration', 'Fixed Duration'),
        ('FixedEffort', 'Fixed Effort'),
        ('FixedUnits', 'Fixed Units')
    ], string='Scheduling Mode')
    constraint_type = fields.Selection([
        ('muststarton', 'Must start on'),
        ('mustfinishon', 'Must finish on'),
        ('startnoearlierthan', 'Start no earlier than'),
        ('startnolaterthan', 'Start no later than'),
        ('finishnoearlierthan', 'Finish no earlier than'),
        ('finishnolaterthan', 'Finish no later than')
    ], string='Constraint Type')
    constraint_date = fields.Datetime(string="Constraint Date")
    effort_driven = fields.Boolean(string="Effort Driven", default=False)
    manually_scheduled = fields.Boolean(string="Manually Scheduled", default=False)
    bryntum_rollup = fields.Boolean(string="Rollup", default=False)
    wbs_value = fields.Char(string="WBS Value", tracking=True)
    is_nearly_dateline = fields.Boolean(store=True, compute="_compute_over_date")
    is_over_dateline = fields.Boolean(store=True, compute="_compute_over_date")
    kpi_type = fields.Selection([
        ('Deadline', 'Deadline'),
        ('Quantity', 'Quantity'),
        ('Other', 'Other')
    ], string='KPI Type', tracking=True)
    kpi_description = fields.Char(string='KPI Description', tracking=True)
    result_description = fields.Char(string='Result Description', tracking=True)
    miscellaneous = fields.Selection([
        ('NotStartedYet', 'Not Started Yet'),
        ('InProgress', 'In Progress'),
        ('Completed', 'Completed'),
        ('Early', 'Early'),
        ('OnTime', 'On Time'),
        ('Late', 'Late')
    ], default='NotStartedYet', string='Miscellaneous', tracking=True)
    owner = fields.Char('Owner', tracking=True)
    participant = fields.Char('Participant', tracking=True)
    project_closed = fields.Boolean('Project Closed', readonly=True, tracking=True)
    is_project = fields.Boolean(string="Is Project", default=False, readonly=True)

    def _action_refresh_assigned_resource(self):
        for rec in self:
            if rec.user_ids:
                rec.assigned_resources.unlink()
                rec.assigned_resources = [Command.create({
                    'task': rec.id,
                    'resource': user.id,
                    'resource_base': False,
                    'units': int(100)
                }) for user in rec.user_ids]

    def get_tz(self):
        """
        Get the user's timezone based on the partner's timezone.

        :return: A pytz timezone object representing the user's timezone.
        :rtype: pytz.timezone
        """
        default_tz = pytz.utc
        try:
            user_tz = self.env.user.partner_id.tz
            if isinstance(user_tz, str):
                default_tz = pytz.timezone(user_tz) or pytz.utc
        except Exception as e:
            pass
        return default_tz

    @api.depends('percent_done', 'planned_date_end')
    def _compute_over_date(self):
        """
        Compute if the task is nearly or already over the planned deadline.
        """
        tz = self.get_tz()
        # today = get_gantt_date(fields.Datetime.now(), tz)
        today = fields.Datetime.now()
        for rec in self:
            planned_date = fields.Datetime.from_string(rec.planned_date_end)
            done_percent = rec.percent_done
            is_over_dateline = done_percent < 100 and planned_date and today >= planned_date
            is_nearly_dateline = done_percent < 100 and planned_date and today < planned_date and (today - planned_date).days <= 7
            rec.update({
                'is_nearly_dateline': is_nearly_dateline,
                'is_over_dateline': is_over_dateline
            })

    @api.onchange('date_finished', 'planned_date_end')
    def _onchange_miscellaneous(self):
        if self.date_finished and self.planned_date_end:
            planned_date_end = self.planned_date_end.strftime('%Y-%m-%d')
            date_finished = self.date_finished
            date_finished = date_finished.strftime('%Y-%m-%d')
            if date_finished == planned_date_end:
                self.miscellaneous = 'OnTime'
            elif date_finished < planned_date_end:
                self.miscellaneous = 'Early'
            elif date_finished > planned_date_end:
                self.miscellaneous = 'Late'

    def open_task(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Task',
            'view_mode': 'tree',
            'res_model': 'project.task',
            'domain': [('id', '=', self.id)],
        }

    def unlink(self):
        if self.create_uid == self.env.user:
            return super().unlink()
        elif self.env.user.has_group('project_owner_team.project_owner_team_group_project_see_all') or self.env.user.has_group('project.group_project_manager'):
            return super().unlink()
        else:
            raise UserError("You are not allow to delete task")

    def _unlink_assigned_resources(self):
        """Unlink existing assigned resources."""
        for resource in self.assigned_resources:
            resource.unlink()

    @api.constrains('date_finished', 'planned_date_begin')
    def _check_date_end(self):
        for record in self:
            if record.date_finished and record.planned_date_begin and record.date_finished < record.planned_date_begin:
                raise ValidationError("The start date must be anterior to the complete date.")

    @api.constrains('parent_id')
    def _check_parent_id(self):
        for record in self:
            if not record.parent_id:
                record.is_project = True
                record.kpi_type = 'Deadline'
            else:
                record.is_project = False
                record.kpi_type = None

    def assigned_resources_by_vals(self, user_ids):
        for user_id in user_ids:
            if user_id[0] == 4:
                self.assigned_resources.create({
                    'task': self.id,
                    'resource': user_id[1],
                    'resource_base': False,
                    'units': int(100)
                })
            elif user_id[0] == 3:
                self.assigned_resources.filtered(lambda assigned: assigned.resource.id == user_id[1]).unlink()
        
    def write(self, vals):
        """
        Override this function to pass resources to the Gantt chart.
        """
        res = super(ProjectTask, self).write(vals)

        if 'user_ids' in vals:
            self.assigned_resources_by_vals(vals['user_ids'])
        return res

    @api.model_create_multi
    def create(self, vals):
        """
        override this function to pass resource to the gantt chart
        """
        new_tasks = super(ProjectTask, self).create(vals)
        for task in new_tasks:
            for user in task.user_ids:
                self.assigned_resources.create({
                    'task': task.id,
                    'resource': user.id,
                    'resource_base': False,
                    'units': 100
                })
        return new_tasks

    @api.returns('self', lambda value: value.id)
    def copy(self, default=None):
        task_copy = super(ProjectTask, self).copy(default)
        task_mapping = self.env.context.get('task_mapping_keys', {})
        task_mapping[self.id] = task_copy.id
        return task_copy

    @api.onchange('constraint_type')
    def _onchange_constraint_type(self):
        if not self.constraint_type:
            self.constraint_date = None
        else:
            self.constraint_date = {
                'muststarton': self.planned_date_begin,
                'mustfinishon': self.planned_date_end,
                'startnoearlierthan': self.planned_date_begin,
                'startnolaterthan': self.planned_date_begin,
                'finishnoearlierthan': self.planned_date_end,
                'finishnolaterthan': self.planned_date_end
            }[self.constraint_type]


class ProjectTaskLinked(models.Model):
    _name = 'project.task.linked'
    _description = 'Project Task Linked'

    from_id = fields.Many2one('project.task', ondelete='cascade', string='From')
    to_id = fields.Many2one('project.task', ondelete='cascade', string='To')
    lag = fields.Integer(string="Lag", default=0)
    lag_unit = fields.Char(string="Lag Unit", default='d')
    type = fields.Integer(string="Type", default=2)
    dep_active = fields.Boolean(string="Active", default=True)


class ProjectTaskAssignmentUser(models.Model):
    _name = 'project.task.assignment'
    _description = 'Project Task User Assignment'

    task = fields.Many2one('project.task', ondelete='cascade', string='Task')
    resource = fields.Many2one('res.users', ondelete='cascade', string='User')
    resource_base = fields.Many2one('resource.resource', domain=[('user_id', '!=', False)], ondelete='cascade', string='Resource')
    units = fields.Integer(string="Units", default=0)


class ProjectTaskBaseline(models.Model):
    _name = 'project.task.baseline'
    _description = 'Project Task User Assignment'

    task = fields.Many2one('project.task', ondelete='cascade', string='Task')
    name = fields.Char(string="Name", default='')
    planned_date_begin = fields.Datetime("Start date")
    planned_date_end = fields.Datetime("End date")


class ProjectTaskSegment(models.Model):
    _name = 'project.task.segment'
    _description = 'Project Task Segment'

    task = fields.Many2one('project.task', ondelete='cascade', string='Task')
    name = fields.Char(string="Name", default='')
    planned_date_begin = fields.Datetime("Start date")
    planned_date_end = fields.Datetime("End date")
