from odoo import fields, models


class HelpCentral(models.Model):
    _name = "helpcentral.help"
    _description = "Help Central"

    name = fields.Char("Title", required=True)
    published = fields.Boolean("Published")
    content = fields.Html("Content")

    def toggle_published(self):
        for record in self:
            record.published = not record.published
