# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import Command, fields
from odoo.tests import common
from odoo.exceptions import UserError


class TestRequest(common.TransactionCase):

    @classmethod
    def setUpClass(cls):
        super(TestRequest, cls).setUpClass()
        cls.env = cls.env(user=cls.env.ref('base.user_admin'), su=False)
        cls.category = cls.env['approval.request.type'].create({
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
                Command.create({'user_id': cls.env.ref('base.user_admin').id}),
                Command.create({'user_id': cls.env.ref('base.user_demo').id}),
            ],
        })

    def test_compute_state(self):
        category_test = self.category
        record = self.env['approval.request'].create({
            'title': 'test request',
            'approval_type_id': category_test.id,
            'date_start': fields.Datetime.now(),
            'date_end': fields.Datetime.now(),
            'location': 'testland'
        })
        first_approver = self.env['approval.request.approver'].create({
            'user_id': 1,
            'approval_id': record.id,
            'state': 'new'})
        second_approver = self.env['approval.request.approver'].create({
            'user_id': 2,
            'approval_id': record.id,
            'state': 'new'})
        record.approver_ids = (first_approver | second_approver)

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
        record.action_approve(first_approver)
        self.assertEqual(record.state, 'pending')
        record.action_approve(second_approver)
        self.assertEqual(record.state, 'approved')
        record.action_withdraw(second_approver)
        self.assertEqual(record.state, 'pending')
        record._action_refuse(second_approver)
        self.assertEqual(record.state, 'refused')

        # Test case 3: Check that cancel is erasing the old validations
        record.action_cancel()
        self.assertEqual(first_approver.state, 'cancel')
        self.assertEqual(second_approver.state, 'cancel')
        self.assertEqual(record.state, 'cancel')

        # Test case 4: Set the approval request to draft
        record.action_draft()
        self.assertEqual(first_approver.state, 'new')
        self.assertEqual(second_approver.state, 'new')
        self.assertEqual(record.state, 'new')

        # Test case 5: Set min approval to an impossible value to reach
        category_test.minimum_approvals = 3
        with self.assertRaises(UserError):
            record.action_confirm()
        self.assertEqual(record.state, 'new')

    def test_compute_state_with_required(self):
        category_test = self.category
        record = self.env['approval.request'].create({
            'title': 'test request',
            'approval_type_id': category_test.id,
            'date_start': fields.Datetime.now(),
            'date_end': fields.Datetime.now(),
            'location': 'testland'
        })
        first_approver = self.env['approval.request.approver'].create({
            'user_id': 1,
            'approval_id': record.id,
            'state': 'new',
            'required': True})
        second_approver = self.env['approval.request.approver'].create({
            'user_id': 2,
            'approval_id': record.id,
            'state': 'new'})
        record.approver_ids = (first_approver | second_approver)

        self.assertEqual(record.state, 'new')

        record.action_confirm()

        # Min approval = 1 but first approver IS required
        self.assertEqual(record.state, 'pending')
        record.action_approve(second_approver)
        # Min approval is met but required approvals are not
        self.assertEqual(record.state, 'pending')
        record.action_approve(first_approver)
        self.assertEqual(record.state, 'approved')

        # Min approval = 2
        category_test.minimum_approvals = 2
        record.action_withdraw(first_approver)
        record.action_withdraw(second_approver)
        self.assertEqual(record.state, 'pending')
        record.action_approve(first_approver)
        # All required approvals are met but not the minimal approval count
        self.assertEqual(record.state, 'pending')
        record.action_approve(second_approver)
        self.assertEqual(record.state, 'approved')

    def test_product_line_compute_uom(self):
        category_test = self.env['approval.request.type'].browse(1)
        uom = self.env.ref('uom.product_uom_dozen')
        product = self.env['product.product'].create({
            'name': 'foo',
            'uom_id': uom.id,
        })
        approval = self.env['approval.request'].create({
            'title': 'test request',
            'approval_type_id': category_test.id,
            'product_line_ids': [
                Command.create({'product_id': product.id})
            ],
        })
        self.assertEqual(approval.product_line_ids.description, 'foo')
        self.assertEqual(approval.product_line_ids.product_uom_id, uom)

    def test_unlink_approval(self):
        """
        There is no error when unlinking a draft request with a document attached
        or a binary field filled.
        """
        approval = self.env['approval.request'].create({
            'title': 'test request',
            'approval_type_id': self.category.id,
            'date_start': fields.Datetime.now(),
            'date_end': fields.Datetime.now(),
            'location': 'testland'
        })
        self.env['ir.attachment'].create({
            'name': 'test.file',
            'res_id': approval.id,
            'res_model': 'approval.request',
        })

        self.env['ir.model.fields'].create({
            'name': 'x_test_field',
            'model_id': self.env.ref('xb_approvals.model_approval_request').id,
            'ttype': 'binary',
        })
        approval.x_test_field = 'test'
        approval.unlink()

    def test_unlink_multiple_approvals_with_product_line(self):
        """
        There is no error when unlinking a multiple approval requests with a
        product line.
        """
        approvals = self.env['approval.request'].create([{
            'title': 'Approval Request 1',
            'approval_type_id': self.category.id,
            'date_start': fields.Datetime.now(),
            'date_end': fields.Datetime.now(),
            'location': 'testland',
        }, {
            'title': 'Approval Request 1',
            'approval_type_id': self.category.id,
            'date_start': fields.Datetime.now(),
            'date_end': fields.Datetime.now(),
            'location': 'testitems',
        }])
        product_line = self.env['approval.product.line'].create({
            'approval_request_id': approvals[0].id,
            'description': "Description",
        })

        approvals.unlink()
        self.assertFalse(product_line.exists())
        self.assertFalse(approvals.exists())
