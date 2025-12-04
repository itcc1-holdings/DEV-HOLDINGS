{
    'name': 'Copilot Agent Live Chat',
    'version': '17.0.2.0.0',
    'category': 'Website/Live Chat',
    'summary': 'Tích hợp Copilot Agent với Odoo Live Chat',
    'description': """
    Module tích hợp Copilot Agent với Odoo Live Chat
    - Tự động trả lời tin nhắn bằng AI
    - Chuyển tiếp sang nhân viên khi cần
    - Ghi log và phân tích hội thoại  
    - Giao diện quản trị chatbot
    - Hỗ trợ OpenAI, Azure OpenAI và Microsoft Copilot Studio
    """,
    'author': 'Your Company',
    'depends': [
        'base',
        'mail',
        'im_livechat',
        'website',
        'web',
    ],
    'data': [
        'security/chatbot_security.xml',
        'security/ir.model.access.csv',
        'data/chatbot_data.xml',
        'views/chatbot_config_views.xml',
        'views/chatbot_log_views.xml',
        'views/chatbot_menu.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'odoo_copilot_chat/static/src/js/livechat_widget.js',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
    'sequence': 100,
    'license': 'LGPL-3',
}