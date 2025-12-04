from odoo import fields, models, api, _, Command
from odoo.tools import file_open
import shutil
import ast
import os


class OfficeDocumentary(models.Model):
    _inherit = 'office.documentary'

    linked_task_ids = fields.One2many('project.task', 'office_documentary_id', string="Linked Tasks")
    linked_task_count = fields.Integer(compute='_compute_linked_task_count', string="Linked Task Count", compute_sudo=True, store=True)
    analytic_account_id = fields.Many2one('account.analytic.account', string="Analytic/Project", tracking=5)
    type = fields.Selection(selection_add=[
        ('chairman_outgoing', 'Chairman'),
        ('company_outgoing', 'Company'),
    ])

    linked_task_person = fields.Html(
        string='Person in Charge',
        compute='_compute_linked_task_person', store=False, compute_sudo=True
    )
    linked_task_status = fields.Html(
        string='Status',
        compute='_compute_linked_task_status', store=False, compute_sudo=True
    )

    linked_represent_task_deadline = fields.Datetime(
        string='Represent Task Deadline',
        compute='_compute_linked_task_info', store=True, compute_sudo=True
    )

    linked_represent_task_stage_id = fields.Many2one('project.task.type',
        compute="_compute_linked_task_info",
        string="Represent Task Stage", store=True, compute_sudo=True)

    @api.model
    def default_get(self, default_fields):
        """If we're creating a new account through a many2one, there are chances that we typed the account code
        instead of its name. In that case, switch both fields values.
        """
        res = super().default_get(default_fields)
        type = res.get('type', False)
        if type == 'company_outgoing':
            res['workspace_id'] = self.env.ref("cc1_document.document_workspace_company_documentary")
        elif type == 'chairman_outgoing':
            res['workspace_id'] = self.env.ref("cc1_document.document_workspace_chairman_documentary")
        return res

    @api.depends('type')
    def _compute_root_workspace(self):
        root_workspace_map = {
            'chairman_outgoing': self.env.ref("cc1_document.document_workspace_chairman_documentary"),
            'company_outgoing': self.env.ref("cc1_document.document_workspace_company_documentary"),
        }
        super()._compute_root_workspace()
        for rec in self:
            if rec.type in ('chairman_outgoing', 'company_outgoing'):
                rec.root_workspace_id = root_workspace_map.get(rec.type, False)

    @api.depends('linked_task_ids')
    def _compute_linked_task_count(self):
        for rec in self:
            rec.linked_task_count = len(rec.linked_task_ids)

    @api.depends('linked_task_ids.stage_id', 'linked_task_ids.date_end')
    def _compute_linked_task_info(self):
        for rec in self:
            linked_represent_task_deadline = False
            linked_represent_task_stage_id = False
            represent_task = rec.linked_task_ids and rec.linked_task_ids[0] or False
            if represent_task:
                linked_represent_task_deadline = represent_task.date_end
                linked_represent_task_stage_id = represent_task.stage_id
            rec.linked_represent_task_deadline = linked_represent_task_deadline
            rec.linked_represent_task_stage_id = linked_represent_task_stage_id

    def _compute_linked_task_person(self):
        for rec in self:
            linked_task_person = ""
            if rec.linked_task_ids:
                linked_task = rec.linked_task_ids[0]
                if linked_task.user_ids:
                    linked_task_person += "<div>"
                    linked_task_person += _("<b>Assignees:</b>")
                    linked_task_person += "<ul>"
                    for user in linked_task.user_ids:
                        linked_task_person += "<li>%s</li>" % user.name
                    linked_task_person += "</ul>"
                    linked_task_person += "<div>"

                if linked_task.supporter_ids:
                    linked_task_person += "<div>"
                    linked_task_person += _("<b>Supporters:</b>")
                    linked_task_person += "<ul>"
                    for supporter in linked_task.supporter_ids:
                        linked_task_person += "<li>%s</li>" % supporter.name
                    linked_task_person += "</ul>"
                    linked_task_person += "<div>"

                if linked_task.creator_id:
                    linked_task_person += "<div>"
                    linked_task_person += _("<b>Assigned By:</b>")
                    linked_task_person += "<ul><li>%s</li></ul>" % linked_task.creator_id.name
                    linked_task_person += "<div>"

                if linked_task.report_to_ids:
                    linked_task_person += "<div>"
                    linked_task_person += _("<b>Report To:</b>")
                    linked_task_person += "<ul>"
                    for report_to in linked_task.report_to_ids:
                        linked_task_person += "<li>%s</li>" % report_to.name
                    linked_task_person += "</ul>"
                    linked_task_person += "<div>"

            rec.linked_task_person = linked_task_person

    def _compute_linked_task_status(self):
        for rec in self:
            color_priority = "bg-info text-white"
            if rec.priority == 'express':
                color_priority = "bg-warning text-dark"
            elif rec.priority == 'urgent':
                color_priority = "bg-danger text-white"
            linked_task_status = "<div><span class='badge %s'>%s</span></div>" % (
                color_priority,
                dict(rec._fields['priority']._description_selection(self.env)).get(rec.priority))
            if rec.linked_task_ids:
                linked_task = rec.linked_task_ids[0]
                linked_task_status += _("<div><span class='badge bg-success text-white'>Allocated</span></div>")
                if linked_task.stage_id:
                    linked_task_status += "<div><span class='badge rounded-pill bg-primary text-white'>%s</span></div>" % linked_task.stage_id.name
                    if linked_task.date_end and linked_task.stage_id.state not in ['done', 'cancelled', 'exception']:
                        linked_task_status += _("<div class='text-primary'><i>Deadline: ")
                        linked_task_status += "%s" % linked_task.date_end.strftime("%d/%m/%Y")
                        linked_task_status += "</i></div>"
            else:
                linked_task_status += _("<div><span class='badge bg-warning text-dark'>Not Allocated</span></div>")
            rec.linked_task_status = linked_task_status

    def action_send_task(self):
        # view_id = self.env['ir.model.data']._xmlid_to_res_id('cc1_project.cc1_all_in_one_project_task_form_view')
        action = self.env['ir.actions.act_window']._for_xml_id('cc1_document.task_action_forward_by_documentary')
        default_project_id = int(self.env['ir.config_parameter'].sudo().get_param('documentary_default_sent_task_project_id', '0'))
        default_tag_id = int(self.env['ir.config_parameter'].sudo().get_param('documentary_default_sent_task_tag_id', '0'))
        ctx = ast.literal_eval(action['context'])
        ctx.update({
                'default_name': self.name,
                'default_project_type': 'other_task',
                'default_description': self.content,
                'default_office_documentary_id': self.id,
                'default_project_id': default_project_id or False,
                'default_tag_ids': default_tag_id and [(6, 0, [default_tag_id])] or False,
            })
        action['context'] = ctx
        action['target'] = 'new'
        return action

    def action_open_tasks(self):
        if not self.linked_task_count:
            return {}
        action = self.action_send_task()
        action['target'] = 'self'
        action['context']['create'] = False
        action['domain'] = [('office_documentary_id', '=', self.id)]
        if self.linked_task_count > 1:
            action['views'] = [[False, 'list']] + action['views']
        elif self.linked_task_count == 1:
            action['res_id'] = self.linked_task_ids.id
        return action

    def _load_attachment_from_path(self, paths):
        paths = ast.literal_eval(paths)
        IrAttachment = self.env['ir.attachment'].sudo()
        newIds = []
        if not paths:
            return
        for p in paths:
            fpath = p.replace('\\', '/')
            items = fpath.split('/')
            with open(os.path.join(IrAttachment._filestore(), fpath), 'rb') as file:
                new_attachment = IrAttachment.create({
                    'mimetype': 'application/pdf',
                    'name': items[-1],
                    'res_model': 'office.documentary',
                    'res_id': self.id,
                    'raw': file.read(),
                })
                newIds += new_attachment.ids
        if newIds:
            self.write({'attachment_ids': [Command.set(newIds)]})

    def _put_documents_to_storage_location(self):
        tags = self.tag_ids.sorted('sequence')
        if any([t.prevent_documentary_automatic_storage for t in tags]):
            return
        automatic_storage_tags = tags.filtered(lambda x: x.automatic_storage_location_id)
        if automatic_storage_tags:
            automatic_storage_location = automatic_storage_tags[0].automatic_storage_location_id
            for doc in self.document_ids.sudo(False):
                doc._put_to_storage_location(automatic_storage_location)

    def _process_attached_documents(self):
        super()._process_attached_documents()
        self._put_documents_to_storage_location()
        # auto put document to storage location