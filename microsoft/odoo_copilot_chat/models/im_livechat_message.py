from odoo import models, api

class ImLivechatMessage(models.Model):
    _inherit = 'mail.message'
    
    @api.model_create_multi
    def create(self, vals_list):
        """Override create để xử lý tin nhắn live chat"""
        messages = super().create(vals_list)
        
        for message in messages:
            # Chỉ xử lý tin nhắn trong live chat channel
            if (message.model == 'mail.channel' and 
                message.res_id and 
                message.message_type == 'comment' and
                message.author_id):
                
                channel = self.env['mail.channel'].browse(message.res_id)
                
                # Kiểm tra xem có nên bot xử lý không
                if channel._should_handle_by_bot(message.body, message.author_id):
                    # Xử lý bất đồng bộ để không làm chậm việc tạo tin nhắn
                    channel.with_delay()._handle_bot_response(
                        message.body, 
                        message.author_id
                    )
        
        return messages