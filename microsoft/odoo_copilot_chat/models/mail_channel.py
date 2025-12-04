from odoo import models, api, fields, _
from odoo.exceptions import UserError
import time
import re

class DiscussChannel(models.Model):
    _inherit = 'discuss.channel'
    
    chatbot_enabled = fields.Boolean('Chatbot kích hoạt', default=True)
    last_bot_message_time = fields.Datetime('Thời gian tin nhắn bot cuối')
    
    @api.model
    def _should_handle_by_bot(self, message_content, author_id):
        """Kiểm tra xem tin nhắn có nên được xử lý bởi bot không"""
        # Không xử lý tin nhắn của bot
        if not author_id or author_id.id == self.env.ref('base.user_root').id:
            return False
            
        # Không xử lý nếu chatbot không được kích hoạt
        if not self.chatbot_enabled:
            return False
            
        return True
    
    def _check_handoff_keywords(self, message_content):
        """Kiểm tra từ khóa chuyển tiếp"""
        config = self.env['chatbot.config'].get_active_config()
        if not config or not config.handoff_keywords:
            return False
            
        keywords = [kw.strip().lower() for kw in config.handoff_keywords.split(',')]
        message_lower = message_content.lower()
        
        return any(keyword in message_lower for keyword in keywords)
    
    def _handle_bot_response(self, user_message, author_id):
        """Xử lý phản hồi của bot"""
        start_time = time.time()
        
        config = self.env['chatbot.config'].get_active_config()
        if not config:
            return
            
        # Kiểm tra yêu cầu chuyển tiếp
        if self._check_handoff_keywords(user_message):
            self._notify_human_agents(user_message, author_id)
            self.env['chatbot.log'].create_log(
                channel_id=self.id,
                user_message=user_message,
                bot_response=_("Đã chuyển tiếp cho nhân viên"),
                handoff_requested=True,
                response_time=time.time() - start_time
            )
            return
            
        # Lấy lịch sử hội thoại gần đây
        conversation_history = self._get_conversation_history(limit=10)
        
        # Gọi API để lấy phản hồi
        bot_response = config._call_api(user_message, conversation_history)
        
        if bot_response:
            # Gửi phản hồi vào channel
            self.message_post(
                body=bot_response,
                message_type='comment',
                author_id=self.env.ref('base.user_root').id,
                subtype_xmlid='mail.mt_comment'
            )
            
            # Ghi log
            self.env['chatbot.log'].create_log(
                channel_id=self.id,
                user_message=user_message,
                bot_response=bot_response,
                response_time=time.time() - start_time,
                handled_by_bot=True
            )
            
            self.last_bot_message_time = fields.Datetime.now()
    
    def _get_conversation_history(self, limit=10):
        """Lấy lịch sử hội thoại"""
        messages = self.message_ids.filtered(
            lambda m: m.message_type == 'comment'
        ).sorted('create_date', reverse=True)[:limit]
        
        history = []
        for msg in reversed(messages):
            role = "assistant" if msg.author_id.id == self.env.ref('base.user_root').id else "user"
            history.append({
                "role": role,
                "content": msg.body or ""
            })
        
        return history
    
    def _notify_human_agents(self, message, author_id):
        """Thông báo cho nhân viên"""
        notification_message = _("""
        🤖 Yêu cầu chuyển tiếp từ chatbot
        
        Người dùng: %(user)s
        Tin nhắn: %(message)s
        
        Vui lòng hỗ trợ khách hàng này.
        """) % {
            'user': author_id.name if author_id else _('Khách'),
            'message': message
        }
        
        # Gửi thông báo cho tất cả nhân viên trong team
        operators = self.env['im_livechat.channel'].search([]).mapped('user_ids')
        for operator in operators:
            operator.notify_info(
                message=notification_message,
                title=_("Yêu cầu hỗ trợ từ chatbot")
            )