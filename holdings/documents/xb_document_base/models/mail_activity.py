from odoo import api, models, fields, _


class MailActivity(models.Model):
    _inherit = 'mail.activity'

    # -----------------------------------------------------------------------------------
    #  CRUD
    # -----------------------------------------------------------------------------------

    @api.model_create_multi
    def create(self, vals_list):
        activities = super().create(vals_list)
        upload_activities = activities.filtered(lambda act: act.activity_category == 'upload_file')

        # link back documents and activities
        upload_documents_activities = upload_activities.filtered(lambda act: act.res_model == 'document.document')
        if upload_documents_activities:
            documents = self.env['document.document'].browse(upload_documents_activities.mapped('res_id'))
            for document, activity in zip(documents, upload_documents_activities):
                if not document.request_activity_id:
                    document.request_activity_id = activity.id

        # create underlying documents if related record is not a document
        doc_vals = [{
            'res_model': activity.res_model,
            'res_id': activity.res_id,
            'owner_id': activity.activity_type_id.default_user_id.id,
            'workspace_id': activity.activity_type_id.workspace_id.id,
            # 'tag_ids': [(6, 0, activity.activity_type_id.tag_ids.ids)],
            'name': activity.summary or activity.res_name or _('upload file request'),
            'request_activity_id': activity.id,
        } for activity in upload_activities.filtered(
            lambda act: act.res_model != 'document.document' and act.activity_type_id.workspace_id
        )]
        if doc_vals:
            self.env['document.document'].sudo().create(doc_vals)
        return activities

    #  ooooooooooo ooooo  oooo oooo   oooo  oooooooo8 ooooooooooo ooooo  ooooooo  oooo   oooo oooooooo8  
    #   888    88   888    88   8888o  88 o888     88 88  888  88  888 o888   888o 8888o  88 888         
    #   888ooo8     888    88   88 888o88 888             888      888 888     888 88 888o88  888oooooo  
    #   888         888    88   88   8888 888o     oo     888      888 888o   o888 88   8888         888 
    #  o888o         888oo88   o88o    88  888oooo88     o888o    o888o  88ooo88  o88o    88 o88oooo888  

    def _action_done(self, feedback=False, attachment_ids=None):
        if self and attachment_ids:
            documents = self.env['document.document'].search([
                ('request_activity_id', 'in', self.ids),
                ('attachment_id', '=', False)
            ])
            if documents:
                to_remove = self.env['document.document'].search([('attachment_id', '=', attachment_ids[0])])
                if to_remove:
                    to_remove.unlink()
                if not feedback:
                    feedback = _("Document Request: %s Uploaded by: %s", documents[0].name, self.env.user.name)
                documents.write({
                    'attachment_id': attachment_ids[0],
                    'request_activity_id': False
                })

        return super(MailActivity, self)._action_done(feedback=feedback, attachment_ids=attachment_ids)