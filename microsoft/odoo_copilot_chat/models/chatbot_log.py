from odoo import models, fields, api
from datetime import datetime

class ChatbotLog(models.Model):
    _name = 'chatbot.log'
    _description = 'Log hội thoại Chatbot'
    _order = 'create_date desc'

    channel_id = fields.Many2one('discuss.channel', 'Kênh chat', required=True)
    user_message = fields.Text('Tin nhắn người dùng', required=True)
    bot_response = fields.Text('Phản hồi bot')
    response_time = fields.Float('Thời gian phản hồi (giây)')
    
    # Metadata
    session_id = fields.Char('Session ID')
    user_ip = fields.Char('IP người dùng')
    user_agent = fields.Char('User Agent')
    
    # Analysis
    sentiment = fields.Selection([
        ('positive', 'Tích cực'),
        ('neutral', 'Trung tính'),
        ('negative', 'Tiêu cực')
    ], string='Cảm xúc')
    
    keywords = fields.Char('Từ khóa')
    handled_by_bot = fields.Boolean('Xử lý bởi bot', default=True)
    handoff_requested = fields.Boolean('Yêu cầu chuyển tiếp')
    
    satisfaction_score = fields.Float('Điểm hài lòng', help='Điểm từ 1-5')
    
    @api.model
    def create_log(self, channel_id, user_message, bot_response=None, 
                   response_time=0, **kwargs):
        """Tạo log mới"""
        vals = {
            'channel_id': channel_id,
            'user_message': user_message,
            'bot_response': bot_response,
            'response_time': response_time,
        }
        vals.update(kwargs)
        return self.create(vals)
    
    @api.model
    def get_analytics_data(self, date_from=None, date_to=None):
        """Lấy dữ liệu phân tích"""
        domain = []
        if date_from:
            domain.append(('create_date', '>=', date_from))
        if date_to:
            domain.append(('create_date', '<=', date_to))
            
        logs = self.search(domain)
        
        return {
            'total_conversations': len(logs),
            'bot_handled': len(logs.filtered('handled_by_bot')),
            'handoff_rate': len(logs.filtered('handoff_requested')) / len(logs) * 100 if logs else 0,
            'avg_response_time': sum(logs.mapped('response_time')) / len(logs) if logs else 0,
            'satisfaction_avg': sum(logs.mapped('satisfaction_score')) / len(logs.filtered('satisfaction_score')) if logs.filtered('satisfaction_score') else 0,
        }