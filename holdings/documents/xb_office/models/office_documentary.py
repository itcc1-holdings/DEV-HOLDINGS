# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
from pkg_resources import require

from odoo import api, fields, models, _, Command
from odoo.exceptions import ValidationError, UserError
from datetime import datetime, date
import logging
import pytz


from odoo.tools.populate import compute

_logger = logging.getLogger(__name__)

class OfficeDocumentary(models.Model):
    _name = "office.documentary"
    _inherit = ['mail.thread.main.attachment', 'mail.activity.mixin']
    _description = "Office Documentary"
    _check_company_auto = True
    _order = "start_date desc, id"


    code = fields.Char(string="Code", compute='_compute_code', copy=False, store=True)
    internal_code = fields.Char(string="Internal Code", tracking=5)
    name = fields.Char(string="Name", required=True, tracking=1)
    receipt_date = fields.Date(string="Receipt Date", required=True, tracking=2, default=datetime.today())
    sent_date = fields.Date(string="Sent Date", required=True, tracking=2, default=datetime.today())
    start_date = fields.Date(string="Start Date", tracking=2)
    stop_date = fields.Date(string="End Date", tracking=3)
    date_issued = fields.Date(string="Date Issued", tracking=4)
    user_id = fields.Many2one("res.users", string="Reponsive", check_company=True, tracking=5,  default=lambda self: self.env.user.id)
    create_user_id = fields.Many2one("res.users", string="Creator", check_company=True, tracking=5,  default=lambda self: self.env.user.id)
    creator_department_ids = fields.Many2one('hr.department', string="Department", related='create_user_id.employee_id.department_id', store=True, check_company=True)
    approval_id = fields.Many2one("res.users", string="Approver", check_company=True, tracking=6)
    number_of_copy = fields.Integer()
    summary = fields.Char()
    number_of_page = fields.Integer()
    priority = fields.Selection(selection=[
        ('normal', 'Normal'),
        ('express', 'Express')
    ], default="normal")
    type = fields.Selection(selection=[
        ('incoming', 'Incoming'),
        ('outgoing', 'Outgoing'),
        ('internal', 'Internal')
    ])
    document_type = fields.Many2one('office.documentary.type')
    tag_ids = fields.Many2many('document.tag')
    workspace_id = fields.Many2one('document.workspace', string='Workspace', required=True, tracking=8, check_company=True)
    root_workspace_id = fields.Many2one('document.workspace', string="Root Workspace", compute="_compute_root_workspace", store=True, compute_sudo=True)
    location_id = fields.Many2one('document.location', string="Storage Location", tracking=2)
    document_ids = fields.One2many('document.document', 'office_documentary_id', check_company=True)
    count_document = fields.Integer(compute="_compute_count_document")
    content = fields.Html()
    sender_id = fields.Many2one('res.partner')
    # sender_name = fields.Char(string="Issuing organization")
    receive_type = fields.Selection(selection=[
        ('company', 'Company'),
        ('department',  'Department'),
        ('team', 'Team'),
        ('employee', 'Employee'),
    ])
    receiver_ids = fields.Many2many('res.partner', check_company=True)
    receiver_team_ids = fields.Many2many('document.team',check_company=True)
    receiver_department_ids = fields.Many2many('hr.department', check_company=True)
    receiver_employee_ids = fields.Many2many('hr.employee', check_company=True)
    active = fields.Boolean(string='Active', default=True)
    company_id = fields.Many2one('res.company', required=True, default=lambda self: self.env.company)
    date_deadline = fields.Datetime(tracking=5)
    attachment_ids = fields.Many2many(
        'ir.attachment', 'office_documentary_attachment_rel',
        'documentary_id', 'attachment_id',
        string='Attachments')
    state = fields.Selection(
        selection=[
            ('draft', 'Draft'),
            ('submit', 'Submit'),
            ('approved', 'Approved'),
            ('refuse', 'Refuse'),
            ('done', 'Done'),
            ('cancel', 'Cancel'),
        ],
        string='Status',
        required=True,
        readonly=True,
        copy=False,
        tracking=True,
        default='draft',
    )
    is_responsible = fields.Boolean(compute='_compute_is_responsible')
    can_refuse = fields.Boolean(compute='_compute_can_refuse')
    is_documentary_admin = fields.Boolean(compute='_compute_is_documentary_admin')

    process = fields.Selection(selection=[
        ('overdue', 'Overdue'),
        ('need_process', 'Need to be processed today'),
        ('done', 'Done'),
      ('cancelled', "Cancelled")
    ], string="Process",readonly=True, copy=False)

    process_compute = fields.Selection(selection=[
        ('overdue', 'Overdue'),
        ('need_process', 'Need to be processed today'),
        ('done', 'Done'),
        ('cancelled', "Cancelled")
    ], string="Process Compute", compute='_compute_process_state', readonly=True, copy=False)

    user_html = fields.Html(string="Handler", compute="_compute_user_html", sanitize=False)
    deadline_html = fields.Html(string="Date Deadline", compute="_compute_user_html", sanitize=False)
    resend = fields.Boolean('Resend')

    user_job_id = fields.Many2one(
        related='user_id.employee_id.job_id',
        string="User Job",
        store=True
    )
    approval_job_id = fields.Many2one(
        related='approval_id.employee_id.job_id',
        string="Approval Job",
        store=True
    )

    @api.depends('date_deadline')
    def _compute_process_state(self):
        for record in self:
            tz = record.user_id.sudo().tz
            date_deadline = record.date_deadline
            record.process = ''
            if record.state != 'done':
                process_tz = self._compute_process_from_date(date_deadline, tz)
                record.process = process_tz
            elif record.state == 'done':
                record.process = 'done'
            elif record.state == 'cancel':
                record.process = 'cancelled'
            record.process_compute = record.process

    @api.model
    def _compute_process_from_date(self, date_deadline, tz=False):
        date_deadline = fields.Date.from_string(date_deadline)
        today_default = date.today()
        today = today_default
        if tz:
            today_utc = pytz.utc.localize(datetime.utcnow())
            today_tz = today_utc.astimezone(pytz.timezone(tz))
            today = date(year=today_tz.year, month=today_tz.month, day=today_tz.day)
        if date_deadline:
            diff = (date_deadline - today)
            if diff.days == 0:
                return 'need_process'
            elif diff.days < 0:
                return 'overdue'
        return ''

    @api.depends('date_issued')
    def _compute_code(self):
        for doc in self:
            if doc.date_issued:
                documentarys = self.env['office.documentary'].search([('date_issued', '=', doc.date_issued)],
                                                              order='date_issued desc')
                date_issued = doc.date_issued.strftime('%Y%m%d')
                code = date_issued
                if len(documentarys) > 1:
                    code = f'{date_issued}' + f'.{len(documentarys) - 1}'
                doc.code = code

    @api.constrains("code", "internal_code")
    def _check_unique_code(self):
        starting_day_of_current_year = datetime.now().date().replace(month=1, day=1)    
        ending_day_of_current_year = datetime.now().date().replace(month=12, day=31)
        for documentary in self:
            domain = [('date_issued', '>=', starting_day_of_current_year), ('date_issued', '<=', ending_day_of_current_year), ('type', '=', documentary.type), ('id', '!=', documentary.id)]
            if documentary.internal_code:
                documentary_id = self.search([("internal_code", "=", documentary.internal_code)] + domain, limit = 1)
                if documentary_id:
                    raise ValidationError(_(
                        "Code %(documentary_code)s code already exists",
                        documentary_code=documentary_id.internal_code
                    ))
                if documentary.sender_id:
                    domain += [(('sender_id', '=', documentary.sender_id.id))]
            if documentary.code and documentary.type != 'outgoing':
                documentary_id = self.search([
                    ("code", "=", documentary.code)] + domain, limit = 1)
                if documentary_id:
                    raise ValidationError(_(
                        "Code %(documentary_code)s code already exists",
                        documentary_code=documentary_id.code
                    ))

    @api.model
    def default_get(self, default_fields):
        """If we're creating a new account through a many2one, there are chances that we typed the account code
        instead of its name. In that case, switch both fields values.
        """
        res = super().default_get(default_fields)
        type = res.get('type', False)
        if type == 'incoming':
            res['workspace_id'] = self.env.ref("xb_office.document_workspace_incoming_documentary")
        elif type == 'internal':
            res['workspace_id'] = self.env.ref("xb_office.document_workspace_internal_documentary")
        elif type == 'outgoing':
            res['workspace_id'] = self.env.ref("xb_office.document_workspace_outgoing_documentary")
        return res

    @api.depends('user_id', 'process')
    def _compute_user_html(self):
        for rec in self:
            color = {
                'overdue': 'red',
                'need_process': 'orange',
                'done': 'green',
                'cancelled': 'black'
            }.get(rec.process, 'purple')
            rec.user_html = f'<span style="color:{color}">{rec.user_id.name or ""}</span>'
            rec.deadline_html = f'<span style="color:{color}">{rec.date_deadline or ""}</span>'

    @api.depends('state', 'is_responsible', 'is_documentary_admin')
    def _compute_can_refuse(self):
        for rec in self:
            owner_can_refuse = rec.state != 'approved' and rec.create_uid == self.env.user
            rec.can_refuse = rec.is_responsible or rec.is_documentary_admin or owner_can_refuse

    @api.depends('type')
    def _compute_root_workspace(self):
        root_workspace_map = {
            'incoming': self.env.ref("xb_office.document_workspace_incoming_documentary"),
            'internal': self.env.ref("xb_office.document_workspace_internal_documentary"),
            'outgoing': self.env.ref("xb_office.document_workspace_outgoing_documentary"),
        }
        for rec in self:
            rec.root_workspace_id = root_workspace_map.get(rec.type, False)

    @api.model_create_multi
    def create(self, vals_list):
        new_documentaries = super().create(vals_list)
        for doc in new_documentaries:
            miss_match_attachments = doc.sudo().attachment_ids.filtered(lambda x: x.res_model == 'office.documentary' and not x.res_id)
            if miss_match_attachments:
                miss_match_attachments.write({'res_id': doc.id})
        return new_documentaries


    def _compute_count_document(self):
        for rec in self:
            rec.count_document = len(rec.document_ids)

    def open_document(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('xb_document_base.document_document_action')
        action['context'] = {
            'searchpanel_default_workspace_id': self.workspace_id.id,
            'document_searchpanel_workspace_id': self.workspace_id.id,
            'create': False,
            'edit': False,
            'delete': False
        }
        action['domain'] = [('id', 'in', self.document_ids.ids)]
        action['flags'] = {'mode': 'readonly'}
        return action

    def unlink(self):
        errors = self.filtered(lambda x: x.state != 'draft')
        if errors:
            raise UserError(_('You can only remove a draft documentary'))
        super().unlink()
    
    def clean_scheduled_activities(self):
        for rec in self:
            rec.activity_search(
                ['xb_document_base.mail_activity_type_data_to_review'],
                user_id=rec.user_id.id
            ).action_feedback()

    @api.depends('user_id')
    @api.depends_context('uid')
    def _compute_is_responsible(self):
        for rec in self:
            rec.is_responsible = self.env.user == rec.user_id

    @api.depends('user_id')
    @api.depends_context('uid')
    def _compute_is_documentary_admin(self):
        user_is_admin = self.user_has_groups('xb_office.document_group_approval')
        for rec in self:
            rec.is_documentary_admin = user_is_admin

    def _process_attached_documents(self):
        """
            Store attachments by updating their resource IDs and models, and create
            document records associated with the attachments.

            This method iterates over the current records and updates each attachment's
            `res_id` and `res_model` fields to link them to the current record. It then
            prepares a list of values for creating documents, including attachment
            details such as name, workspace, tags, owner, location, document type,
            number of copies, summary, and number of pages. The prepared document
            records are written to the `document_ids` field.
        """
        self.attachment_ids.write({'res_id': self.id, 'res_model': self._name})
        attachments_need_handle = self.attachment_ids - self.document_ids.attachment_id
        vals = []
        for attachment in attachments_need_handle:
            val = (0, 0, { 
                'attachment_id': attachment.id,
                'name': attachment.name,
                'workspace_id': self.workspace_id.id,
                'tag_ids': [Command.set(self.tag_ids.ids)],
                'owner_id': self.create_user_id.id,
                'res_id': self.id,
                'res_model': self._name,
                'location_id': self.location_id.id,
                'document_type': self.document_type.id,
                'number_of_copy': self.number_of_copy,
                'summary': self.summary,
                'number_of_page': self.number_of_page
            })
            vals.append(val)
        self.with_context({}).write({'document_ids': vals})
        for doc in self.document_ids.sudo(False):
            if doc.tag_ids != self.tag_ids:
                doc.write({'tag_ids': [Command.set(self.tag_ids.ids)]})

    #        o       oooooooo8 ooooooooooo ooooo  ooooooo  oooo   oooo oooooooo8
    #       888    o888     88 88  888  88  888 o888   888o 8888o  88 888
    #      8  88   888             888      888 888     888 88 888o88  888oooooo
    #     8oooo88  888o     oo     888      888 888o   o888 88   8888         888
    #   o88o  o888o 888oooo88     o888o    o888o  88ooo88  o88o    88 o88oooo888

    def action_submit(self):
        for rec in self:
            rec.activity_schedule(
                'xb_document_base.mail_activity_type_data_to_review',
                user_id=rec.user_id.id,
                date_deadline= rec.date_deadline
            )
            rec._process_attached_documents()
        self.write({'state': 'submit'})

    def action_approve(self):
        self.clean_scheduled_activities()
        self.write({'state': 'approved'})

    def action_refuse(self):
        self.clean_scheduled_activities()
        self.write({'state': 'refuse'})

    def action_done(self):
        for rec in self:
            rec._process_attached_documents()
            rec.with_context({}).write({'state': 'done'})
            rec.activity_search(
                    ['xb_document_base.mail_activity_type_data_to_review'],
                    user_id=rec.user_id.id
                ).action_feedback()

    def action_cancel(self):
        self.clean_scheduled_activities()
        self.write({'state': 'cancel'})

    def action_set_to_draft(self):
        self.clean_scheduled_activities()
        self.write({'state': 'draft'})

    def action_send_email(self):
        self.ensure_one()
        attachments = self.env['ir.attachment'].search([
            ('res_model', '=', 'office.documentary'),
            ('res_id', '=', self.id),
        ])

        return {
            'type': 'ir.actions.act_window',
            'name': 'Gửi Email',
            'res_model': 'send.email.wizard',
            'view_mode': 'form',
            'view_id': self.env.ref('xb_office.view_send_email_wizard_form').id,
            'target': 'new',
            'context': {
                'default_res_id': self.id,
                'default_res_model': 'office.documentary',
                'default_subject': " ".join(filter(None, [self.code, self.internal_code])),
                'default_body': self.name,
                'default_attachment_ids': attachments.ids,
                'default_email_to': self.email_to if hasattr(self, 'email_to') else '',
            }
        }


    """ def action_send_email(self):
        self.ensure_one()
        if self.resend == False:
            self.resend = True
        compose_form = self.env.ref('mail.email_compose_message_wizard_form')
        ctx = {
            'default_model': 'office.documentary',
            'default_res_ids': [self.id],
            'default_use_template': True,
            'default_template_id': False,
            'default_composition_mode': 'mass_mail',
            'force_email': True,
            'default_subtype_id': self.env.ref('mail.mt_comment').id,
            'mark_so_as_sent': True,
        }
        return {
            'type': 'ir.actions.act_window',
            'name': 'Gửi Email',
            'res_model': 'mail.compose.message',
            'view_mode': 'form',
            'view_id': compose_form.id,
            'target': 'new',
            'context': ctx,
        } """
