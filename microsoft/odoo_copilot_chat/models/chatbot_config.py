# models/chatbot_config.py
from odoo import models, fields, api
import requests
import json
import logging

_logger = logging.getLogger(__name__)

class ChatbotConfig(models.Model):
    _name = 'chatbot.config'
    _description = 'Cấu hình Chatbot Agent'
    _rec_name = 'name'

    name = fields.Char('Tên cấu hình', required=True)
    active = fields.Boolean('Kích hoạt', default=True)
    
    # Provider Configuration
    provider_type = fields.Selection([
        ('openai', 'OpenAI'),
        ('azure_openai', 'Azure OpenAI'),
        ('copilot_studio', 'Microsoft Copilot Studio')
    ], string='Nhà cung cấp AI', default='openai', required=True)
    
    # API Configuration
    api_endpoint = fields.Char('API Endpoint', default='https://api.openai.com/v1/chat/completions')
    api_key = fields.Char('API Key')
    api_model = fields.Char('Model', default='gpt-3.5-turbo')
    
    # Azure OpenAI specific fields
    azure_deployment_name = fields.Char('Azure Deployment Name')
    azure_api_version = fields.Char('Azure API Version', default='2024-02-15-preview')
    
    # Copilot Studio specific fields
    copilot_studio_endpoint = fields.Char('Copilot Studio Endpoint')
    copilot_studio_key = fields.Char('Copilot Studio Key')
    copilot_studio_project_id = fields.Char('Project ID')
    
    # Response Configuration
    language = fields.Selection([
        ('vi', 'Tiếng Việt'),
        ('en', 'English'),
        ('auto', 'Tự động')
    ], default='vi', string='Ngôn ngữ phản hồi')
    
    max_tokens = fields.Integer('Số token tối đa', default=150)
    temperature = fields.Float('Temperature', default=0.7)
    
    # Behavior Configuration
    auto_reply = fields.Boolean('Tự động trả lời', default=True)
    handoff_keywords = fields.Text('Từ khóa chuyển tiếp', 
                                  default='nhân viên,hỗ trợ,chuyển tiếp,human,agent')
    greeting_message = fields.Text('Tin nhắn chào hỏi', 
                                  default='Xin chào! Tôi là trợ lý AI. Tôi có thể giúp gì cho bạn?')
    
    # FAQ and Scripts
    faq_content = fields.Text('Nội dung FAQ')
    system_prompt = fields.Text('System Prompt', 
                               default='Bạn là trợ lý AI hỗ trợ khách hàng. Hãy trả lời một cách thân thiện và hữu ích.')
    
    @api.constrains('provider_type', 'api_key', 'copilot_studio_key')
    def _check_required_fields(self):
        """Kiểm tra các trường bắt buộc theo provider type"""
        for record in self:
            if record.provider_type == 'openai' and not record.api_key:
                raise models.ValidationError('API Key là bắt buộc cho OpenAI provider')
            elif record.provider_type == 'azure_openai' and not record.api_key:
                raise models.ValidationError('Azure API Key là bắt buộc cho Azure OpenAI provider')
            elif record.provider_type == 'copilot_studio' and not record.copilot_studio_key:
                raise models.ValidationError('Copilot Studio Key là bắt buộc cho Microsoft Copilot Studio provider')
    
    @api.model
    def get_active_config(self):
        """Lấy cấu hình chatbot đang hoạt động"""
        return self.search([('active', '=', True)], limit=1)
    
    def test_api_connection(self):
        """Test kết nối API"""
        try:
            response = self._call_api("Hello, this is a test message")
            if response:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'message': 'Kết nối API thành công!',
                        'type': 'success'
                    }
                }
        except Exception as e:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'message': f'Lỗi kết nối API: {str(e)}',
                    'type': 'danger'
                }
            }
    
    def _call_api(self, message, conversation_history=None):
        """Gọi API dựa trên provider type"""
        if self.provider_type == 'openai':
            return self._call_openai_api(message, conversation_history)
        elif self.provider_type == 'azure_openai':
            return self._call_azure_openai_api(message, conversation_history)
        elif self.provider_type == 'copilot_studio':
            return self._call_copilot_studio_api(message, conversation_history)
        return None
    
    def _call_openai_api(self, message, conversation_history=None):
        """Gọi OpenAI API"""
        if not self.api_endpoint or not self.api_key:
            return None
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.api_key}'
        }
        
        messages = [
            {"role": "system", "content": self.system_prompt}
        ]
        
        # Thêm lịch sử hội thoại nếu có
        if conversation_history:
            messages.extend(conversation_history)
            
        messages.append({"role": "user", "content": message})
        
        data = {
            "model": self.api_model,
            "messages": messages,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature
        }
        
        try:
            response = requests.post(
                self.api_endpoint,
                headers=headers,
                json=data,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            if 'choices' in result and len(result['choices']) > 0:
                return result['choices'][0]['message']['content']
                
        except Exception as e:
            _logger.error(f"OpenAI API call failed: {str(e)}")
            return None
            
        return None
    
    def _call_azure_openai_api(self, message, conversation_history=None):
        """Gọi Azure OpenAI API"""
        if not self.api_endpoint or not self.api_key or not self.azure_deployment_name:
            return None
            
        headers = {
            'Content-Type': 'application/json',
            'api-key': self.api_key
        }
        
        messages = [
            {"role": "system", "content": self.system_prompt}
        ]
        
        if conversation_history:
            messages.extend(conversation_history)
            
        messages.append({"role": "user", "content": message})
        
        data = {
            "messages": messages,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature
        }
        
        # Azure OpenAI endpoint format
        azure_url = f"{self.api_endpoint}/openai/deployments/{self.azure_deployment_name}/chat/completions?api-version={self.azure_api_version}"
        
        try:
            response = requests.post(
                azure_url,
                headers=headers,
                json=data,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            if 'choices' in result and len(result['choices']) > 0:
                return result['choices'][0]['message']['content']
                
        except Exception as e:
            _logger.error(f"Azure OpenAI API call failed: {str(e)}")
            return None
            
        return None
    
    def _call_copilot_studio_api(self, message, conversation_history=None):
        """Gọi Microsoft Copilot Studio API"""
        if not self.copilot_studio_endpoint or not self.copilot_studio_key:
            return None
            
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.copilot_studio_key}'
        }
        
        # Copilot Studio payload format
        data = {
            "messages": [
                {
                    "role": "user",
                    "content": message
                }
            ],
            "stream": False
        }
        
        # Add conversation history if available
        if conversation_history:
            data["messages"] = conversation_history + data["messages"]
        
        try:
            response = requests.post(
                self.copilot_studio_endpoint,
                headers=headers,
                json=data,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            if 'choices' in result and len(result['choices']) > 0:
                return result['choices'][0]['message']['content']
                
        except Exception as e:
            _logger.error(f"Copilot Studio API call failed: {str(e)}")
            return None
            
        return None