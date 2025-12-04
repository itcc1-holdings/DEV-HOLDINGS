from odoo import http
from odoo.http import request
import json

class ChatbotController(http.Controller):
    
    @http.route('/chatbot/config', type='json', auth='public')
    def get_chatbot_config(self):
        """API để lấy cấu hình chatbot cho frontend"""
        config = request.env['chatbot.config'].sudo().get_active_config()
        if config:
            return {
                'active': config.active,
                'greeting_message': config.greeting_message,
                'language': config.language,
                'auto_reply': config.auto_reply
            }
        return {}
    
    @http.route('/chatbot/webhook', type='json', auth='public', csrf=False)
    def webhook_handler(self, **kwargs):
        """Webhook để nhận tin nhắn từ hệ thống bên ngoài"""
        try:
            data = json.loads(request.httprequest.data)
            
            # Xử lý webhook data
            channel_id = data.get('channel_id')
            message = data.get('message')
            
            if channel_id and message:
                channel = request.env['mail.channel'].sudo().browse(channel_id)
                if channel.exists():
                    # Xử lý tin nhắn
                    channel._handle_bot_response(message, None)
                    
            return {'status': 'success'}
            
        except Exception as e:
            return {'status': 'error', 'message': str(e)}
    
    @http.route('/chatbot/analytics', type='json', auth='user')
    def get_analytics(self, date_from=None, date_to=None):
        """API để lấy dữ liệu analytics"""
        ChatbotLog = request.env['chatbot.log']
        return ChatbotLog.get_analytics_data(date_from, date_to)