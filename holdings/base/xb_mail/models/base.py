from odoo import models, fields, api, _

class BaseModel(models.AbstractModel):
    _inherit = 'base'

    def _systray_activity_action(self):
        return False
