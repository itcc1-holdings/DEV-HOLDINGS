from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import datetime
import logging
_logger = logging.getLogger(__name__)


class OfficeDocumentaryType(models.Model):
    _name = "office.documentary.type"
    _description = "Office Document Type"
    _check_company_auto = True

    name = fields.Char(required=True)
    sequence_id = fields.Many2one('ir.sequence', check_company=True, copy=False)
    company_id = fields.Many2one('res.company', required=True, default=lambda self: self.env.company)
