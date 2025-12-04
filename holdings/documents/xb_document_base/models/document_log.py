from odoo import models, fields, api, _
from odoo.exceptions import UserError


class DocumentLog(models.Model):
    _name = 'document.log'
    _description = "Document Log"
    _order = "create_date DESC"

    name = fields.Text(string="Message")
    ttype = fields.Selection(
        [            
            ("upload", "Upload"),
            ("download", "Download"),
            ("delete", "Delete"),
            ("share", "Share"),
            ("packfile", "Packfile"),
            ("grouping", "Grouping"),
            ("edit", "Edit"),
            ("send", "Send"),
        ],
        string="Type",
    )
    document_id = fields.Many2one('document.document', string='Document')
    folder_id = fields.Many2one('document.workspace', string='Folder')
    user_id = fields.Many2one('res.users', string = 'User')


    def create_log(self,vals):
        document_log = self.create({
            "name": "The Upload file %s by %s" % (vals.get('name'),self.env.user.name),
            "ttype": "upload",
            "user_id": self.env.user.id,
            "document_id": vals.get('id'),
        })
        return document_log

    def delete_log(self,vals):
        self.create({
            "name": "The Delete file %s by %s" % (vals.name,self.env.user.name),
            "ttype": "delete",
            "user_id": self.env.user.id,
            "document_id": vals.id,
        })

    def download_log(self,vals):
        self.create({
            "name": "The Download file %s by %s" % (vals.name, self.env.user.name or "System"),
            "ttype": "download",
            "user_id": self.env.user.id,
            "document_id": vals.id,
        })

    def message_log(self, name = "", user = False, ttype = False, document = False ):
        log = self.create({
            "name": "The file %s" % name,
            "ttype": ttype,
            "user_id": user.id,
            "document_id": document.id,
        })
        return log

