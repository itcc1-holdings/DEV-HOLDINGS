from odoo import fields, models, api, _


class ProjectTask(models.Model):
    _inherit = 'project.task'

    def _can_parent_task_auto_done(self):
        if not self.parent_id or not self.project_issue_id:
            return False
        still_open = False
        has_done = False
        for task in self.parent_id.child_ids:
            if not task.stage_id.is_closed:
                still_open = True
                break
            if task.stage_id.state == 'done':
                has_done = True
        return has_done and not still_open

    def _check_and_auto_done_parent_task(self):
        if self._can_parent_task_auto_done():
            self.sudo().parent_id.write({
                'stage_id': self.stage_id.id
            })
            self.sudo().parent_id._check_and_auto_done_parent_task()

    #        o       oooooooo8 ooooooooooo ooooo  ooooooo  oooo   oooo oooooooo8
    #       888    o888     88 88  888  88  888 o888   888o 8888o  88 888
    #      8  88   888             888      888 888     888 88 888o88  888oooooo
    #     8oooo88  888o     oo     888      888 888o   o888 88   8888         888
    #   o88o  o888o 888oooo88     o888o    o888o  88ooo88  o88o    88 o88oooo888

    def project_issue_task_move_next_stage(self):
        self.ensure_one()
        next_stage = self.get_next_stage_id()
        if next_stage:
            self.write({'stage_id': next_stage})
