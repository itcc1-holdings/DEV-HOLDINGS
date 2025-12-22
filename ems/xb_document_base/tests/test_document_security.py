from odoo.tests.common import tagged
from odoo.exceptions import AccessError
from odoo import Command

from .common import Common


@tagged('-at_install', 'post_install', 'access_rights')
class TestDocumentSecurity(Common):
    def setUp(self):
        super(TestDocumentSecurity, self).setUp()

    # Document team
    def test_09_security_document_team(self):
        # user rights
        self.document_team_1.with_user(self.base_user).check_access_rights('read')
        self.document_team_1.with_user(self.base_user).check_access_rights('write')
        self.document_team_1.with_user(self.base_user).check_access_rights('create')
        with self.assertRaises(AccessError):
            self.document_team_1.with_user(self.base_user).check_access_rights('unlink')
        # officer rights
        self.document_team_1.with_user(self.officer_user).check_access_rights('read')
        self.document_team_1.with_user(self.officer_user).check_access_rights('write')
        self.document_team_1.with_user(self.officer_user).check_access_rights('create')
        with self.assertRaises(AccessError):
            self.document_team_1.with_user(self.officer_user).check_access_rights('unlink')

        # user rule
        # domain_force('leader_id', '=', user.id): perm_write=True
        self.document_team_1.with_user(self.base_user).check_access_rule('write')
        with self.assertRaises(AccessError):
            self.document_team_1.with_user(self.base_user2).check_access_rule('write')

    # Document Workspace
    def test_10_security_document_workspace(self):
        # user rights
        self.document_workspace_2.with_user(self.base_user).check_access_rights('read')
        self.document_workspace_2.with_user(self.base_user).check_access_rights('create')
        self.document_workspace_2.with_user(self.base_user).check_access_rights('write')
        with self.assertRaises(AccessError):
            self.document_workspace_2.with_user(self.base_user).check_access_rights('unlink')

        # user rule
        # domain_force('|', '|',('all_readable_team_ids.member_ids', 'in', [user.id]), ('all_readable_user_ids', 'in', [user.id]), ('all_readable_group_ids', 'in', user.groups_id.ids)
        self.document_workspace_2.with_user(self.base_user).check_access_rule('read')
        with self.assertRaises(AccessError):
            self.document_workspace_2.with_user(self.base_user2).check_access_rule('read')
        # domain_force('|', '|',('write_team_ids.member_ids', 'in', [user.id]), ('write_user_ids', 'in', [user.id]), ('write_group_ids', 'in', user.groups_id.ids)
        self.document_workspace_2.with_user(self.base_user).check_access_rule('write')
        with self.assertRaises(AccessError):
            self.document_workspace_2.with_user(self.base_user2).check_access_rule('write')

    # Document Document
    def test_11_security_document_document(self):
        # access rights
        # user manager
        self.document_document_1.with_user(self.admin_user).check_access_rights('read')
        self.document_document_1.with_user(self.admin_user).check_access_rights('create')
        self.document_document_1.with_user(self.admin_user).check_access_rights('write')
        self.document_document_1.with_user(self.admin_user).check_access_rights('unlink')
        # access rule
        # user
        self.document_document_1.with_user(self.base_user).check_access_rule('read')
        self.document_document_1.with_user(self.base_user).check_access_rule('create')
        self.document_document_1.with_user(self.base_user).check_access_rule('write')
        self.document_document_1.with_user(self.base_user).check_access_rule('unlink')
        # user2
        with self.assertRaises(AccessError):
            self.document_document_1.with_user(self.base_user2).check_access_rule('read')
        with self.assertRaises(AccessError):
            self.document_document_1.with_user(self.base_user2).check_access_rule('create')
        with self.assertRaises(AccessError):
            self.document_document_1.with_user(self.base_user2).check_access_rule('write')
        with self.assertRaises(AccessError):
            self.document_document_1.with_user(self.base_user2).check_access_rule('unlink')

    def test_13_security_document_private_access(self):
        # user
        self.document_document_private_1_1.with_user(self.base_user).check_access_rule('read')
        # user2
        with self.assertRaises(AccessError):
            self.document_document_private_1_1.with_user(self.base_user2).check_access_rule('read')
        with self.assertRaises(AccessError):
            self.document_document_private_1_1.with_user(self.officer_user).check_access_rule('read')
        # add access to user2
        self.document_document_private_1_1.with_user(self.base_user).check_access_rule('write')
        self.document_document_private_1_1.with_user(self.base_user).write({
            'read_user_ids': [Command.link(self.base_user2.id)],
        })
        self.document_document_private_1_1.with_user(self.base_user2).check_access_rule('read')

    def test_14_security_document_workspace_private_access(self):
        with self.assertRaises(AccessError):
            self.document_document_private_1_1.with_user(self.base_user2).check_access_rule('read')
        with self.assertRaises(AccessError):
            self.document_workspace_private_1.with_user(self.base_user2).check_access_rule('read')
        self.document_workspace_private_1.with_user(self.base_user).write({
            'read_user_ids': [Command.link(self.base_user2.id)],
        })
        self.document_document_private_1_1.with_user(self.base_user2).check_access_rule('read')
