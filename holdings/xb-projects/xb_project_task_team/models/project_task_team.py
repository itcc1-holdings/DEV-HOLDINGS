# -*- coding: utf-8 -*-
from odoo import models, fields, api, _

class ProjectTaskTeam(models.Model):
    _name = 'project.task.team'
    _description = 'Project Task Team'

    name = fields.Char('Name')
    manager_id = fields.Many2one('res.users', string="Manager")
    member_ids = fields.Many2many('res.users', 'project_team_members', 'project_id', 'user_id', string='Members')
    
    active = fields.Boolean('Active', default=True)

    