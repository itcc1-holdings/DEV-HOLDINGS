/** @odoo-module **/

import { LivechatButton } from '@im_livechat/embed/common/livechat_button';
import { patch } from '@web/core/utils/patch';

patch(LivechatButton.prototype, {
    
    /**
     * Override để thêm logic chatbot
     */
    async _onClickLivechatButton() {
        const result = await this._super(...arguments);
        
        // Gửi tin nhắn chào hỏi từ bot nếu được cấu hình
        if (this.livechatData.chatbot_enabled) {
            setTimeout(() => {
                this._sendBotGreeting();
            }, 1000);
        }
        
        return result;
    },
    
    /**
     * Gửi tin nhắn chào hỏi từ bot
     */
    async _sendBotGreeting() {
        const config = await this._getChatbotConfig();
        if (config && config.greeting_message) {
            this._displayBotMessage(config.greeting_message);
        }
    },
    
    /**
     * Lấy cấu hình chatbot
     */
    async _getChatbotConfig() {
        try {
            const response = await this.env.services.rpc('/chatbot/config');
            return response;
        } catch (error) {
            console.error('Error getting chatbot config:', error);
            return null;
        }
    },
    
    /**
     * Hiển thị tin nhắn từ bot
     */
    _displayBotMessage(message) {
        if (this.thread) {
            this.thread.addMessage({
                id: Math.random(),
                body: message,
                author: {
                    id: -1,
                    name: 'Trợ lý AI'
                },
                message_type: 'comment',
                date: new Date()
            });
        }
    }
});