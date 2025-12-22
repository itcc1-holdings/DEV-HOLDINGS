from odoo import models, fields, api, _
from odoo.tools import format_date


class DocumentSource(models.Model):
    _name = "document.source"
    _description = "Document Source"

    name = fields.Char(required=True)
    automated = fields.Boolean()
    date = fields.Date(readonly=True, help="")
    
    _sql_constraints = [
        ('unique_date', 'UNIQUE(date)', "Special source by date must be unique.")
    ]

    def get_or_create_default_sources(self, date):
        default_sources = self.browse()
        existing = self.search([('date', '=', date), ('automated', '=', True)])
        default_sources |= existing or self.sudo().create({'name': "Import", "date": date, 'automated': True})
        return default_sources

    def name_get(self):
        result = []
        for src in self:
            name = src.name
            if src.automated:
                name += " %s" % format_date(self.env, src.date)
            result.append((src.id, name))
        return result

    def write(self, vals):
        if 'name' in vals and any(rec.automated for rec in self):
            vals['automated'] = False
        return super(DocumentSource, self).write(vals)
