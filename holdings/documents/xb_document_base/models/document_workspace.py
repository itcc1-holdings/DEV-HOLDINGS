import re
import logging
import qrcode
import base64
from io import BytesIO
from psycopg2 import sql
from odoo import fields, models, api, _
from odoo.tools.safe_eval import safe_eval
from odoo.tools import split_every
from ast import literal_eval
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)



class DocumentWorkspace(models.Model):
    _name = 'document.workspace'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _parent_name = "parent_id"
    _parent_store = True
    _description = "Document Workspace"
    _modifier_sync_access_fields = [
            'write_team_ids',
            'read_team_ids',
            'write_user_ids',
            'read_user_ids',
            'write_group_ids',
            'read_group_ids',
        ]
    _sync_illusion_document_access_fields = [
            'write_team_ids',
            'read_team_ids',
            'specific_team_ids',
            'write_user_ids',
            'read_user_ids',
            'specific_user_ids',
            'write_group_ids',
            'read_group_ids',
            'specific_group_ids',
        ]

    def _default_read_user_ids(self):
        workspace = self.env['document.workspace'].search([('id', '=', self.env.context.get('parent_workspace_id', False))])
        return workspace['read_user_ids'] + self.env.user

    name = fields.Char(string='Name', required=True, tracking=True, translate=True)
    complete_name = fields.Char(string='Complete Name', compute='_compute_complete_name', store=True, precompute=True, recursive=True)
    parent_id = fields.Many2one('document.workspace', 'Parent Workspace', index=True, ondelete='cascade', tracking=True,
                                readonly=False)
    parent_path = fields.Char(string='Parent Path', index=True, unaccent=False)
    child_ids = fields.One2many('document.workspace', 'parent_id', 'Child Workspaces')
    recursive_child_ids = fields.Many2many('document.workspace', 'recursive_document_workspace', 'parent_id', 'child_id',
                                           string='Recursive Child Workspaces', compute='_compute_recursive_child_ids', recursive=True, store=True)
    action_ids = fields.Many2many('document.action', string='Actions')
    tag_ids = fields.Many2many('document.tag', string='Tags')
    company_id = fields.Many2one('res.company', 'Company', help="For multi company", tracking=True,
                                 default=lambda self: self.env.company)
    description = fields.Text(string='Description', help="Can be used to show tooltip on some views")
    unique_doc_name = fields.Boolean(string='Document Unique Name',
                                     help="If enabled, a new document uploaded into this workspace will be checked if "
                                          "its name violates unique rule. In other words, documents in this workspace must have different names",
                                     default=lambda self: self.env.company.unique_doc_name)
    active = fields.Boolean(string='Active', default=True)

    # team access right
    write_team_ids = fields.Many2many('document.team', 'document_workspace_write_team', string='Writable Teams',
                                      help="Teams can read, upload and edit its documents",
                                      default=lambda self: self._default_access_right("write_team_ids")
                                      )
    read_team_ids = fields.Many2many('document.team', 'document_workspace_read_team', string='Readable Teams',
                                     help="Teams can read only its documents",
                                     default=lambda self: self._default_access_right("read_team_ids")
                                     )
    specific_team_ids = fields.Many2many('document.team', 'document_workspace_specific_team', string='Teams Own Document Only',
                                         help="All members of teams can read, upload and edit its documents of which they are owner",
                                         default=lambda self: self._default_access_right("specific_team_ids")
                                         )
    all_readable_team_ids = fields.Many2many('document.team', 'document_workspace_all_readable_team', string='All Readable Teams',
                                             compute='_compute_all_readable_team_ids', store=True, recursive=True,
                                             help="Technical field to store all readable teams"
                                             )

    # user access right
    write_user_ids = fields.Many2many('res.users', 'document_workspace_write_user', string='Writable Users',
                                      help="Users can read, upload and edit its documents",
                                      default=lambda self: self._default_access_right("write_user_ids")
                                      )
    read_user_ids = fields.Many2many('res.users', 'document_workspace_read_user', string='Readable users',
                                     help="Users can read only its documents",
                                     default=lambda self: self._default_read_user_ids()
                                     )
    specific_user_ids = fields.Many2many('res.users', 'document_workspace_specific_user', string='Users Own Document Only',
                                         help="Users can read, upload and edit its documents of which they are owner",
                                         default=lambda self: self._default_access_right("specific_user_ids")
                                         )
    all_readable_user_ids = fields.Many2many('res.users', 'document_workspace_all_readable_user', string='All Readable Users',
                                             compute='_compute_all_readable_user_ids', store=True, recursive=True,
                                             help="Technical field to store all readable users"
                                             )

    # group access right
    write_group_ids = fields.Many2many('res.groups', 'document_workspace_write_group', string='Writable Groups',
                                       help="User groups can read, upload and edit its documents",
                                       default=lambda self: self._default_access_right("write_group_ids")
                                       )
    read_group_ids = fields.Many2many('res.groups', 'document_workspace_read_group', string='Readable Groups',
                                      help="User groups can read only its documents",
                                      default=lambda self: self._default_access_right("read_group_ids")
                                      )
    specific_group_ids = fields.Many2many('res.groups', 'document_workspace_specific_group', string='Groups Own Document Only',
                                          help="User groups can read, upload and edit its documents of which they are owner",
                                          default=lambda self: self._default_access_right("specific_group_ids")
                                          )
    all_readable_group_ids = fields.Many2many('res.groups', 'document_workspace_all_readable_group', string='All Readable Groups',
                                              compute='_compute_all_readable_group_ids', store=True, recursive=True,
                                              help="Technical field to store all readable groups"
                                              )

    user_can_write = fields.Boolean(string='Can Edit', compute='_compute_user_can_write')  # ACL-like

    document_user_access_ids = fields.One2many('document.user.access', 'workspace_id', string='Users Access')
    document_team_access_ids = fields.One2many('document.team.access', 'workspace_id', string='Teams Access')

    document_ids = fields.One2many('document.document', 'workspace_id', string='Documents')
    is_trash = fields.Boolean(string="Is Trash")
    is_private = fields.Boolean(string="Is Private", default=False, help="If enabled, the workspace will be private and only the user/team access it(group will be ignored)")

    code = fields.Char(string='Code', tracking=True)
    document_code_template = fields.Char(string="Document Code Template")
    sequence_id = fields.Many2one('ir.sequence', string='Index Sequence')
    use_code_template = fields.Boolean(default=False)
    is_template = fields.Boolean(string="Is Template")
    count_file_size = fields.Float(compute='_compute_document_count')
    # One2One
    illusion_document_id = fields.Many2one('document.document', string="Illusion Document")
    owner_id = fields.Many2one('res.users', string="Owner", compute='_compute_owner_id', inverse='_inverse_owner_id', store=True)
    path = fields.Char(string='Path', compute='_compute_path', store=True, compute_sudo=True, recursive=True)
    children_folder_count = fields.Integer(compute='_compute_children_folder_count')
    document_count = fields.Integer('Document Count', compute='_compute_document_count')
    previous_workspace_before_trash_id = fields.Many2one('document.workspace')
    # Property fields
    document_properties_definition = fields.PropertiesDefinition('Document Item Properties', compute='_compute_document_properties_definition', inverse='_inverse_document_properties_definition', store=True, precompute=True, recursive=True)
    # NOTE: Definition must follow rule "<record_field_name>.<definition_field_name>".
    # so a field reference to the workspace itself is required to make it work.
    self_reference_id = fields.Many2one('document.workspace', string="Self Reference", compute='_compute_self_reference_id')
    document_properties = fields.Properties('Properties', definition="self_reference_id.document_properties_definition", copy=True)

    @api.depends_context('uid')
    @api.depends('parent_id')
    def _compute_user_can_write(self):
        can_writes = self.filtered(lambda rec: not isinstance(rec.id, models.NewId))._filter_access_rules('write')
        for rec in self:
            if isinstance(rec.id, models.NewId):
                rec.user_can_write = True
            else:
                rec.user_can_write = rec in can_writes

    def _compute_self_reference_id(self):
        for rec in self:
            rec.self_reference_id = rec

    @api.depends('name', 'parent_id.path')
    def _compute_path(self):
        for folder in self:
            if folder.parent_id:
                folder.path = f"{folder.parent_id.path} / {folder.name}"
            else:
                folder.path = folder.name

    @api.depends('illusion_document_id.owner_id')
    def _compute_owner_id(self):
        for folder in self:
            if folder.illusion_document_id:
                folder.owner_id = folder.illusion_document_id.owner_id

    def _inverse_owner_id(self):
        for folder in self:
            if folder.illusion_document_id:
                folder.illusion_document_id.owner_id = folder.owner_id

    @api.depends('document_ids')
    def _compute_document_count(self):
        for record in self:
            docs = self.env['document.document'].search([('workspace_id', 'child_of', record.id)])
            document_count = len(docs)
            record.document_count = document_count
            count_file_size = round(sum(doc.sudo().file_size / 1048576 for doc in docs), 2)  # Chuyển đổi sang MB và làm tròn 2 chữ số thập phân
            record.count_file_size = count_file_size
            if record.is_template:
                record.document_count = len(self.env['document.document'].search([
                    ('active','=',False),
                    ('is_template','=',True),
                    ('workspace_id', 'child_of', record.id)]))
                record.count_file_size = 0

    @api.depends('child_ids')
    def _compute_children_folder_count(self):
        for record in self:
            children_folder_count = len(record.child_ids)
            if record.is_template:
                children_folder_count = len(self.env['document.workspace'].search([
                    ('active', '=', False),
                    ('is_template', '=', True),
                    ('parent_id', '=', record.id)]))
            record.children_folder_count = children_folder_count

    @api.onchange('is_template')
    def _onchange_is_template(self):
        result = {}
        if self.is_template:
            if 'domain' not in result:
                result['domain'] = {}
            result['domain']['parent_id'] = [('active','=',False),('is_template','=',True)]
        return result

    @api.depends('parent_id.document_properties_definition')
    def _compute_document_properties_definition(self):
        for workspace in self:
            if workspace.parent_id.document_properties_definition:
                workspace.document_properties_definition = workspace.parent_id.document_properties_definition

    def _get_technical_document_properties(self):
        # NOTE: use sudo to improve performance issues
        read_data = self.sudo().read(['document_properties'])
        return read_data[0]['document_properties'] if read_data else []

    def _inverse_document_properties_definition(self):
        if not self._context.get('no_update_workspace_properties', False):
            for workspace in self:
                workspace._update_workspace_properties()

    def _initialize_workspace_properties(self):
        if not self._context.get('no_update_workspace_properties', False):
            self._fields['document_properties']._compute(self)

    def _update_workspace_properties(self):
        # NOTE: update with sql or other solution for better performance in case of large data?
        document_properties_field = self.document_ids._fields['document_properties']
        workspace_properties_field = self._fields['document_properties']
        for workspace in self:
            document_properties_field._compute(workspace.document_ids)
            for workspace_ids in split_every(10, workspace.recursive_child_ids.ids):
                workspaces = self.browse(workspace_ids)
                workspace_properties_field._compute(workspaces)
                for child_workspace in workspaces:
                    document_properties_field._compute(child_workspace.document_ids)
                self.env.cr.commit()

    # -----------------------------------------------------------------------------------
    #  CRUD
    # -----------------------------------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # load default access from workspace
            if 'parent_id' in vals:
                workspace_id = vals.get('parent_id')
                workspace = self.env['document.workspace'].browse(workspace_id)
                if workspace.user_can_write:
                    access_data = workspace.sudo()._get_new_overall_access_data()
                    vals.update(access_data)
        new_folders = super(DocumentWorkspace, self).create(vals_list)
        for new_folder in new_folders:
            new_folder._after_create_folder_process(vals_list)
        return new_folders

    def unlink(self):
        for rec in self:
            log = self.env['document.log'].sudo().create({
                "name": _("The folder %s has been deleted by %s") % (rec.name, self.env.user.name),
                "ttype": "delete",
                "user_id": self.env.user.id
            })
            if not self._context.get('sync_illusion'):
                rec.illusion_document_id.with_context(sync_illusion=True).exists().unlink()
            # rec.with_context(active_test=False).document_ids.unlink()
        return super(DocumentWorkspace, self).unlink()

    def write(self, vals):
        access_maps = {}
        # check if changes in access
        access_fields_changes = set(self._modifier_sync_access_fields).intersection(vals.keys())
        for access_field in access_fields_changes:
            for workspace in self:
                if workspace.id not in access_maps:
                    access_maps[workspace.id] = {}
                access_maps[workspace.id][access_field] = workspace[access_field].ids
        result = super(DocumentWorkspace, self).write(vals)
        for rec in self:
            rec._sync_children_access_info(access_maps.get(rec.id, {}))
            rec._after_write_folder_process(vals)
        return result

    # -----------------------------------------------------------------------------------
    #  UTILITY
    # -----------------------------------------------------------------------------------

    def _get_qr_code_value(self):
        # Tạo QR code với nội dung là giá trị của trường name
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        value = {
            'id': self.id,
            'name': self.name,
            'count children folder': self.children_folder_count,
            'count document': self.document_count,
            'date': fields.Date.context_today(self).strftime("%d/%m/%y")
        }
        qr.add_data(value)
        qr.make(fit=True)

        # Tạo ảnh QR code và lưu vào biến img
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Lưu ảnh QR code vào trường qr_code dưới dạng binary data
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        return base64.b64encode(buffer.getvalue())

    def _sync_children_access_info(self, old_access_maps={}):
        if not old_access_maps:
            return
        # actual_add_access = {}
        # actual_remove_access = {}
        actual_apply_change_child_access = {}
        for field_name, val in old_access_maps.items():
            set_old_access = set(val)
            set_new_access = set(self[field_name].ids)
            # access added = new - old
            added_access = set_new_access - set_old_access
            # access removed = old - new
            removed_access = set_old_access - set_new_access
            # update added and removed
            actual_apply_change_child_access[field_name] = [(4, _id) for _id in added_access] + [(3, _id) for _id in removed_access]
        if actual_apply_change_child_access:
            self.document_ids._filter_access_rules('write').filtered_domain([('is_illusion_folder', '=', False)]).write(actual_apply_change_child_access)
            self.child_ids._filter_access_rules('write').write(actual_apply_change_child_access)

    def name_get(self):
        name_array = []
        for record in self:
            if record.parent_id:
                name_array.append((record.id, "%s / %s" % (record.sudo().parent_id.name, record.name)))
            else:
                name_array.append((record.id, record.name))
        return name_array

    def _toggle_active_folder(self, vals):
        if self._context.get('no_update_folder', False):
            return
        if 'active' in vals:
            documents = self.env['document.document'].with_context(active_test=False).search([
                ('workspace_id', 'child_of', self.id),
                ('is_illusion_folder', '=', False)
                ])
            folders = self.env['document.workspace'].with_context(active_test=False).search([
                ('parent_id', 'child_of', self.id),
                ('id', '!=', self.id)])
            folders.with_context(no_update_folder=True).write({
                    'active': vals['active'],
                })
            documents.write({
                'active': vals['active'],
            })

    def _after_write_folder_process(self, vals):
        self._toggle_active_folder(vals)
        self._sync_illusion_document()
        self._log_write_folder()

    def _after_create_folder_process(self, vals):
        # self._onchange_access_folder()
        self._make_illusion_folder()
        self._initialize_workspace_properties()
        # self._load_workspace_access()
        self.env['document.log'].sudo().create({
            "name": _("The upload folder %s done by %s") % (self.name, self.env.user.name),
            "ttype": "upload",
            "user_id": self.env.user.id
        })

    def _log_write_folder(self):
        self.env['document.log'].sudo().create({
            "name": _("The folder %s has been edited by %s") % (self.name, self.env.user.name),
            "ttype": "edit",
            "user_id": self.env.user.id
        })

    def _make_illusion_folder(self):
        if not self.illusion_document_id and not self.is_template and self.parent_id:
            illusion_folder = self.env['document.document'].create({
                'name': self.name,
                'code': self.code,
                'workspace_id': self.parent_id.id,
                'illusion_folder_id': self.id,
                'is_illusion_folder': True,
                'is_illusion_active': True,
                'type': 'folder',
                'active': False,
            })
            self.write({'illusion_document_id': illusion_folder.id})

    def _generate_document_code(self, document):
        if not self.document_code_template and not self.sequence_id:
            return ""
        if self.use_code_template:
            return safe_eval(self.document_code_template or "", {
                'record': document,
            })
        else:
            return self.sequence_id.next_by_id() if self.sequence_id else ""

    def _load_workspace_access(self):
        if self.parent_id:
            access_data = self.parent_id._get_new_overall_access_data()
            self.write(access_data)

    def _get_new_overall_access_data(self, compare_target=None):
        access_data = {}
        for access_field in self._sync_illusion_document_access_fields:
            if not compare_target or set(self[access_field].ids) != set(compare_target[access_field].ids):
                access_data[access_field] = [(6, 0, self[access_field].ids)]
        return access_data

    def _sync_illusion_document(self):
        data = {}
        if not self.illusion_document_id:
            return
        access_data = self._get_new_overall_access_data(self.illusion_document_id)
        data.update(access_data)
        # for access_field in self._sync_illusion_document_access_fields:
        #     if set(self[access_field].ids) != set(self.illusion_document_id[access_field].ids):
        #         data[access_field] = [(6, 0, self[access_field].ids)]
        if self.write_date > self.illusion_document_id.write_date:
            if self.code != self.illusion_document_id.code:
                data['code'] = self.code
            if self.name != self.illusion_document_id.name:
                data['name'] = self.name
            if self.parent_id != self.illusion_document_id.workspace_id:
                data['workspace_id'] = self.parent_id.id or False
            if self.is_private != self.illusion_document_id.is_private:
                data['is_private'] = self.is_private
            if self.owner_id != self.illusion_document_id.owner_id:
                data['owner_id'] = self.owner_id.id or False
        if data:
            self.illusion_document_id.write(data)

    def name_get(self):
        if not self.env.context.get('hierarchical_naming', True):
            return [(record.id, record.name) for record in self.with_context(prefetch_fields=False)]
        return super(DocumentWorkspace, self).name_get()

    @api.depends('name', 'parent_id.complete_name')
    def _compute_complete_name(self):
        for r in self:
            if r.parent_id:
                r.complete_name = '%s / %s' % (r.parent_id.complete_name, r.name)
            else:
                r.complete_name = r.name

    def _get_nested_children(self):
        child_ids = self.mapped('child_ids')
        for child_id in child_ids:
            child_ids += child_id._get_nested_children()
        return child_ids

    @api.depends('child_ids', 'child_ids.recursive_child_ids')
    def _compute_recursive_child_ids(self):
        for r in self:
            r.recursive_child_ids = r._get_nested_children()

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

    @api.constrains('parent_id')
    def _check_workspace_recursion(self):
        if not self._check_recursion():
            raise ValidationError(_('You cannot create recursive workspaces.'))

    @api.model
    def name_create(self, name):
        return self.create({'name': name}).name_get()[0]

    @api.model
    def search_read(self, domain=None, fields=None, offset=0, limit=None, order=None, **read_kwargs):
        if not self._context.get('hierarchical_naming', True):
            # If this method is called from search panel,
            # do the query manually to improve performance
            self._flush_search(domain, order=order)

            query = self._where_calc(domain)
            self._apply_ir_rules(query, 'read')

            table, where_clauses, where_params = query.get_sql()
            set_fields = set(fields or []) | {'id'}
            if 'display_name' in fields:
                set_fields.remove('display_name')
                set_fields.add('name')  # Read the 'name' field instead of 'display_name'
            str_fields = ", ".join(["{}"] * len(set_fields))

            order_by_clause = self.env.cr.mogrify(self._order_to_sql(order, query)).decode()

            query = """
                SELECT {str_fields}
                FROM {table}
                WHERE {where_clauses}
                {order_by}
                {limit}
                {offset}
            """.format(
                str_fields=str_fields,
                table=table,
                where_clauses=where_clauses,
                order_by= (' ORDER BY %s ' % order_by_clause)  if order_by_clause else '',
                limit='LIMIT %d' % limit if limit else '',
                offset='OFFSET %d' % offset if offset else '',
            )
            query = sql.SQL(query).format(*[sql.Identifier(field) for field in set_fields])

            self._cr.execute(query, where_params)
            result = self._cr.dictfetchall()

            parent_name = self._parent_name
            workspaces_data = {}
            if 'display_name' in fields:
                workspaces_data = {d['id']: d['display_name'] for d in self.browse([r['id'] for r in result]).read(['display_name'])}
            for r in result:
                if 'display_name' in fields:
                    r['display_name'] = workspaces_data.get(r['id']) or self.browse(r['id']).display_name
                    r.pop('name')
                if parent_name in fields:
                    if r[parent_name]:
                        # Simulate the form of read value from a m2o field: (id, display_name).
                        # But search panel don't use the display_name anywhere, so we can add
                        # anything to it just to keep the form.
                        r[parent_name] = (r[parent_name], False)
                    else:
                        r[parent_name] = False

            return result

        return super(DocumentWorkspace, self).search_read(domain, fields, offset, limit, order, **read_kwargs)

    def onchange(self, values, field_name, field_onchange):
        """Override onchange to get default parent workspace when create children workspaces.
        """
        result = super().onchange(values, field_name, field_onchange)
        workspace = self.env['document.workspace'].search([('id', '=', self.env.context.get('parent_workspace_id', False))])
        if workspace:
            result['value']['parent_id'] = (workspace.id, workspace.complete_name)
        return result

    def _default_access_right(self, field):
        workspace = self.env['document.workspace'].search([('id', '=', self.env.context.get('parent_workspace_id', False))])
        if workspace:
            return workspace[field]
        return False

    def _update_privacy_status(self, is_private):
        self.write({'is_private': is_private})
        self.document_ids.write({'is_private': is_private})

    #        o       oooooooo8 ooooooooooo ooooo  ooooooo  oooo   oooo oooooooo8
    #       888    o888     88 88  888  88  888 o888   888o 8888o  88 888
    #      8  88   888             888      888 888     888 88 888o88  888oooooo
    #     8oooo88  888o     oo     888      888 888o   o888 88   8888         888
    #   o88o  o888o 888oooo88     o888o    o888o  88ooo88  o88o    88 o88oooo888

    def open_parent_folder(self):
        if self.parent_id:
            grand_parent_id = self.parent_id.parent_id.id if self.parent_id.parent_id else False
            domain = [('parent_id', '=', grand_parent_id)]
            context = {
                'default_parent_id': grand_parent_id
            }
            if self.is_template:
                domain = [
                    ('active', '=', False),
                    ('is_template', '=', True),
                    ('parent_id', '=', grand_parent_id)]
                context['default_is_template'] = True
                context['default_active'] = False
            return {
                'name': _('Folder'),
                'domain': domain,
                'res_model': 'document.workspace',
                'type': 'ir.actions.act_window',
                'views': [
                    (False, 'kanban'),
                    (False, 'list'),
                    (False, 'form')],
                'view_mode': 'kanban,tree,form',
                'context': context,
            }
        return False

    def action_view_documents(self):
        # TODO: action_view_documents
        self.ensure_one()
        action_xml_id = 'xb_document_base.document_document_action_with_search_compact'
        if self.is_template:
            action_xml_id = 'xb_document_base.action_document_document_template_view'
        action = self.env['ir.actions.act_window']._for_xml_id(action_xml_id)
        domain = [('workspace_id', 'child_of', self.id), ('is_illusion_folder', '=', False)]
        context = {
            'default_workspace_id': self.id,
            'create': True,
        }
        if self.is_template:
            domain = [
                ('active', '=', False),
                ('is_template', '=', True),
                ('workspace_id', 'child_of', self.id)
            ]
            context['default_is_template'] = True
            context['default_active'] = False
        action['domain'] = domain
        action['context'] = context
        action['name'] = self.name
        action['display_name'] = self.name
        return action

    # def action_see_folders(self):
    def action_view_folders(self):
        # TODO: action_view_folders
        domain = [('parent_id', '=', self.id)]
        context ={
            'default_parent_id': self.id
        }
        if self.is_template:
            domain = [('active','=',False),
                ('is_template','=',True),
                ('parent_id', '=', self.id)]
            context['default_is_template'] = True
            context['default_active'] = False
        return {
            'name': self.name,
            'domain': domain,
            'res_model': 'document.workspace',
            'type': 'ir.actions.act_window',
            'views': [(False, 'kanban'), (False, 'list'), (False, 'form')],
            'view_mode': 'kanban,tree,form',
            'context': context,
        }

    @api.model
    def action_edit_workspace(self, vals):
        # TODO: action_edit_workspace ???
        pass
        # folder_id = vals.get('folder_id')
        # view_id = self.env.ref('document.workspace_view_form').id
        # return {
        #     'res_model': 'document.workspace',
        #     'target': 'new',
        #     'name': _('Edit Workspace'),
        #     'res_id': folder_id,
        #     'type': 'ir.actions.act_window',
        #     'views': [[view_id, 'form']],
        # }

    @api.model
    def action_delete_workspace(self, vals):
        pass
        # folder_id = vals.get('folder_id')
        # folder = self.env['document.workspace'].browse(folder_id)
        # folder.illusion_document_id.write({
        #     'active': False,
        #     'is_illusion_active': False
        # })
        # folder.write({
        #     'active': False
        # })
        # return {
        #     'type': 'ir.actions.client',
        #     'tag': 'reload',
        # }

    @api.model
    def action_new_workspace(self, vals):
        folder_id = vals.get('folder_id')
        prefix = _('New Workspace')
        name = prefix
        separator = ' '
        DocumentWorkspaceSudo = self.sudo().with_context(active_test=False)
        if DocumentWorkspaceSudo.search([('parent_id','=', folder_id), ('name', '=', prefix)]):
            same_prefix_names = DocumentWorkspaceSudo.search(
                [('parent_id','=', folder_id), ('name', '=like', f'{prefix}{separator}%')]
            ).with_context(prefetch_fields=False).mapped('name')
            search_pattern = re.compile(rf'^{re.escape(prefix)}{separator}(\d+)$')
            max_sequence_number = 0
            for existing_name in same_prefix_names:
                search_result = re.search(search_pattern, existing_name)
                if search_result:
                    # Find the largest sequence number, if any.
                    current_sequence = int(search_result.group(1))
                    if current_sequence > max_sequence_number:
                        max_sequence_number = current_sequence

            # Compute the full name.
            name = f'{name}{separator}{max_sequence_number + 1}'
        new_workspace = self.create({
            'name': name,
            'parent_id': folder_id,
        })
        return {
            'document_action_type': 'reload',
            'folder_id': new_workspace.id
        }

    def action_grant_access_permissions(self):
        self.ensure_one()
        form_view = self.env.ref('xb_document_base.document_workspace_view_form_access_permission')
        return {
            'type': 'ir.actions.act_window',
            'name': self.name,
            'target': 'new',
            'res_model': 'document.workspace',
            'res_id': self.id,
            'views': [[form_view.id, 'form']],
        }

    def _get_update_workspace_privacy_status_action(self, privacy_status=''):
        return {
            'type': 'ir.actions.act_window',
            'name': self.name,
            'target': 'new',
            'res_model': 'document.update.workspace.privacy.status.wizard',
            'views': [[False, 'form']],
            'context': {
                'default_workspace_id': self.id,
                'default_privacy_status': privacy_status,
            }
        }

    def action_put_to_private_document(self):
        self.ensure_one()
        return self._get_update_workspace_privacy_status_action(privacy_status='private')

    def action_put_to_normal_document(self):
        self.ensure_one()
        return self._get_update_workspace_privacy_status_action(privacy_status='normal')

    @api.model
    def validate_and_process_workspace_paths(self, path_strings, folder_id):
        DocumentsWorkspace = self.env['document.workspace'].with_context(active_test=False)
        workspace_writable = DocumentsWorkspace.browse(folder_id)._filter_access_rules('write')
        if not workspace_writable:
            return {
                'status': 'error',
                'message': _("You are not allow to upload here"),
            }
        return self.create_upload_folder_paths(path_strings, folder_id)

    @api.model
    def create_upload_folder_paths(self, path_strings, folder_id):
        result = {
            'status': 'success',
            'data': False
        }
        for path_string in path_strings:
            paths = path_string.split('/')
            parent_id = folder_id
            if len(paths) > 1:
                DocumentsWorkspace = self.env['document.workspace'].with_context(active_test=False)
                for p in paths:
                    if not p:
                        continue
                    folder = DocumentsWorkspace.search([
                        ('name', '=', p),
                        ('parent_id', '=', parent_id),
                    ], limit=1)
                    if not folder:
                        folder = DocumentsWorkspace.create({
                                'name': p,
                                'parent_id': parent_id,
                            })
                        result['data'] = True
                    parent_id = folder.id
        return result
