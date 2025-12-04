from odoo import api, fields, models, tools, _
from odoo.addons.xb_base.exceptions import UserError
from odoo.addons.xb_project_stage_state.models import common

class ProjectTask(models.Model):
    _inherit = 'project.task'

    finished_status = fields.Selection(common.FINISHED_STATUS, compute='_compute_finished_status', store=True, string='Finished Status')
    is_closed = fields.Boolean(string='Is Closed', compute='_compute_is_closed', store = True) 

    def check_current_user(self):
        self.ensure_one()
        if self.env.user.partner_id.id == self.creator_id.id:
            return True
        return False
        
    
    def get_next_stage_id(self):
        self.ensure_one()
        next_stage_id = super(ProjectTask, self).get_next_stage_id()
        stage_id = self.env['project.task.type'].browse(next_stage_id)
        if stage_id and stage_id.state in ['done', 'cancelled'] and not self.check_current_user():
            return False
        return next_stage_id


    def open_next_stage(self):
        self.ensure_one()
        if self.stage_id.state in ['done', 'cancel'] and not self.check_current_user():
            raise UserError(_("You can't change next stage for task %s") % (self.name), self.ref_help_code("xb_project_stage_state.helpcentral_check_input"))
        return super(ProjectTask, self).open_next_stage()

    @api.depends('stage_id', 'stage_id.state', 'date_deadline', 'date_finished')
    def _compute_finished_status(self):
        for record in self:
            record.finished_status = 'c_not_yet'
            if record.date_deadline and record.date_finished and record.stage_id and record.stage_id.state:
                if record.stage_id.state == 'done':
                    if record.date_deadline < record.date_finished:
                        record.finished_status = 'b_late'
                    else:
                        record.finished_status = 'a_ok'
                elif record.stage_id.state == 'cancelled':
                    record.finished_status = False

    @api.depends('stage_id', 'stage_id.state')
    def _compute_is_closed(self):
        for record in self.filtered(lambda l: l.stage_id and l.stage_id.state and l.stage_id.state in ['done', 'cancel']):
            record.is_closed = True

    @api.onchange('date_finished')
    def _onchange_checkdate_finished(self):
        current = fields.Datetime.now()
        if self.date_finished and self.date_finished > current and self._origin.date_finished != self.date_finished:
            self.date_finished = self._origin.date_finished
            return {
                'warning': {'title': _('Warning'), 'message': _('The done date must be the past. We will reset old data'),},
            }