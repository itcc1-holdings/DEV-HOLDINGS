from odoo import models, api, _, fields
from odoo.exceptions import ValidationError


class DocumentTeamAccess(models.Model):
    _name = 'document.team.access'
    _description = 'Document Team Access'

    document_id = fields.Many2one('document.document', string="Document")
    workspace_id = fields.Many2one('document.workspace', string="Workspace")
    team_ids = fields.Many2many('document.team', string="Teams")
    share_option = fields.Selection([
        ('reader', 'Viewer'),
        ('writer', 'Editor')], 
        string='Share as', default='writer')
