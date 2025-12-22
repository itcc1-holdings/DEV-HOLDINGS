from odoo import fields, models, api, _


class DocumentShareActionLog(models.Model):
    _name = "document.share.action.log"
    _description = "Share Document Action Log"
    _rec_name = 'document_share_id'
    _order = "create_date desc"

    document_share_id = fields.Many2one(
        'document.share', 'Share Document',
        index=True, required=True, ondelete='cascade')
    action_type = fields.Selection(
        [('view', 'View'), ('download', 'Download')],
        string='Action Type', required=True)
    ip = fields.Char(string='Internet Protocol')
    create_date = fields.Datetime(string='Date', readonly=True)

    def _prepare_action_log_values_from_route(self, **route_values):
        action_log_values = dict((fname, route_values[fname]) for fname in self._fields if fname in route_values)
        if action_log_values.get('action_type') not in self._fields['action_type'].get_values(self.env):
            action_log_values['action_type'] = 'view'
        return action_log_values

    @api.model
    def add_action_log(self, token, **route_values):
        """
        Create a log for a share document action
        """
        if not route_values.get('document_share_id'):
            document_share = self.env['document.share'].sudo().search([('access_token', '=', token)], limit=1)
            if not document_share:
                return None
            route_values['document_share_id'] = document_share.id

        action_log_values = self._prepare_action_log_values_from_route(**route_values)
        return self.create(action_log_values)
