# Part of Odoo. See LICENSE file for full copyright and licensing details.

from werkzeug.exceptions import NotFound

from odoo import http
from odoo.http import request
from odoo.addons.mail.controllers.message_reaction import MessageReactionController as BaseMessageReactionController


class MessageReactionController(BaseMessageReactionController):
    @http.route()
    def mail_message_add_reaction(self, message_id, content, action):
        request.update_context(add_message_reaction=True)
        return super().mail_message_add_reaction(message_id, content, action)
