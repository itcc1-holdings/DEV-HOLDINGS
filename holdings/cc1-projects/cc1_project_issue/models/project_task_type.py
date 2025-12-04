from odoo import models, fields, api, _


class ProjectTaskType(models.Model):
    _inherit = 'project.task.type'

    need_approved_by = fields.Selection([
        ('create_dept_director', "Director/Leader of raise issue department"),
        ('resolve_dept_director', "Director/Leader of resolve issue department")
    ])
    # move_stage_with_confirm = fields.Boolean("Approve issue with confirm wizard")
    issue_move_next_by_receiver = fields.Boolean("Issue - Move next stage by receiver")
    issue_can_transfer_to_task = fields.Boolean("Issue can transfer to task")
    issue_transfer_task_to_project_id = fields.Many2one('project.project', string="Issue transfer to task with project")
    issue_refuse_move_to_stage_id = fields.Many2one('project.task.type', string="Issue refuse move to stage")
    issue_move_to_stage_ids = fields.Many2many('project.task.type', 'task_stage_issue_move_stage_rel', 'stage_id', 'move_stage_id', string="Issue next stages", help="Use when user need to choice next stage when move stage.")