# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import Command, fields
from odoo.tests import common
from odoo.addons.mail.tests.common import mail_new_test_user
from odoo.exceptions import UserError


class TestRequest(common.TransactionCase):

    @classmethod
    def setUpClass(cls):
        super(TestRequest, cls).setUpClass()
        cls.approver_admin = mail_new_test_user(cls.env, login='approval_admin', groups='base.group_user,base.group_system,xb_approvals.group_approval_admin', name='Approval admin', email='approval_admin@example.com')
        cls.approver_officer = mail_new_test_user(cls.env, login='approval_officer', groups='base.group_user,xb_approvals.group_approval_officer', name='Approval officer', email='approval_officer@example.com')
        cls.approver_chief_officer = mail_new_test_user(cls.env, login='approver_chief_officer', groups='base.group_user', name='Approver', email='approver_chief_officer@example.com')
        cls.approver_department_manager = mail_new_test_user(cls.env, login='approver_department_manager', groups='base.group_user', name='Approver', email='approver_department_manager@example.com')
        cls.approver_manager = mail_new_test_user(cls.env, login='approver_manager', groups='base.group_user', name='Approver', email='approver_manager@example.com')
        cls.approver = mail_new_test_user(cls.env, login='approver', groups='base.group_user', name='Approver', email="approver@example.com")
        cls.request_owner = mail_new_test_user(cls.env, login='request_owner', groups='base.group_user', name='Request owner', email='request_owner@example.com')


        cls.approver_admin.action_create_employee()
        cls.approver_officer.action_create_employee()
        cls.approver_chief_officer.action_create_employee()
        cls.approver_department_manager.action_create_employee()
        cls.approver_manager.action_create_employee()
        cls.request_owner.action_create_employee()

        cls.approver_admin_employee = cls.approver_admin.employee_id
        cls.approver_officer_employee = cls.approver_officer.employee_id
        cls.approver_chief_officer_employee = cls.approver_chief_officer.employee_id
        cls.approver_department_manager_employee = cls.approver_department_manager.employee_id
        cls.approver_manager_employee = cls.approver_manager.employee_id
        cls.request_owner_employee = cls.request_owner.employee_id

        cls.request_owner.employee_id.parent_id = cls.approver_manager.employee_id
        department, department_parent = cls.env['hr.department'].create([
            {
                'name': 'DEP A',
                'manager_id': cls.approver_department_manager.employee_id.id,
            },
            {
                'name': 'DEP B',
                'manager_id': cls.approver_chief_officer.employee_id.id,
            },
        ])
        department.parent_id = department_parent


        cls.env = cls.env(user=cls.approver_admin, su=False)
        cls.category = cls._create_new_category()

    @classmethod
    def _create_new_category(cls, **kwargs):
        vals = {
            'name':'Business Trip',
            'sequence': 1,
            'has_date':'no',
            'has_period':'required',
            'has_product':'no',
            'has_quantity':'no',
            'has_amount':'no',
            'has_number':'no',
            'has_count':'no',
            'has_reference':'no',
            'has_partner':'no',
            'has_payment_method':'no',
            'has_location':'required',
            'requirer_document':'optional',
            'minimum_approvals': 1,
            'manager_approval':'optional',
            'approver_ids':[
                Command.create({'user_id': cls.approver_admin.id}),
                Command.create({'user_id': cls.approver_officer.id}),
            ],
        }
        vals.update(kwargs)
        return cls.env['approval.request.type'].create(vals)

    def test_aprover_slots(self):
        category_test = type(self)._create_new_category(approver_ids=[
            Command.create({'user_id': self.approver_admin.id}),
            Command.create({'user_id': self.approver_officer.id}),
            Command.create({'user_id': self.approver_manager.id}),
        ])
        record = self.env['approval.request'].with_user(self.request_owner).create({
            'title': 'test request',
            'approval_type_id': category_test.id,
            'date_start': fields.Datetime.now(),
            'date_end': fields.Datetime.now(),
            'location': 'testland'
        }).with_user(self.approver_admin)

        self.assertEqual(len(record.approver_ids), 3)

        first_approver = record.approver_ids.filtered(lambda a: a.user_id == self.approver_manager)
        second_approver =record.approver_ids.filtered(lambda a: a.user_id == self.approver_officer)
        third_approver = record.approver_ids.filtered(lambda a: a.user_id == self.approver_admin)

        self.assertEqual(first_approver.slots, 2)
        self.assertEqual(second_approver.slots, 1)
        self.assertEqual(third_approver.slots, 1)

        self.assertEqual(record.state, 'new')

        record.action_confirm()

        # Test case 1: Min approval = 1
        self.assertEqual(record.state, 'pending')
        record.action_approve(first_approver)
        self.assertEqual(record.state, 'approved')
        record.action_approve(second_approver)
        self.assertEqual(record.state, 'approved')
        record.action_withdraw(first_approver)
        self.assertEqual(record.state, 'approved')
        record._action_refuse(first_approver)
        self.assertEqual(record.state, 'refused')

        # Test case 2: Min approval = 2
        category_test.minimum_approvals = 2
        record.action_withdraw(first_approver)
        record.action_withdraw(second_approver)
        self.assertEqual(record.state, 'pending')
        record.action_approve(second_approver)
        self.assertEqual(record.state, 'pending')
        record.action_approve(third_approver)
        self.assertEqual(record.state, 'approved')

        record.action_withdraw(second_approver)
        record.action_withdraw(third_approver)
        self.assertEqual(record.state, 'pending')

        record.action_approve(first_approver)
        self.assertEqual(record.state, 'approved')


    def test_with_manager_approval_required(self):
        category_test = type(self)._create_new_category(approver_ids=[
            Command.create({'user_id': self.approver_admin.id}),
            Command.create({'user_id': self.approver_officer.id}),
            Command.create({'user_id': self.approver_manager.id}),
        ], manager_approval='required')
        record = self.env['approval.request'].with_user(self.request_owner).create({
            'title': 'test request',
            'approval_type_id': category_test.id,
            'date_start': fields.Datetime.now(),
            'date_end': fields.Datetime.now(),
            'location': 'testland'
        })
        self.assertEqual(len(record.approver_ids), 3)

        first_approver = record.approver_ids.filtered(lambda a: a.user_id == self.approver_manager)
        second_approver =record.approver_ids.filtered(lambda a: a.user_id == self.approver_officer)
        third_approver = record.approver_ids.filtered(lambda a: a.user_id == self.approver_admin)

        self.assertEqual(first_approver.slots, 2)
        self.assertEqual(second_approver.slots, 1)
        self.assertEqual(third_approver.slots, 1)

        self.assertEqual(record.state, 'new')

        record.action_confirm()

        # Test case 1: Min approval = 1
        self.assertEqual(record.state, 'pending')
        record.with_user(first_approver.user_id).action_approve()
        self.assertEqual(record.state, 'approved')
        record.with_user(second_approver.user_id).action_approve()
        self.assertEqual(record.state, 'approved')
        record.with_user(second_approver.user_id).action_withdraw()
        self.assertEqual(record.state, 'approved')
        record.with_user(first_approver.user_id).action_withdraw()
        self.assertEqual(record.state, 'pending')

        # Still pending because the required approver is not approved
        record.with_user(second_approver.user_id).action_approve()
        self.assertEqual(record.state, 'pending')

        # Refuse the request if any approver refuse
        record.with_user(second_approver.user_id)._action_refuse()
        self.assertEqual(record.state, 'refused')

        # # Test case 2: Min approval = 2
        # category_test.minimum_approvals = 2
        # record.with_user(first_approver.user_id).action_withdraw()
        # record.with_user(second_approver.user_id).action_withdraw()
        # self.assertEqual(record.state, 'pending')
        # record.with_user(second_approver.user_id).action_approve()
        # self.assertEqual(record.state, 'pending')
        # record.with_user(third_approver.user_id).action_approve()
        # self.assertEqual(record.state, 'approved')
        # record.action_withdraw(second_approver)
        # self.assertEqual(record.state, 'pending')
        # record._action_refuse(second_approver)
        # self.assertEqual(record.state, 'refused')

        # # Test case 3: Check that cancel is erasing the old validations
        # record.action_cancel()
        # self.assertEqual(first_approver.state, 'cancel')
        # self.assertEqual(second_approver.state, 'cancel')
        # self.assertEqual(record.state, 'cancel')

        # # Test case 4: Set the approval request to draft
        # record.action_draft()
        # self.assertEqual(first_approver.state, 'new')
        # self.assertEqual(second_approver.state, 'new')
        # self.assertEqual(record.state, 'new')

        # # Test case 5: Set min approval to an impossible value to reach
        # category_test.minimum_approvals = 3
        # with self.assertRaises(UserError):
        #     record.action_confirm()
        # self.assertEqual(record.state, 'new')
