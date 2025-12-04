from odoo import api, fields, models, tools, _
# from odoo.addons.xb_base.models.checklist import INSTANCE_TYPE


class ProjectTaskChecklist(models.Model):
    _inherit = 'project.task.checklist'

    issue_id = fields.Many2one(
        'project.issue', string="Project issue", required=False)

    def action_add_checklist(self):
        self.ensure_one()
        if self._context.get('default_issue_id', False):
            val = {
                'active': True,
                'res_model': self._name,
                'res_id': self.id,
                'task_id': False,
                'issue_id': False
            }
            self.init_checklist_task_intance = self.env['checklist.task.instance'].create(
                val)
            if self._context.get('reopen', False):
                return self.issue_id.action_show_checklist()
        return super().action_add_checklist()


class TaskIssue(models.Model):
    _inherit = 'project.issue'

    # task_checklists = fields.One2many(
    #     'project.task.checklist', 'issue_id', string="Checklists")
    has_checklist_task_instance_ids = fields.Boolean(
        compute='_compute_checklist_task_instances')
    checklist_task_instance_ids = fields.Many2many(
        'checklist.task.instance', compute='_compute_checklist_task_instances')
    checklist_progress_rate = fields.Float(
        string="Checklist progress rate", compute='_compute_task_checklist_progress_rate', compute_sudo=True)
    checklist_readonly = fields.Boolean(
        'Checklists Readonly', compute="_compute_checklist_readonly")
    qty_done = fields.Integer('Quantity Done', compute="_compute_qty")
    qty_total = fields.Integer('Quantity Total', compute="_compute_qty")

    def _compute_checklist_readonly(self):
        for record in self:
            record.checklist_readonly = self.checkRuleChecklist()

    def _checkRule(self, type):
        try:
            self.check_access_rule(type)
            return True
        except:
            return False

    def checkRuleChecklist(self):
        # if self._checkRule('read'): Du khong co quyen read van cho read
        if not self._checkRule('write') and not self._checkRule('create') and not self._checkRule('unlink'):
            return True
        else:
            return False

    @api.depends('task_checklists', 'task_checklists.name')
    def _compute_checklist_task_instances(self):
        for rec in self:
            rec.checklist_task_instance_ids = self.env['checklist.task.instance'].browse(
            )
            # Get self checklist task instances (link to current record)
            rec.checklist_task_instance_ids |= self.env['checklist.task.instance'].search(
                [('res_model', '=', 'project.issue'), ('res_id', '=', rec.id)])
            # Get all checklist task instances of project.task.checklist
            if rec.task_checklists:
                rec.checklist_task_instance_ids |= self.env['checklist.task.instance'].search(
                    [('res_model', '=', 'project.task.checklist'), ('res_id', 'in', rec.task_checklists.ids)])
            rec.has_checklist_task_instance_ids = True if len(
                rec.checklist_task_instance_ids) > 0 else False

    @api.depends('checklist_task_instance_ids', 'checklist_task_instance_ids.complete')
    def _compute_qty(self):
        for record in self:
            record.qty_done = record.checklist_task_instance_ids.count_completes()
            record.qty_total = record.checklist_task_instance_ids.count_total()

    @api.depends('checklist_task_instance_ids', 'checklist_task_instance_ids.complete')
    def _compute_task_checklist_progress_rate(self):
        for rec in self:
            rec.checklist_progress_rate = rec.checklist_task_instance_ids.get_progress_rate()

    
    def action_show_checklist(self):
        self.ensure_one()
        imd = self.env['ir.model.data']
        action = imd.xmlid_to_object(
            'cc1_project_issue.action_show_project_issue_checklist')
        form_view_id = imd._xmlid_to_res_id(
            'cc1_project_issue.project_issue_view_form_only_checklist')
        result = {
            'name': _("Checklists"),
            'type': action.type,
            'view_type': action.view_type,
            'view_mode': action.view_mode,
            'res_model': action.res_model,
            'res_id': self.id,
            'view_id': form_view_id,
            'target': action.target,
            'context': {'reopen': True},
        }
        return result

    
    def action_add_checklist(self):
        self.ensure_one()
        imd = self.env['ir.model.data']
        action = imd.xmlid_to_object(
            'xb_project_checklist.action_add_project_task_checklist')
        form_view_id = imd._xmlid_to_res_id(
            'xb_project_checklist.view_project_task_checklist_form_add')
        context = self._context.copy()
        context.update({'default_name': False})
        context.update({'default_issue_id': self.id})
        result = {
            'name': _('Add checklist for ') + self.name,
            'type': action.type,
            'view_type': action.view_type,
            'view_mode': action.view_mode,
            'res_model': action.res_model,
            'view_id': form_view_id,
            'target': self._context.get('target_checklist', False) or action.target,
            'context': context,
            'flags': {'form': {"mode": 'edit'}},
        }
        return result

    
    def unlink(self):
        for record in self:
            record.task_checklists.unlink()
        return super(TaskIssue, self).unlink()
