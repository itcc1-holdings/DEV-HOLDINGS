from odoo import models, fields, api, tools

class ChatbotAnalyticsReport(models.Model):
    _name = 'chatbot.analytics.report'
    _description = 'Báo cáo phân tích Chatbot'
    _auto = False
    _rec_name = 'date'

    date = fields.Date('Ngày')
    channel_id = fields.Many2one('mail.channel', 'Kênh chat')
    total_messages = fields.Integer('Tổng tin nhắn')
    bot_responses = fields.Integer('Phản hồi bot')
    handoff_count = fields.Integer('Số lần chuyển tiếp')
    avg_response_time = fields.Float('Thời gian phản hồi TB')
    satisfaction_avg = fields.Float('Điểm hài lòng TB')
    
    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW %s AS (
                SELECT
                    row_number() OVER () AS id,
                    DATE(cl.create_date) AS date,
                    cl.channel_id,
                    COUNT(*) AS total_messages,
                    COUNT(CASE WHEN cl.handled_by_bot = true THEN 1 END) AS bot_responses,
                    COUNT(CASE WHEN cl.handoff_requested = true THEN 1 END) AS handoff_count,
                    AVG(cl.response_time) AS avg_response_time,
                    AVG(cl.satisfaction_score) AS satisfaction_avg
                FROM chatbot_log cl
                GROUP BY DATE(cl.create_date), cl.channel_id
            )
        """ % self._table)

