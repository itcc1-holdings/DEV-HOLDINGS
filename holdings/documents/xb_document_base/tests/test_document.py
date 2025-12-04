from odoo.tests.common import tagged
from odoo.exceptions import ValidationError
from psycopg2 import IntegrityError, errors
from odoo import Command, tools
from .common import Common
UniqueViolation = errors.UniqueViolation


@tagged('-at_install', 'post_install')
class TestDocumentActionSetTag(Common):
    def setUp(self):
        super(TestDocumentActionSetTag, self).setUp()

    # document.action.set_tag
    def test_01_constrains_check_tag_category(self):
        # Input : action_id, category_id, tag_ids
        # Output: if (action_id) and (category_id) and (category_id not in tag_ids.category_ids)
        #         then raise ValidationError
        with self.assertRaises(ValidationError):
            self.document_ast = self.env['document.action.set_tag'].create({
                'category_id': self.document_tag_category_1.id,
                'tag_ids': [Command.link(self.document_tag_1.id)],
                'action_id': self.document_action_1.id,
            })

    # document.auto.generate.rule
    def test_02_sql_constraints_unique_res_model_id(self):
        # sql_constraints: unique (res_model_id)
        with tools.mute_logger('odoo.sql_db'):
            with self.assertRaises(IntegrityError):
                self.env['document.auto.generate.rule'].create({
                    'res_model_id': self.ir_model_0.id,
                })

    def test_03_constraints_check_workspace_field(self):
        """
        Input : res_model_id, workspace_field_id
        """
        # workspace_field_id.model_id != res_model_id
        with self.assertRaises(ValidationError):
            self.document_agr_2 = self.env['document.auto.generate.rule'].create({
                'res_model_id': self.ir_model_1.id,
                'workspace_field_id': self.ir_model_fields_1.id,
            })
        # workspace_field_id.ttype not in ('many2one', 'selection', 'date', 'datetime', 'char')
        with self.assertRaises(ValidationError):
            self.document_agr_2 = self.env['document.auto.generate.rule'].create({
                'res_model_id': self.ir_model_1.id,
                'workspace_field_id': self.ir_model_fields_2.id,
            })

    # document.document
    def test_04_document_document(self):
        doc1 = self.document_document_1
        # Test _compute_type
        self.assertEqual(doc1.type, self.attach_1.type)
        # Test _compute_action_ids
        self.assertEqual(doc1.action_ids, doc1.workspace_id.action_ids)
        # Test _compute_ytb_video_id
        self.assertTrue(doc1.ytb_video_id)
        # Test _check_unique_name
        with self.assertRaises(ValidationError):
            self.env['document.document'].create({
                'name': 'Doc Doc 2',
                'workspace_id': self.document_workspace_2.id,
            })

    # document.team
    def test_06_compute_total_member(self):
        self.assertEqual(self.document_team_1.count_member, len(self.document_team_1.member_ids))

    # document.workspace
    def test_07_document_workspace(self):
        # test_compute_complete_name
        dw1 = self.document_workspace_1
        self.assertEqual(self.document_workspace_0.complete_name, self.document_workspace_0.name)
        self.assertEqual(dw1.complete_name, '%s / %s' % (dw1.parent_id.complete_name, dw1.name))
        # test_compute_recursive_child_ids
        self.assertEqual(self.document_workspace_2.recursive_child_ids, self.document_workspace_2.child_ids)
        # test_compute_all_readable_team_ids
        self.assertEqual(self.document_workspace_2.all_readable_team_ids, self.document_workspace_2.write_team_ids)
        # test_compute_all_readable_user_ids
        self.assertEqual(self.document_workspace_2.all_readable_user_ids, self.document_workspace_2.write_user_ids)
        # test_compute_all_readable_group_ids
        self.assertEqual(self.document_workspace_2.all_readable_group_ids, self.document_workspace_2.write_group_ids)

    def test_08_name_create(self):
        self.document_workspace_0.name_create('Document Workspace 3')
        self.assertTrue(self.env['document.workspace'].search([('name', '=', 'Document Workspace 3')]))
