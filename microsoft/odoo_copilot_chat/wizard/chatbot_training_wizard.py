from odoo import models, fields, api
import json

class ChatbotTrainingWizard(models.TransientModel):
    _name = 'chatbot.training.wizard'
    _description = 'Wizard đào tạo Chatbot'

    config_id = fields.Many2one('chatbot.config', 'Cấu hình', required=True)
    training_data = fields.Text('Dữ liệu đào tạo', required=True, 
                               help='Nhập dữ liệu đào tạo theo format JSON')
    training_type = fields.Selection([
        ('faq', 'FAQ'),
        ('conversation', 'Hội thoại mẫu'),
        ('context', 'Ngữ cảnh kinh doanh')
    ], string='Loại đào tạo', default='faq')
    
    def action_train_bot(self):
        """Thực hiện đào tạo bot"""
        try:
            training_data = json.loads(self.training_data)
            
            if self.training_type == 'faq':
                self._train_faq_data(training_data)
            elif self.training_type == 'conversation':
                self._train_conversation_data(training_data)
            elif self.training_type == 'context':
                self._train_context_data(training_data)
                
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'message': 'Đào tạo bot thành công!',
                    'type': 'success'
                }
            }
        except Exception as e:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'message': f'Lỗi đào tạo: {str(e)}',
                    'type': 'danger'
                }
            }
    
    def _train_faq_data(self, faq_data):
        """Đào tạo dữ liệu FAQ"""
        faq_content = ""
        for item in faq_data:
            faq_content += f"Q: {item['question']}\nA: {item['answer']}\n\n"
        
        self.config_id.write({
            'faq_content': faq_content
        })
    
    def _train_conversation_data(self, conversation_data):
        """Đào tạo dữ liệu hội thoại"""
        # Cập nhật system prompt với examples
        examples = ""
        for conv in conversation_data:
            examples += f"User: {conv['user']}\nAssistant: {conv['assistant']}\n\n"
        
        new_prompt = f"{self.config_id.system_prompt}\n\nExamples:\n{examples}"
        self.config_id.write({
            'system_prompt': new_prompt
        })
    
    def _train_context_data(self, context_data):
        """Đào tạo dữ liệu ngữ cảnh"""
        context_info = ""
        for item in context_data:
            context_info += f"- {item['info']}\n"
        
        new_prompt = f"{self.config_id.system_prompt}\n\nBusiness Context:\n{context_info}"
        self.config_id.write({
            'system_prompt': new_prompt
        })