import json
from odoo import api, fields, models, tools, _


class IssueNextStage(models.TransientModel):
    _inherit = "issue.next.stage"

    reason = fields.Char()
    is_refuse = fields.Boolean()

    def assign_to_next_stage(self):
        self.ensure_one()
        result = super(IssueNextStage, self).assign_to_next_stage()
        # auto move to done if all all subtask done
        if self.issue_id and self.date_finished and self.new_stage_id.state == 'done':
            self.issue_id.write({'date_finished': self.date_finished})
        if self.issue_id and self.is_refuse and self.reason:
            self.issue_id.message_post(body="%s" % (self.reason, ), subtype_xmlid='mail.mt_comment', message_type='comment')
        return result

    @api.depends('issue_id', 'is_refuse')
    def _compute_next_stage_domain(self):
        for rec in self:
            if rec.is_refuse:
                ids = []
                if rec.issue_id.stage_id.issue_refuse_move_to_stage_id:
                    ids = rec.issue_id.stage_id.issue_refuse_move_to_stage_id.ids
                rec.next_stage_domain = json.dumps([
                    ('id', '=', ids)
                ])
            else:
                if rec.issue_id.stage_id.issue_move_to_stage_ids:
                    rec.next_stage_domain = json.dumps([
                        ('id', '=', rec.issue_id.stage_id.issue_move_to_stage_ids.ids)
                    ])
                else:
                    rec.next_stage_domain = json.dumps([('id', '=', [])])
