{
    'name': "Documents Management",
    'name_vi_VN': "Quản lý Tài liệu",

    'summary': """
Store documents in different folders via versatile integration with other modules in Xboss, supports search, share and schedule activities for each document""",

    'summary_vi_VN': """
Quản lý tài liệu tập trung theo thư mục thông qua tích hợp linh hoạt với các phân hệ trong Xboss, hỗ trợ tìm kiếm, chia sẻ và thiết lập hành động tự động cho tài liệu""",

    'description': """

Problem
=======
The attached documents have been uploaded and managed in many records belonging to the different models. This has lead to the difficulties in the documents management.

Solution
========
Documents Management application can support you to upload documents to the ERP software, arrange and manage them according to the detailed rules more effectively.

Key Features
============
Allows setting up a directory tree to manage documents.

* Allows sorting and searching of unstructured documents using the tagging function.
* Search documents with multiple options.
* Allows setting automatic actions on documents. For example: automatically put in any folder, automatically set the owner for the document,...
* Allows sharing of documents internally or publicly with partners.
* Flexible configuration to integrate many different modules such as Sales and Human Resources, thereby allowing automatic creation of documents when there are one or more attachments on any interface.
* Flexible delegation by organizing teams with each member of the team/group. Each team/team has the right to download, read, edit, and delete team or own documents.

Supported Editions
==================
1. Community Edition
2. Enterprise Edition

    """,

    'description_vi_VN': """

Vấn đề
======
Trước đây, các tài liệu đính kèm được tải lên và quản lý rải rác ở nhiều bản ghi thuộc các đối tượng khác nhau giúp cho việc tìm kiếm gặp khó khăn.

Giải pháp
=========
Ứng dụng Quản lý tài liệu hỗ trợ bạn có thể tải các tài liệu lên trên hệ thống, sắp xếp và quản lý theo các thư mục cụ thể giúp tiết kiệm thời gian tìm kiếm.

Tính năng nổi bật
=================
* Cho phép thiết lập cây thư mục để quản lý tài liệu.
* Cho phép phân loại và tìm kiếm tài liệu phi cấu trúc bằng các sử dụng chức năng gắn thẻ.
* Tìm kiếm tài liệu với nhiều tùy chọn.
* Cho phép thiết lập các hành động tự động trên tài liệu. Ví dụ: tự động đưa vào một thư mục bất kỳ, tự động thiết lập chủ sở hữu cho tài liệu,...
* Cho phép chia sẻ tài liệu nội bộ hoặc công khai với các đối tác.
* Cấu hình linh hoạt để tích hợp nhiều phân hệ khác nhau như Bán hàng, Nhân sự, từ đó cho phép tự động tạo tài liệu khi có một hoặc nhiều tệp đính kèm trên một giao diện bất kỳ.
* Phân quyền linh hoạt bằng cách tổ chức các đội/nhóm với từng thành viên trong đội/nhóm. Mỗi đội/nhóm có quyền tải, đọc, sửa, xóa tài liệu của đội hoặc của chính mình.

Ấn bản được Hỗ trợ
==================
1. Ấn bản Community
2. Ấn bản Enterprise

    """,

    'author': "Xboss",
    'category': 'Productivity/Documents/Document',
    'version': '0.11.28',
    'depends': [
        'xb_token_expiration',
        'attachment_indexation',
        'xb_base',
        'xb_web_command_palette',
        'portal'
    ],
    'data': [
        'data/document_tag_category_data.xml',
        'data/document_tag_data.xml',
        'data/document_team_data.xml',
        'data/mail_activity_type_data.xml',
        'data/document_action_data.xml',
        'data/document_workspace_data.xml',
        'data/helpcentral_help_data.xml',
        'data/sequence.xml',
        'data/ir_actions_server.xml',
        'report/document_document_qr_code_report.xml',
        'security/module_security.xml',
        'security/ir.model.access.csv',
        'views/root_menu.xml',
        'views/document_tag_category_views.xml',
        'views/document_tag_views.xml',
        'views/document_action_views.xml',
        'views/document_team_views.xml',
        'views/document_workspace_views.xml',
        'views/document_document_views.xml',
        'views/document_share_layout.xml',
        'views/document_share_action_log_views.xml',
        'views/document_share_views.xml',
        'views/document_workspace_template.xml',
        'views/document_document_template.xml',
        'views/document_user_access.xml',
        'wizard/document_run_manual_rule_wizard_view.xml',
        'wizard/document_request_wizard.xml',
        'wizard/document_create_from_template_wizard.xml',
        'wizard/document_update_wizard.xml',
        'wizard/update_workspace_privacy_status_wizard.xml',
        'views/document_auto_generate_rule.xml',
        'views/res_config_settings_views.xml'
    ],
    'external_dependencies': {
        'python': ['qrcode']
    },
    'assets': {
        'web.assets_backend': [
            'xb_document_base/static/src/xml/document_kanban_record.xml',
            'xb_document_base/static/src/js/*',
            'xb_document_base/static/src/js/chatter/chatter_container.js',
            'xb_document_base/static/src/js/search/document_search_bar.js',
            'xb_document_base/static/src/js/search/view_dialogs.js',
            'xb_document_base/static/src/js/properties_panel/document_properties_field.js',
            'xb_document_base/static/src/js/properties_panel/properties_panel.js',
            'xb_document_base/static/src/js/properties_panel/properties_panel.xml',
            'xb_document_base/static/src/js/properties_panel/properties_panel.scss',
            'xb_document_base/static/src/scss/document_view.scss',
            'xb_document_base/static/src/scss/document_right_sidebar_widget.scss',
            'xb_document_base/static/src/xml/document_control_panel.xml',
            'xb_document_base/static/src/xml/document_templates.xml',
            'xb_document_base/static/src/xml/document_kanban_renderer.xml',
            'xb_document_base/static/src/xml/document_list_renderer.xml',
            'xb_document_base/static/src/xml/document_kanban_controller.xml',
            'xb_document_base/static/src/js/commands/document_command.xml',
            'xb_document_base/static/src/js/commands/document_command.js',
            'xb_document_base/static/src/js/commands/document_providers.js',

            'xb_document_base/static/src/views/**/*.xml',

        ],
        'web.assets_frontend': [
            'xb_document_base/static/src/scss/front_end.scss'
        ],
    },
    'demo': [
        'demo/document_document_demo.xml',
    ],
    'images': ['static/description/main_screenshot.png'],
    'installable': True, # Set application True after upgrading for v17
    'license': 'Other proprietary'
}
