# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


class ProjectIssue(models.Model):
    _inherit = 'project.issue'

    creator_id = fields.Many2one('res.partner', string='Raised by')

    def set_next_stage_id(self):
        return self.env['project.task.type'].search_read([
            ('project_ids', '=', self.project_id.id)
        ], ['id', 'name'], order="sequence asc")

    def get_next_stage_id(self):
        self.ensure_one()
        stages = self.set_next_stage_id()
        for stage in stages:
            if stage['id'] == self.stage_id.id:
                index = stages.index(stage)
                if index + 1 < len(stages):
                    return stages[index + 1]['id']
                if index - 1 >= 0:
                    return stages[index - 1]['id']
        return False

    def open_next_stage(self):
        self.ensure_one()
        context = {
            'default_issue_id': self.id,
            'default_new_stage_id': self.get_next_stage_id()
        }
        return {
            'type': 'ir.actions.act_window',
            'name': _('Next Stage'),
            'res_model': 'issue.next.stage',
            'target': 'new',
            'view_mode': 'form',
            'view_type': 'form',
            'views': [[self.env.ref('xb_project_issue_next_stage.issue_assign_to_next_stage_view').id, 'form']],
            'context': context
        }
