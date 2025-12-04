from odoo import api, fields, models, tools, _
import json


class TaskNextStage(models.TransientModel):
    _inherit = "task.next.stage"

    file_ids = fields.Many2many('ir.attachment', string="Files")
    comment = fields.Text('Comment')
    attach_report = fields.Boolean(
        related='new_stage_id.attach_report', string="Attach report")

    def assign_to_next_stage(self):
        self.ensure_one()
        if self.comment:
            self.env['mail.message'].create({
                'model': self.task_id._name,
                'res_id': self.task_id.id,
                'body': self.comment,
                'subtype_id': self.env.ref('mail.mt_comment').id,
            })
        if self.sudo().file_ids:
            self.file_ids.write({
                'res_model': self.task_id._name,
                'res_id': self.task_id.id,
            })
        return super(TaskNextStage, self.sudo(False)).assign_to_next_stage()
