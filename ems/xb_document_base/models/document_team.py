from odoo import fields, models


class DocumentTeam(models.Model):
    _name = 'document.team'
    _description = "Document Team"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name', required=True, tracking=True)
    leader_id = fields.Many2one('res.users', string='Leader', required=True, tracking=True, check_company=True)
    description = fields.Text(string='Description')
    member_ids = fields.Many2many('res.users', string='Members')
    count_member = fields.Integer(string='Members Count', compute='_compute_total_member')
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    active = fields.Boolean(string='Active', default=True)

    access_download = fields.Boolean(string="Download")
    access_share = fields.Boolean(string="Share")
    access_permission = fields.Boolean(string="Permission")
    access_unzip_file = fields.Boolean(string="Unzip file")
    access_print_qrcode = fields.Boolean(string="Print QrCode")
    access_grouping_document = fields.Boolean(string="Grouping document")
    access_pack_and_send_files = fields.Boolean(string="Pack and send files")
    access_pack_and_save_files = fields.Boolean(string="Pack and save files")
    access_lock = fields.Boolean(string="Lock")
    access_replace =fields.Boolean(string="Replace") 
    access_active_trash = fields.Boolean(string="Active trash")

    workspace_access_read_ids = fields.Many2many('document.workspace', 'document_workspace_read_team', 'document_team_id', 'document_workspace_id', string="Workspace Access Read")
    workspace_access_write_ids = fields.Many2many('document.workspace', 'document_workspace_write_team', 'document_team_id', 'document_workspace_id', string="Workspace Access Write")

    def _compute_total_member(self):
        for r in self:
            r.count_member = len(r.member_ids)
