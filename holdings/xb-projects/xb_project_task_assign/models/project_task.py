from odoo import api, fields, models, tools, _


class ProjectTask(models.Model):
    _inherit = "project.task"

    def get_next_stage_id(self):
        self.ensure_one()
        stages = self.env['project.task.type'].search_read([
            ('project_ids', '=', self.project_id.id)
        ], ['id', 'name'], order="sequence asc")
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
            'default_task_id': self.id,
            'default_new_stage_id': self.get_next_stage_id()
        }
        if self.user_ids.ids in self.members.ids:
            context['default_new_user_ids'] = self.user_ids.ids
        return {
            'type': 'ir.actions.act_window',
            'name': _('Next Stage'),
            'res_model': 'task.next.stage',
            'target': 'new',
            'view_mode': 'form',
            'view_type': 'form',
            'views': [[self.env.ref('xb_project_task_assign.task_assign_to_next_stage_view').id, 'form']],
            'context': context
        }
