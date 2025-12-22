import uuid
import logging

from odoo import models, fields, api, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class RotatingToken(models.Model):
    _name = 'rotating.token'
    _description = "Rotating Token"

    def _default_token(self):
        return str(uuid.uuid4())

    name = fields.Char('Security Token', copy=False, default=_default_token, required=True, index=True)
    expiration = fields.Datetime(string='Expiry Date',
                                 help="The date and time at which this token will become expired.")
    model = fields.Char(string='Model Name', required=True)
    res_id = fields.Integer(string='Record ID', required=True)
    reference = fields.Char(string='Reference', compute='_compute_reference', readonly=True, store=False)

    # -------------------------------------------------------------------------
    # CRUD
    # -------------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            vals['name'] = vals.get('name', self._default_token())
        records = super(RotatingToken, self).create(vals_list)
        to_delete = self.env['rotating.token']
        for rec in records:
            ref_object = rec.get_object(raise_if_not_found=False)
            if ref_object:
                if ref_object.rotating_token_id:
                    to_delete |= ref_object.rotating_token_id
                ref_object.write({
                    'rotating_token_id': rec.id
                })
        if to_delete:
            to_delete.unlink()
        return records

    def write(self, vals):
        if not self._context.get('allow_update_model_and_res_id', False):
            if 'model' in vals or 'res_id' in vals:
                raise UserError(_("Modifying either Model Name or Record ID is not allowed."))
        return super(RotatingToken, self).write(vals)

    def copy(self, default=None):  # pylint: disable=method-required-super
        raise UserError(_("Rotating Tokens are not allowed to copy!"))

    @api.depends('model', 'res_id')
    def _compute_reference(self):
        for res in self:
            res.reference = "%s,%s" % (res.model, res.res_id)

    def get_object(self, raise_if_not_found=True):
        if self.model not in self.env:
            raise UserError(_("The model `%s` was not found. It may not be installed.")
                            % (self.model))
        record = self.env[self.model].browse(self.res_id)
        if record.exists():
            return record
        if raise_if_not_found:
            raise UserError(_("No record found for unique ID %s of the model `%s`. It may have been deleted.")
                            % (self.res_id, self.model))
        return None

    def is_expired(self):
        self.ensure_one()
        if (self.expiration and self.expiration < fields.Datetime.now()) or not self.get_object(
                raise_if_not_found=False):
            return True
        else:
            return False

    @api.model
    def cron_rotate_tokens(self):
        max_batch = 1000
        all_expired_tokens = self.search(
            [('expiration', '!=', False), ('expiration', '<', fields.Datetime.now())]
            )
        to_process = all_expired_tokens[:max_batch]
        for model in set(to_process.mapped('model')):
            expired_tokens = to_process.filtered(lambda t: t.model == model)
            res_ids = expired_tokens.mapped('res_id') or False
            if res_ids:
                records = self.env[model].browse(res_ids)
                # ensure we are working on the records that do exist in the database
                records = records.exists()
                if records:
                    records.rotate_token()
                    _logger.debug("Refreshed tokens for model %s: %s", records._name, records.ids)
                expired_tokens.exists().unlink()
                # update the to_process for usage in the next iteration
                to_process.invalidate_recordset()
                to_process = to_process.exists()
        all_expired_tokens.invalidate_recordset()
        if all_expired_tokens.exists():
            self.env.ref('xb_token_expiration.cron_rotate_tokens')._trigger()
