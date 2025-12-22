from odoo import models, fields, api, _


class DocumentCreateFromTemplateWizard(models.TransientModel):
    _name = 'document.create.from.template.wizard'
    _description = 'Document Create From Template Wizard'

    name = fields.Char(string="Name", required=True)
    code = fields.Char(string="Code")
    workspace_id = fields.Many2one('document.workspace', required=True, ondelete='cascade')
    workspace_template_id = fields.Many2one('document.workspace', ondelete='cascade', domain=[
        ('active', '=', False),
        ('is_template', '=', True),
        ('parent_id', '=', False)]
        )
    document_template_id = fields.Many2one('document.document', ondelete='cascade', domain=[
        ('active', '=', False),
        ('is_template', '=', True)]
        )
    type_template = fields.Selection(
        [
            ("folder", "Folder"),
            ("document", "Document"),
        ],
        default='folder',
        string="Use template type",
    )

    def action_create_from_template(self):
        source_folder = self.workspace_template_id
        source_document = self.document_template_id
        destination_folder = self.workspace_id
        groups_to_new_group = {}
        if self.workspace_template_id:
            self.with_context(groups_to_new_group=groups_to_new_group).copy_structure(source_folder, destination_folder, use_name_code=True)
        elif self.document_template_id:
            new_document = self.env['document.document'].create({
                'name': self.name,
                'workspace_id': destination_folder.id,
            })
            # self.set_permisson_folder_from_template(new_document, source_document)
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    @api.model
    def _get_folder_data_to_copy(self, folder):
        return {
            'name': folder.name,
            'code': folder.code,
            'document_properties_definition': folder.document_properties_definition,
        }

    def _clone_folder(self, source_folder, destination_folder, use_name_code=False):
        new_folder_data = self._get_folder_data_to_copy(source_folder)
        new_folder_data['parent_id'] = destination_folder.id
        if use_name_code:
            new_folder_data['name'] = self.name
            new_folder_data['code'] = self.code
        new_folder = destination_folder.with_context(no_update_workspace_properties=True).create(new_folder_data)
        # when create, value of properties field always get from `_add_default_values` from the field(check `_add_missing_default_values` in models.py)
        # so we need to write the value of properties field manually
        new_folder.sudo().write({
            'document_properties': source_folder._get_technical_document_properties(),
        })
        return new_folder

    def copy_structure(self, source_folder, destination_folder, use_name_code=False):
        new_folder = self._clone_folder(source_folder, destination_folder, use_name_code)

        # self.with_context(groups_to_new_group=groups_to_new_group).set_permisson_folder_from_template(new_folder, source_folder)

        # Sao chép tài liệu từ folder gốc sang folder mới
        for document in self.env['document.document'].search([
            ('active', '=', False),
            ('is_template','=',True),
            ('workspace_id', '=', source_folder.id)]):
            new_document = document.create({
                'name': document.name,
                'workspace_id': new_folder.id,
                'request_date_range': document.request_date_range,
            })

        # Sao chép cấu trúc thư mục con
        for child_folder in self.env['document.workspace'].search([
            ('active','=',False),
            ('is_template','=',True),
            ('parent_id', '=', source_folder.id)]):
            self.copy_structure(child_folder, new_folder)

    def set_permisson_folder_from_template(self, new_folder, source_folder):
        # TODO: set_permisson
        groups_to_new_group = self._context.get('groups_to_new_group')
        if source_folder.access_group_ids or source_folder.access_user_ids:
            new_folder.write({
                'access_group_ids': [(5, 0, 0)] + [(0, 0, {
                    'group_ids': [(6, 0, self.with_context(groups_to_new_group=groups_to_new_group).map_group_ids(access_group.group_ids.ids))],
                    'share_option': access_group.share_option
                }) for access_group in source_folder.access_group_ids],
                'access_user_ids': [(5, 0, 0)] + [(0, 0, {
                    'user_ids': [(6, 0, access_user.user_ids.ids)],
                    'share_option': access_user.share_option
                }) for access_user in source_folder.access_user_ids],
                'facet_ids': [(5, 0, 0)] + [(0, 0, {
                    'name': self.code + "_" + facet.name if self.code else facet.name ,
                    'tag_ids': [(0, 0, {'name': self.code + "_" + tag.name if self.code else tag.name}) for tag in facet.tag_ids],
                }) for facet in source_folder.facet_ids],
            })

    def map_group_ids(self, source_ids):
        if not self.code:
            return source_ids
        groups_to_new_group = self._context.get('groups_to_new_group')
        result_ids = [groups_to_new_group.get(group_id, group_id) for group_id in source_ids]
        return result_ids
