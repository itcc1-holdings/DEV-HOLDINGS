from odoo.tests.common import TransactionCase
from odoo import Command


class Common(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super(Common, cls).setUpClass()

        # Company1
        cls.company1 = cls.env['res.company'].create({
            'name': 'Company1',
        })
        # Company2
        cls.company2 = cls.env['res.company'].create({
            'name': 'Company2',
        })
        # User
        cls.base_user = cls.env['res.users'].create({
            'name': 'BaseUser',
            'login': 'baseuser',
            'email': 'baseuser@example.xboss.com',
            'groups_id': [(6, 0, [cls.env.ref('base.group_user').id])]
        })
        # User2
        cls.base_user2 = cls.env['res.users'].create({
            'name': 'BaseUser2',
            'login': 'baseuser2',
            'email': 'baseuser2@example.xboss.com',
            'groups_id': [(6, 0, [cls.env.ref('base.group_user').id])]
        })
        # Officer
        cls.officer_user = cls.env['res.users'].create({
            'name': 'OfficerUser',
            'login': "officeruser",
            'email': 'officeruser.user@example.xboss.com',
            'groups_id': [(6, 0, [cls.env.ref('xb_document_base.document_group_user').id])]
        })
        # Administrator
        cls.admin_user = cls.env['res.users'].create({
            'name': "AdminUser",
            'login': "adminuser",
            'email': "adminuser.user@example.xboss.com",
            'groups_id': [(6, 0, [cls.env.ref('xb_document_base.document_group_manager').id])],
        })

        cls.document_tag_1 = cls.env['document.tag'].create({
            'name': 'Doc Tag 1',
        })

        cls.document_tag_category_1 = cls.env['document.tag.category'].create({
            'name': 'Doc Tag Cate 1',
        })

        cls.document_action_1 = cls.env['document.action'].create({
            'name': 'Document Action 1'
        })

        cls.ir_model_0 = cls.env['ir.model'].create({
            'name': 'Model_1',
            'model': 'x_model_1',
        })

        cls.ir_model_1 = cls.env['ir.model'].create({
            'name': 'Model_2',
            'model': 'x_model_2',
        })

        cls.ir_model_fields_1 = cls.env['ir.model.fields'].create({
            'name': "x_ir_model_1",
            'model_id': cls.env.ref('base.model_res_partner').id,
            'ttype': 'integer',
        })

        cls.ir_model_fields_2 = cls.env['ir.model.fields'].create({
            'name': "x_ir_model_2",
            'model_id': cls.ir_model_1.id,
            'ttype': 'integer',
        })

        cls.document_agr_1 = cls.env['document.auto.generate.rule'].create({
            'res_model_id': cls.ir_model_0.id,
        })

        cls.rotating_token_1 = cls.env['rotating.token'].create({
            'name': 'Rotating Token 1',
            'model': 'x_model_1',
            'res_id': 10,
        })

        # cls.document_share_1 = cls.env['document.share'].create({
        #     'rotating_token_id': cls.rotating_token_1.id,
        #     'document_ids': [Command.link(cls.env.ref('xb_document_base.document_document_image001_demo').id),
        #                      Command.link(cls.env.ref('xb_document_base.document_document_image002_demo').id),
        #                      Command.link(cls.env.ref('xb_document_base.document_document_youtube001_demo').id),
        #                      ],
        # })

        cls.document_team_1 = cls.env['document.team'].create({
            'name': 'Document Team 1',
            'leader_id': cls.base_user.id,
            'member_ids': [Command.link(cls.env.ref('base.user_admin').id),
                           Command.link(cls.env.ref('base.user_demo').id),
                           ],
        })

        # document.workspace
        cls.document_workspace_0 = cls.env['document.workspace'].create({
            'name': 'Document Workspace 0',
            'action_ids': [
                Command.link(cls.document_action_1.id),
            ],
        })

        cls.document_workspace_2 = cls.env['document.workspace'].create({
            'name': 'Document Workspace 2',
            'unique_doc_name': True,
            'write_team_ids': [Command.link(cls.document_team_1.id)],
            'read_team_ids': [Command.link(cls.document_team_1.id)],
            'specific_team_ids': [Command.link(cls.document_team_1.id)],
            'write_user_ids': [Command.link(cls.base_user.id)],
            'read_user_ids': [Command.link(cls.base_user.id)],
            'specific_user_ids': [Command.link(cls.base_user.id)],
            'write_group_ids': [Command.link(cls.env.ref('xb_document_base.document_group_user').id)],
            'read_group_ids': [Command.link(cls.env.ref('xb_document_base.document_group_user').id)],
            'specific_group_ids': [Command.link(cls.env.ref('xb_document_base.document_group_user').id)],
        })

        cls.document_workspace_1 = cls.env['document.workspace'].create({
            'name': 'Document Workspace 1',
            'parent_id': cls.document_workspace_2.id,
            'recursive_child_ids': [Command.link(cls.document_workspace_0.id)],
        })

        cls.document_workspace_private_1 = cls.env['document.workspace'].create({
            'name': 'Document Workspace Private 1',
            'parent_id': cls.document_workspace_2.id,
            'owner_id': cls.base_user.id,
            'is_private': True,
        })

        cls.document_document_private_1_1 = cls.env['document.document'].create({
            'name': 'Doc Doc Private 1.1',
            'owner_id': cls.base_user.id,
            'workspace_id': cls.document_workspace_private_1.id,
        })

        cls.attach_1 = cls.env['ir.attachment'].create({
            'name': 'IR Attach 1',
            'type': 'url',
        })

        cls.document_document_1 = cls.env['document.document'].create({
            'name': 'Doc Doc 1',
            'owner_id': cls.base_user.id,
            'attachment_id': cls.attach_1.id,
            'workspace_id': cls.document_workspace_2.id,
            'url': 'http://youtu.be/SnM0X3VpUBU',
        })

        cls.document_document_2 = cls.env['document.document'].create({
            'name': 'Doc Doc 2',
            'datas': '01100001',
            'mimetype': '/char1',
            'workspace_id': cls.document_workspace_2.id,
        })
