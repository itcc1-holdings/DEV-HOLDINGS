from contextlib import contextmanager
from odoo import tests
from odoo import tools
from odoo.tests import common, Form
from odoo.modules.module import get_resource_path
from odoo.addons.test_mail.tests.common import mail_new_test_user
from odoo.exceptions import AccessError, ValidationError, UserError

@tests.tagged('post_install', 'xb_project_issue')
class TestProjectIssue(common.TransactionCase):

    def _load(self, module, *args):
        tools.convert_file(self.cr, 'xb_project_issue',
                           get_resource_path(module, *args),
                           {}, 'init', False, 'test', self.registry._assertion_report)
    
    def test_001(self):
        """ Create Account Voucher for Customer and Vendor """
        self._load('xb_project_issue', 'test', 'minimal_test.xml')
        project_issue_id = self.env.ref('xb_project_issue.project_issue_test_1')
        self.assertEqual(project_issue_id.name, 'Project Issues Test')
        self.assertEqual(project_issue_id.project_id.name, 'Project Test')