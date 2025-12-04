# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


class ProjectTask(models.Model):
    _inherit = 'project.task'

    team_id = fields.Many2one('project.task.team', string="Team")

    @api.depends('project_id.members', 'team_id.member_ids')
    def _compute_members(self):
        for record in self:
            if record.team_id:
                record.members = [(6, 0, record.team_id.member_ids.ids)]
            else:
                super(ProjectTask, record)._compute_members()
