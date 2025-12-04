import re
import ast
import os
import qrcode
from io import BytesIO
import base64
import zipfile
from markupsafe import Markup
from odoo.tools import human_size
from odoo.osv import expression

from urllib.parse import urlparse, parse_qs
from dateutil.relativedelta import relativedelta

from odoo import fields, models, api, _, Command
from odoo.exceptions import ValidationError
import logging

_logger = logging.getLogger(__name__)

DOCUMENT_EXPLORER_DOMAIN = [
    '|',
    '&',
    ('active', '=', True),
    ('is_illusion_folder', '=', False),
    '&',
    '&',
    ('active', '=', False),
    ('is_illusion_active', '=', True),
    ('is_illusion_folder', '=', True)
]


class DocumentDocument(models.Model):
    _name = 'document.document'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Document"

    # Attachment
    attachment_id = fields.Many2one('ir.attachment', string='Attachment', ondelete='cascade',
                                    copy=False, index=True, auto_join=True)
    res_model = fields.Char(related='attachment_id.res_model')
    res_id = fields.Many2oneReference(related='attachment_id.res_id', model_field='res_model')

    mimetype = fields.Char(related='attachment_id.mimetype',
                           help="A media type (also known as a Multipurpose Internet Mail Extensions or MIME type) "
                                "indicates the nature and format of a document, file, or assortment of bytes "
                                "(e.g. audio/aac, application/x-bzip, etc)")
    previewable_with_pdf = fields.Boolean(compute='_compute_previewable_with_pdf')
    datas = fields.Binary(related='attachment_id.datas', related_sudo=False, readonly=False)
    checksum = fields.Char(string="Checksum/SHA1", related='attachment_id.checksum', related_sudo=True)
    index_content = fields.Text(string='Indexed Content', related='attachment_id.index_content')

    # Document
    name = fields.Char(related='attachment_id.name', readonly=False, store=True, tracking=True, required=True)
    description = fields.Text(string="Description")
    type = fields.Selection([
        ('url', 'URL'),
        ('binary', 'File'),
        ('group', 'Group'),
        ('empty', 'Request'),
        ('folder', 'Folder')], string='Type', compute='_compute_type', store=True)
    workspace_id = fields.Many2one('document.workspace', string='Workspace', required=True, tracking=True, ondelete='cascade')
    tag_ids = fields.Many2many('document.tag', string='Tags', tracking=True)
    action_ids = fields.Many2many('document.action', string='Actions', compute='_compute_action_ids')
    owner_id = fields.Many2one('res.users', string='Owner', required=True, default=lambda self: self.env.user, tracking=True)
    url = fields.Char(string='URL', tracking=True)
    company_id = fields.Many2one('res.company', string='Company', related='workspace_id.company_id')
    favorited_user_ids = fields.Many2many('res.users', string='Favorited Users')
    active = fields.Boolean(string='Active', default=True)
    ytb_video_id = fields.Char(string='Youtube Video ID', compute='_compute_ytb_video_id')
    lock_uid = fields.Many2one('res.users', string="Locked by")

    attachment_ids = fields.Many2many('ir.attachment', 'document_document_attachments_rel', 'document_id', 'attachment_id', string="Attachments")
    all_attachment_ids = fields.Many2many('ir.attachment', 'document_document_attachments_rel', 'document_id', 'attachment_id', string="All Attachments (include trashed)", context={'active_test': False})
    source_ids = fields.Many2many('document.source')
    grouping_id = fields.Many2one('document.document', 'Grouped Document', help="The attachment(s) is transferred to grouped document. So it's archived for that reason.")
    document_log_ids = fields.One2many('document.log', 'document_id', string="Active logs")
    count_download = fields.Integer(compute='_compute_count_download')
    share_ids = fields.Many2many('document.share', string="All Sharing", readonly=True)
    is_template = fields.Boolean(string="Template")
    code = fields.Char(string='Code', tracking=True)
    request_activity_id = fields.Many2one('mail.activity')
    attachment_version_ids = fields.One2many('ir.attachment', 'document_version_id', string="Documents for version")
    # Illusion Folder
    is_illusion_folder = fields.Boolean("Is illusion folder")
    illusion_folder_id = fields.Many2one('document.workspace', "Illusion folder")
    is_illusion_active = fields.Boolean("Is illusion folder active", related='illusion_folder_id.active', store=True, readonly=True)
    request_date_range = fields.Integer(string="Request Date Range")
    document_count = fields.Integer(related='illusion_folder_id.document_count')
    count_file_size = fields.Float(related='illusion_folder_id.count_file_size')
    previous_workspace_before_trash_id = fields.Many2one('document.workspace')

    file_size = fields.Integer(compute="_compute_file_size", store=False)

    # team access right
    write_team_ids = fields.Many2many('document.team', 'document_document_write_team', string='Writable Teams',
                                      help="Teams can read, upload and edit its documents",
                                      default=lambda self: self._default_access_right("write_team_ids")
                                      )
    read_team_ids = fields.Many2many('document.team', 'document_document_read_team', string='Readable Teams',
                                     help="Teams can read only its documents",
                                     default=lambda self: self._default_access_right("read_team_ids")
                                     )
    specific_team_ids = fields.Many2many('document.team', 'document_document_specific_team', string='Teams Own Document Only',
                                         help="All members of teams can read, upload and edit its documents of which they are owner",
                                         default=lambda self: self._default_access_right("specific_team_ids")
                                         )
    all_readable_team_ids = fields.Many2many('document.team', 'document_document_all_readable_team', string='All Readable Teams',
                                             compute='_compute_all_readable_team_ids', store=True, recursive=True,
                                             help="Technical field to store all readable teams"
                                             )

    # user access right
    write_user_ids = fields.Many2many('res.users', 'document_document_write_user', string='Writable Users',
                                      help="Users can read, upload and edit its documents",
                                      default=lambda self: self._default_access_right("write_user_ids")
                                      )
    read_user_ids = fields.Many2many('res.users', 'document_document_read_user', string='Readable users',
                                     help="Users can read only its documents",
                                     default=lambda self: self._default_read_user_ids()
                                     )
    specific_user_ids = fields.Many2many('res.users', 'document_document_specific_user', string='Users Own Document Only',
                                         help="Users can read, upload and edit its documents of which they are owner",
                                         default=lambda self: self._default_access_right("specific_user_ids")
                                         )
    all_readable_user_ids = fields.Many2many('res.users', 'document_document_all_readable_user', string='All Readable Users',
                                             compute='_compute_all_readable_user_ids', store=True, recursive=True,
                                             help="Technical field to store all readable users"
                                             )

    # group access right
    write_group_ids = fields.Many2many('res.groups', 'document_document_write_group', string='Writable Groups',
                                       help="User groups can read, upload and edit its documents",
                                       default=lambda self: self._default_access_right("write_group_ids")
                                       )
    read_group_ids = fields.Many2many('res.groups', 'document_document_read_group', string='Readable Groups',
                                      help="User groups can read only its documents",
                                      default=lambda self: self._default_access_right("read_group_ids")
                                      )
    specific_group_ids = fields.Many2many('res.groups', 'document_document_specific_group', string='Groups Own Document Only',
                                          help="User groups can read, upload and edit its documents of which they are owner",
                                          default=lambda self: self._default_access_right("specific_group_ids")
                                          )
    all_readable_group_ids = fields.Many2many('res.groups', 'document_document_all_readable_group', string='All Readable Groups',
                                              compute='_compute_all_readable_group_ids', store=True, recursive=True,
                                              help="Technical field to store all readable groups"
                                              )

    user_can_write = fields.Boolean(string='Can Edit', compute='_compute_user_can_write')  # ACL-like
    user_can_read_data = fields.Boolean(string='Can Read Data', compute='_compute_user_can_read_data')  # ACL-like
    is_private = fields.Boolean(compute='_compute_is_private', store=True, tracking=True, string="Is Private", help="If enabled, the workspace will be private and only the user/team access it(group will be ignored)")

    document_user_access_ids = fields.One2many('document.user.access', 'document_id', string='Users Access')
    document_team_access_ids = fields.One2many('document.team.access', 'document_id', string='Teams Access')

    # Property fields

    document_properties = fields.Properties('Properties', definition="workspace_id.document_properties_definition", copy=True)
    workspace_properties = fields.Properties('Workspace Properties', compute='_compute_workspace_properties', definition_record="illusion_folder_id", definition_record_field="document_properties_definition")

    #    ooooooo  oooo   oooo  oooooooo8   ooooooo  oooo     oooo oooooooooo ooooo  oooo ooooooooooo
    #  o888   888o 8888o  88 o888     88 o888   888o 8888o   888   888    888 888    88  88  888  88
    #  888     888 88 888o88 888         888     888 88 888o8 88   888oooo88  888    88      888
    #  888o   o888 88   8888 888o     oo 888o   o888 88  888  88   888        888    88      888
    #    88ooo88  o88o    88  888oooo88    88ooo88  o88o  8  o88o o888o        888oo88      o888o

    @api.depends('write_team_ids', 'read_team_ids', 'specific_team_ids')
    def _compute_all_readable_team_ids(self):
        for r in self:
            r.all_readable_team_ids = r.write_team_ids | r.read_team_ids | r.specific_team_ids

    @api.depends('write_user_ids', 'read_user_ids', 'specific_user_ids')
    def _compute_all_readable_user_ids(self):
        for r in self:
            r.all_readable_user_ids = r.write_user_ids | r.read_user_ids | r.specific_user_ids

    @api.depends('write_group_ids', 'read_group_ids', 'specific_group_ids')
    def _compute_all_readable_group_ids(self):
        for r in self:
            r.all_readable_group_ids = r.write_group_ids | r.read_group_ids | r.specific_group_ids

    @api.depends('attachment_id', 'attachment_id.store_fname')
    def _compute_file_size(self):
        for record in self:
            if record.attachment_id and record.attachment_id.store_fname:
                attachment = record.attachment_id
                full_path = attachment._full_path(attachment.store_fname)
                try:
                    size = os.path.getsize(full_path)
                except (IOError, OSError):
                    size = 0
                record.file_size = size
            else:
                record.file_size = 0

    @api.depends_context('uid')
    @api.depends('workspace_id', 'illusion_folder_id', 'is_illusion_folder')
    def _compute_user_can_write(self):
        for rec in self:
            rec.user_can_write = rec._filter_access_rules('write') and True if not rec.is_illusion_folder else rec.illusion_folder_id.user_can_write

    @api.depends_context('uid')
    @api.depends('illusion_folder_id', 'attachment_id')
    def _compute_user_can_read_data(self):
        # get all accessible attachments once to improve performance
        accessible_attachments = self.env['ir.attachment']._filter_attachment_access(self.sudo().mapped('attachment_id').ids)
        for rec in self:
            rec.user_can_read_data = rec.attachment_id in accessible_attachments if not rec.is_illusion_folder and rec.type == 'binary' else True

    @api.depends('workspace_id')
    def _compute_is_private(self):
        """
            If the workspace is private, the document is also private
            Workspace update does not update the document private status, must update manually
        """
        for rec in self:
            rec.is_private = rec.workspace_id.is_private

    @api.depends('illusion_folder_id.document_properties')
    def _compute_workspace_properties(self):
        for rec in self:
            if rec.is_illusion_folder:
                # properties get from cache only contain key-value, not definition
                rec.workspace_properties = rec.illusion_folder_id._get_technical_document_properties()
            else:
                rec.workspace_properties = []

    def _get_document_qr_code_data(self):
        document_sudo = self.sudo()
        return {
            'name': document_sudo.name,
            'code': document_sudo.code or "",
            'folder': [document_sudo.workspace_id.id, document_sudo.workspace_id.name] or '',
            'date': fields.Date.context_today(self).strftime("%d/%m/%y")
        }

    def _get_qr_code_value(self):
        if self.is_illusion_folder:
            return self.illusion_folder_id._get_qr_code_value()
        # Tạo QR code với nội dung là giá trị của trường name
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        value = self._get_document_qr_code_data()
        qr.add_data(value)
        qr.make(fit=True)

        # Tạo ảnh QR code và lưu vào biến img
        img = qr.make_image(fill_color="black", back_color="white")

        # Lưu ảnh QR code vào trường qr_code dưới dạng binary data
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        return base64.b64encode(buffer.getvalue())

    @api.depends('document_log_ids')
    def _compute_count_download(self):
        for rec in self:
            rec.count_download = len(rec.document_log_ids.filtered(lambda l: l.ttype == "download"))

    @api.depends('illusion_folder_id','illusion_folder_id.name','illusion_folder_id.code')
    @api.depends_context('lang')
    def _compute_display_name(self):
        for rec in self:
            if rec.illusion_folder_id:
                rec.display_name = rec.illusion_folder_id.name
            else:
                rec.display_name = rec.name

    @api.depends('attachment_id.type', 'url', 'attachment_id.document_id', 'is_illusion_folder')
    def _compute_type(self):
        for r in self:
            r.type = 'empty'
            if r.is_illusion_folder:
                r.type = 'folder'
            elif r.attachment_id and r.attachment_id.document_id and r.attachment_ids:
                r.type = 'group'
            elif r.url:
                r.type = 'url'
            elif r.attachment_id:
                r.type = r.attachment_id.type

    @api.depends('workspace_id.action_ids')
    def _compute_action_ids(self):
        # TODOs: Consider performance improvements when opening the Documents root menu
        # If there are many documents it will be a problem
        for r in self:
            workspace_id = r.workspace_id._filter_access_rules('read')
            r.action_ids = workspace_id and workspace_id.action_ids.filtered(
                lambda a:
                (not a.included_tag_ids or any([tag in a.included_tag_ids for tag in r.tag_ids]))
                and (not a.excluded_tag_ids or all([tag not in a.excluded_tag_ids for tag in r.tag_ids]))
                and (not a.owner_id or r.owner_id == a.owner_id)
                and (not a.condition_type == 'domain' or not a.domain or (a.domain and r in self.search(ast.literal_eval(a.domain))))
            ) or False

    @api.depends('type', 'url')
    def _compute_ytb_video_id(self):
        for r in self:
            if r.type == 'url' and r.url:
                r.ytb_video_id = self._extract_youtube_video_id(r.url)
            else:
                r.ytb_video_id = None

    # implement in lower level module
    @api.depends('mimetype')
    def _compute_previewable_with_pdf(self):
        for rec in self:
            rec.previewable_with_pdf = False

    @api.model_create_multi
    def create(self, vals_list):
        """
        We need create attachment before create document. So datas in vals_list must be included some information
        to create attachment, Ex.: datas, name, mimetype.
        """
        for vals in vals_list:
            if not vals.get('attachment_id', False) and 'datas' in vals:
                attachment_vals = self._prepare_attachment_vals(vals)
                if bool(attachment_vals):
                    attachment = self.env['ir.attachment'].create(attachment_vals)
                    vals['attachment_id'] = attachment.id
                    # remove datas and mimetype from vals to avoid inverse that slowdown the creation
                    vals.pop('datas')
                    if 'mimetype' in vals:
                        vals.pop('mimetype')
            # load default access from workspace
            if 'workspace_id' in vals:
                workspace_id = vals.get('workspace_id')
                workspace = self.env['document.workspace'].browse(workspace_id)._filter_access_rules('write')
                if workspace:
                    access_data = workspace.sudo()._get_new_overall_access_data()
                    vals.update(access_data)
        documents = super(DocumentDocument, self).create(vals_list)

        # attachments that are not link to any other model record should have the document as their res_id
        for document in documents:
            # document._after_create_document_process(vals_list)
            if document.attachment_id.res_model == 'document.document' and not document.attachment_id.res_id:
                document.attachment_id.res_id = document.id
        return documents

    def write(self, vals):
        # TODO: check access right when move
        # if vals.get('folder_id') and not self.env.is_superuser():
        #     folder = self.env['document.workspace'].browse(vals.get('folder_id'))
        #     if not folder.has_write_access:
        #         raise AccessError(_("You don't have the right to move documents to that workspace."))
        attachment_id = vals.get('attachment_id')
        if attachment_id:
            self.ensure_one()
        workspaces_to_recompute_properties = self.env['document.workspace']
        has_update_workspace_properties = 'workspace_properties' in vals

        for record in self:
            if record.type == 'empty' and ('datas' in vals or 'url' in vals):
                body = _("Document Request: %s Uploaded by: %s", record.name, self.env.user.name)
                record.with_context(no_document=True).message_post(body=body)

            if record.attachment_id:
                # versioning
                if attachment_id:
                    if attachment_id in record.all_attachment_ids.ids:
                        record.all_attachment_ids = [(3, attachment_id, False)]
                    record.all_attachment_ids = [(4, record.attachment_id.id, False)]
                if 'datas' in vals:
                    old_attachment = record.attachment_id.with_context(no_document=True).copy()
                    # removes the link between the old attachment and the record.
                    old_attachment.write({
                        'res_model': 'document.document',
                        'res_id': record.id,
                    })
                    record.all_attachment_ids = [(4, old_attachment.id, False)]
            elif vals.get('datas') and not vals.get('attachment_id'):
                res_model = vals.get('res_model', record.res_model or 'document.document')
                res_id = vals.get('res_id') if vals.get('res_model') else record.res_id if record.res_model else record.id
                if res_model and res_model != 'document.document' and not self.env[res_model].browse(res_id).exists():
                    record.res_model = res_model = 'document.document'
                    record.res_id = res_id = record.id
                attachment = self.env['ir.attachment'].with_context(no_document=True).create({
                    'name': vals.get('name', record.name),
                    'res_model': res_model,
                    'res_id': res_id
                })
                record.attachment_id = attachment.id
                record.with_context(no_document=True)._process_activities(attachment.id)
            if has_update_workspace_properties and record.is_illusion_folder:
                for definition in vals['workspace_properties']:
                    if definition.get('definition_changed') and definition['name'] not in record.illusion_folder_id.document_properties_definition:
                        workspaces_to_recompute_properties |= record.illusion_folder_id

        # pops the datas and/or the mimetype key(s) to explicitly write them in batch on the ir.attachment
        # so the mimetype is properly set. The reason was because the related keys are not written in batch
        # and because mimetype is readonly on `ir.attachment` (which prevents writing through the related).
        attachment_dict = {key: vals.pop(key) for key in ['datas'] if key in vals}
        write_result = super(DocumentDocument, self).write(vals)

        if 'attachment_id' in vals:
            self.attachment_id.check('read')

        self.filtered(lambda rec: rec.is_illusion_folder)._sync_to_illusion_folder(vals)

        if attachment_dict:
            if 'mimetype' in vals:
                attachment_dict['mimetype'] = vals['mimetype']
            self.mapped('attachment_id').write(attachment_dict)

        if workspaces_to_recompute_properties:
            workspaces_to_recompute_properties._update_workspace_properties()

        return write_result

    def _sync_to_illusion_folder(self, vals):
        sync_data = self._get_data_sync_to_illusion_folder(vals)
        if sync_data:
            self.mapped('illusion_folder_id').sudo().write(sync_data)

    def _get_data_sync_to_illusion_folder(self, vals):
        sync_data = {}
        if 'name' in vals:
            sync_data['name'] = vals['name']
        if 'workspace_properties' in vals:
            sync_data['document_properties'] = vals['workspace_properties']
        return sync_data

    def unlink(self):
        for rec in self:
            # if not rec.folder_id.is_trash and not rec.is_illusion_folder:
            #     raise UserError(_('You cannot delete files directly, you need to put them in the trash first'))
            # document_log_unlink = self.env['document.log'].sudo().delete_log(rec)
            if not self._context.get('sync_illusion'):
                rec.illusion_folder_id.with_context(sync_illusion=True).exists().unlink()
        return super(DocumentDocument, self).unlink()

    @api.constrains('name', 'workspace_id')
    def _check_unique_name(self):
        read_group_res = self.with_context(active_test=False)._read_group(
            [
                ('workspace_id', 'in', self.workspace_id.ids),
                ('workspace_id.unique_doc_name', '=', True)
            ],
            ['workspace_id', 'name'],
            ['__count']
        )
        msgs = []
        for workspace_id, name, count in read_group_res:
            if count > 1:
                msgs.append(_("The workspace '%s' already contains a document named '%s'") % (workspace_id.display_name, name))
        if msgs:
            raise ValidationError('\n'.join(msgs))

    @api.model
    def _prepare_attachment_vals(self, vals):
        """
        Hook method to prepare attachment values
        """
        if not vals.get('datas'):
            return {}
        res = {
            'name': vals.get('name', 'unnamed'),
            'mimetype': vals.get('mimetype', 'application/octet-stream'),
            'datas': vals['datas'],
            'res_model': self._name,
        }
        return res

    def _prepare_upload_document_value(self, name, mimetype, datas, workspace_id, kwargs=None):
        """
        Hook method to prepare document value from upload view. It called from controller
        """
        res = {
            'name': name,
            'mimetype': mimetype,
            'datas': datas,
            'workspace_id': workspace_id,
        }
        return res

    def _after_create_document_process(self, vals_list):
        self._load_workspace_access()

    def _load_workspace_access(self):
        access_data = self.workspace_id._get_new_overall_access_data()
        self.write(access_data)

    def update_schedule_activity(self, action):
        if not action.document_activity_due_date_type or not action.document_activity_due_date:
            due_date = None
        if action.document_activity_due_date_type == 'day':
            due_date = relativedelta(days=action.document_activity_due_date)
        elif action.document_activity_due_date_type == 'week':
            due_date = relativedelta(weeks=action.document_activity_due_date)
        elif action.document_activity_due_date_type == 'month':
            due_date = relativedelta(months=action.document_activity_due_date)

        for r in self:
            activities = r.activity_search(['xb_document_base.mail_activity_type_data_to_review'])
            if action.create_document_activity:
                if action.done_document_activity:
                    activities.action_done()
                r.sudo().activity_schedule(
                    summary=action.document_activity_summary,
                    date_deadline=fields.Datetime.today() + due_date if due_date else None,
                    activity_type_id=action.document_activity_type_id.id,
                    note=action.document_activity_note,
                    user_id=action.document_activity_user_id.id,
                )
            elif action.done_document_activity:
                activities.action_done()

    @api.model
    def _extract_youtube_video_id(self, url):
        """
            Returns Video_ID extracting from the given url of Youtube
            Examples:
            - http://youtu.be/SnM0X3VpUBU
            - http://www.youtube.com/watch?v=SnM0X3VpUBU&feature=feedu
            - http://www.youtube.com/embed/SnM0X3VpUBU
            - http://www.youtube.com/v/SnM0X3VpUBU?version=3&amp;hl=en_US
        """
        regex = r'^((?:https?:)?\/\/)?((?:www|m)\.)?((?:youtube\.com|youtu.be))(\/(?:[\w\-]+\?v=|embed\/|v\/)?)([\w\-]+)(\S+)?$'
        match = re.match(regex, url)
        if not match:
            return None
        if url.startswith(('youtu', 'www')):
            url = 'http://' + url
        query = urlparse(url)
        if 'youtube' in query.hostname:
            if query.path == '/watch':
                return parse_qs(query.query)['v'][0]
            elif query.path.startswith(('/embed/', '/v/')):
                return query.path.split('/')[2]
        elif 'youtu.be' in query.hostname:
            return query.path[1:]
        else:
            return None

    def open_resource_record(self):
        self.ensure_one()
        if self.type == 'url':
            return {
                "type": "ir.actions.act_url",
                "url": self.url,
                "target": "_blank"
            }
        return {
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': self.res_model,
            'res_id': self.res_id,
            'target': 'current',
        }

    def _mail_track(self, tracked_fields, initial_values):
        # Reference: https://github.com/odoo/odoo/pull/82189
        changes, tracking_value_ids = super()._mail_track(tracked_fields, initial_values)
        # Many2many tracking
        if len(changes) > len(tracking_value_ids):
            for changed_field in changes:
                if tracked_fields[changed_field]['type'] in ['one2many', 'many2many']:
                    field = self.env['ir.model.fields']._get(self._name, changed_field)
                    vals = {
                        'field': field.id,
                        'field_desc': field.field_description,
                        'field_type': field.ttype,
                        'tracking_sequence': field.tracking,
                        'old_value_char': ', '.join(initial_values[changed_field].mapped('name')),
                        'new_value_char': ', '.join(self[changed_field].mapped('name')),
                    }
                    tracking_value_ids.append(Command.create(vals))
        return changes, tracking_value_ids

    @api.model
    def search_panel_select_range(self, field_name, **kwargs):
        trash_workspace_id = self.env['ir.model.data']._xmlid_to_res_id('xb_document_base.document_workspace_trash')
        panel_workspace_domain = [('is_template', '=', False), ('id', '!=', trash_workspace_id)]
        if field_name == 'workspace_id':
            branches_workspace_domain = panel_workspace_domain + [('parent_id', '!=', False)]
            kwargs['comodel_domain'] = expression.AND([kwargs.get('comodel_domain', []), branches_workspace_domain])
            # enable_counters use to force a reload of the sections(enabled in search view)
            # we dont need count number of documents in workspace
            kwargs['enable_counters'] = False
        result = super(DocumentDocument, self.with_context(workspace_search_panel=True)).search_panel_select_range(field_name, **kwargs)
        if field_name == 'workspace_id':
            workspaceModel = self.env['document.workspace']
            for v in result['values']:
                v['can_write'] = workspaceModel.browse(v['id']).user_can_write
            # append root workspaces
            roots_workspace_domain = panel_workspace_domain + [('parent_id', '=', False)]
            roots_workspace = self.env['document.workspace'].search_read(roots_workspace_domain, ['id', 'display_name', 'parent_id', 'user_can_write'])
            for workspace in roots_workspace:
                workspace['can_write'] = workspace['user_can_write']
            result['values'] = roots_workspace + result['values']
            if self.user_has_groups('xb_document_base.document_group_user'):
                result['values'].append({'id': trash_workspace_id, 'is_trash': True, 'display_name': _("TRASH"), 'parent_id': False, 'can_write': False})
        return result

    @api.model
    def _search_panel_sanitized_parent_hierarchy(self, records, parent_name, ids):
        if self._context.get('workspace_search_panel'):
            return records
        return super(DocumentDocument, self)._search_panel_sanitized_parent_hierarchy(records, parent_name, ids)

    # -----------------------------------------------------------------------------------
    #  UTILITY
    # -----------------------------------------------------------------------------------

    @api.model
    def _get_share_readable_fields(self):
        return ['id', 'owner_id', 'create_date', 'create_uid', 'write_date', 'write_uid', 'name', 'mimetype', 'attachment_id', 'ytb_video_id', 'type', 'url']

    def _default_read_user_ids(self):
        workspace = self.env['document.workspace'].search([('id', '=', self.env.context.get('parent_workspace_id', False))])
        return workspace['read_user_ids'] + self.env.user

    def _default_access_right(self, field):
        # get default access from workspace
        workspace = self.env['document.workspace'].search([('id', '=', self.env.context.get('parent_workspace_id', False))])
        if workspace:
            return workspace[field]
        return False

    def _process_activities(self, attachment_id):
        self.ensure_one()
        if attachment_id and self.request_activity_id:
            feedback = _("Document Request: %s Uploaded by: %s", self.name, self.env.user.name)
            self.request_activity_id.action_feedback(feedback=feedback, attachment_ids=[attachment_id])

    def _prepare_document_code(self):
        return self.workspace_id and self.workspace_id._generate_document_code(self) or ""

    def _update_document_code(self):
        self.write({
            'code': self._prepare_document_code()
        })

    def _update_main_attachment(self):
        for doc in self:
            if doc.type == 'group':
                # compute the fields that depend on datas
                value = doc.with_context(bin_size=False)._get_main_attachment_datas()
                bin_data = base64.b64decode(value) if value else b''
                vals = {
                    'file_size': len(bin_data),
                    'checksum': doc.attachment_id._compute_checksum(bin_data),
                    'index_content': doc.attachment_id._index(bin_data, doc.name, 'application/zip'),
                    'store_fname': False,
                    'db_datas': False,
                }
                if value and doc.attachment_id._storage() != 'db':
                    # save it to the filestore
                    vals['store_fname'] = doc.attachment_id._file_write(value, vals['checksum'])
                    vals['db_datas'] = False
                doc.attachment_id.write(vals)

    def _get_main_attachment_datas(self):
        if self._context.get('bin_size'):
            size = 0
            for attachment in self.attachment_ids:
                if attachment.store_fname:
                    full_path = attachment._full_path(attachment.store_fname)
                    s = 0
                    try:
                        s = os.path.getsize(full_path)
                    except (IOError, OSError):
                        _logger.info("_get_main_attachment_datas get size of %s", full_path, exc_info=True)
                    size += s
                else:
                    size += len(attachment.db_datas or '')
            return human_size(size)
        else:
            stream = BytesIO()
            try:
                missing_datas = []
                seen = set()
                with zipfile.ZipFile(stream, 'w') as doc_zip:
                    for attachment in self.attachment_ids.with_context(bin_size=False):
                        if not attachment.datas:
                            missing_datas.append(attachment.name)
                            continue
                        filename = attachment.datas_fname or attachment.name
                        if filename in seen:
                            new_name = filename
                            (name, ext) = os.path.splitext(filename)
                            counter = 1
                            while new_name in seen:
                                new_name = '%s_%02d.%s' % (name, counter, ext)
                                counter += 1
                            filename = new_name
                        seen.add(filename)
                        doc_zip.writestr(filename, base64.b64decode(attachment.datas),
                                        compress_type=zipfile.ZIP_DEFLATED)
                    if missing_datas:
                        # prepend
                        missing_datas.insert(0, _('Missing attachments: '))
                        doc_zip.writestr('$missing_datas.txt', '\n'.join(missing_datas).encode('utf-8'), compress_type=zipfile.ZIP_DEFLATED)
            except zipfile.BadZipfile:
                _logger.exception("BadZipfile exception")
            return base64.b64encode(stream.getvalue())

    def _remove_documents(self):
        folders = self.filtered(lambda x: x.is_illusion_folder)
        trash_workspace_id = self.env['ir.model.data']._xmlid_to_res_id('xb_document_base.document_workspace_trash')
        for f in folders:
            if f.is_illusion_active:
                f.write({'is_illusion_active': False})
                # write without sync anything
                f_sudo = f.sudo()
                f_workspace_id = f_sudo.workspace_id
                f_sudo._write({
                    'previous_workspace_before_trash_id': f_workspace_id.id,
                    'workspace_id': trash_workspace_id
                })
                f_sudo.illusion_folder_id._write({
                    'parent_id': trash_workspace_id,
                    'active': False
                })
                f_workspace_id._message_log(body=Markup(_('<p>Folder <b>%s</b> moved to trash</p>', f_sudo.name)))
            else:
                f_name = f.name
                f_workspace_id = f.previous_workspace_before_trash_id
                f.unlink()
                f_workspace_id.sudo()._message_log(body=Markup(_('<p>Folder <b>%s</b> has been deleted</p>', f_name)))

        for d in self - folders:
            if d.active:
                d.write({'active': False})
                # write without sync anything
                d_sudo = d.sudo()
                d_workspace_id = d_sudo.workspace_id
                d_sudo._write({
                    'previous_workspace_before_trash_id': d_workspace_id.id,
                    'workspace_id': trash_workspace_id
                })
                d_workspace_id._message_log(body=Markup(_('<p>Document <b>%s</b> moved to trash</p>', d_sudo.name)))
            else:
                d_name = d.name
                d_workspace_id = d.previous_workspace_before_trash_id
                d.unlink()
                d_workspace_id.sudo()._message_log(body=Markup(_('<p>Document <b>%s</b> has been deleted</p>', d_name)))

    def _restore_documents(self):
        trash_workspace_id = self.env['ir.model.data']._xmlid_to_res_id('xb_document_base.document_workspace_trash')
        folders = self.filtered(lambda x: x.is_illusion_folder)
        for f in folders:
            f_sudo = f.sudo()
            # not trash, go next
            if f_sudo.workspace_id.id != trash_workspace_id:
                continue
            previous_workspace_before_trash_id = f_sudo.previous_workspace_before_trash_id
            f.write({'is_illusion_active': True})
            # write without sync anything
            f_sudo._write({
                'workspace_id': previous_workspace_before_trash_id.id
            })
            f_sudo.illusion_folder_id._write({
                'parent_id': previous_workspace_before_trash_id.id,
                'active': True
            })
            previous_workspace_before_trash_id._message_log(body=Markup(_('<p>Folder <b>%s</b> restored</p>', f_sudo.name)))
        for d in self - folders:
            # not trash, go next
            d_sudo = d.sudo()
            if d_sudo.workspace_id.id != trash_workspace_id:
                continue
            previous_workspace_before_trash_id = d_sudo.previous_workspace_before_trash_id
            d.write({'active': True})
            # write without sync anything
            d_sudo._write({
                'workspace_id': previous_workspace_before_trash_id.id
            })
            previous_workspace_before_trash_id._message_log(body=Markup(_('<p>Document <b>%s</b> restored</p>', d_sudo.name)))

    #        o       oooooooo8 ooooooooooo ooooo  ooooooo  oooo   oooo oooooooo8
    #       888    o888     88 88  888  88  888 o888   888o 8888o  88 888
    #      8  88   888             888      888 888     888 88 888o88  888oooooo
    #     8oooo88  888o     oo     888      888 888o   o888 88   8888         888
    #   o88o  o888o 888oooo88     o888o    o888o  88ooo88  o88o    88 o88oooo888

    def toggle_lock(self):
        """
        sets a lock user, the lock user is the user who locks a file for themselves, preventing data replacement
        and archive (therefore deletion) for any user but himself.

        Members of the group group_document_manager and the superuser can unlock the file regardless.
        """
        self.ensure_one()
        if self.lock_uid:
            if self.env.user == self.lock_uid or self.env.is_admin() or self.user_has_groups(
                    'xb_document_base.document_group_manager'):
                self.lock_uid = False
        else:
            self.lock_uid = self.env.uid

    def open_file(self):
        return {
            'name': _('Document'),
            'res_model': 'document.document',
            'res_id': self.id,
            'type': 'ir.actions.act_window',
            'views': [[False, 'form']],
        }

    def action_grant_access_permissions(self):
        self.ensure_one()
        form_view = self.env.ref('xb_document_base.document_document_view_form_access_permission')
        return {
            'type': 'ir.actions.act_window',
            'name': self.name,
            'target': 'new',
            'res_model': 'document.document',
            'res_id': self.id,
            'views': [[form_view.id, 'form']],
        }

    def action_put_to_private_document(self):
        self.ensure_one()
        self.write({'is_private': True})
        return {
            'type': 'ir.actions.client',
            'tag': 'soft_reload',
        }

    def action_put_to_normal_document(self):
        self.ensure_one()
        self.write({'is_private': False})
        return {
            'type': 'ir.actions.client',
            'tag': 'soft_reload',
        }