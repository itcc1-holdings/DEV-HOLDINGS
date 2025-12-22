{
    'name': "Token Expiration",
    'name_vi_VN': 'Thời hạn Token',

    'summary': """
Generate, manage token expiration and token refreshing""",

    'summary_vi_VN': """
Tạo và quản lý hạn token và làm mới token tự động
    """,

    'description': """
Problem
=======
When you share an URL (E.g: a link to view certain documents, a link to the verification email of a newly created account, etc.), you will need to manage the *access time* of those URLs for data security. The expiration time of each URL is defined by a unique *token*.

System provides the *Default Token Lifetime* feature to allow users to set up the access time of all the URLs to a certain number of *days*. However, it's impossible to adjust the expiration time of each URL separately.

Solution
========
ERP software creates the **xb_token_expiration** module to support the shared *token* management. With this module, you can change the expiration time of each shared URL separately.

Editions Supported
==================
1. Community Edition
2. Enterprise Edition

    """,

    'description_vi_VN': """
Vấn đề
======
Khi bạn chia sẻ một đường dẫn bất kỳ (*Ví dụ như đường dẫn để xem tài liệu, đường dẫn xác nhận email khi đăng ký tài khoản,...*) bạn sẽ cần quản lý *thời hạn truy cập* của các đường dẫn đó để đảm bảo tính bảo mật của dữ liệu được chia sẻ. Thời gian hết hạn của mỗi đường dẫn được quy định bởi một *token* duy nhất.

Hệ thống cung cấp tính năng *Vòng đời Token mặc định* giúp người dùng thiết lập thời hạn truy cập của tất cả đường dẫn là bao nhiêu *ngày*. Tuy nhiên, nếu người dùng muốn điều chỉnh thời hạn của mỗi đường dẫn là khác nhau thì tính năng này chưa thể đáp ứng.

Giải pháp
=========
Phần mềm tạo ra mô-đun **xb_token_expiration** để quản lý tất cả các *token* khi người dùng chia sẻ đường dẫn. Từ đó, bạn có thể thay đổi thời hạn truy cập đường dẫn tùy theo nhu cầu.

Ấn bản được hỗ trợ
==================
1. Ấn bản Community
2. Ấn bản Enterprise

    """,

    'author': "Xboss",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/12.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Productivity',
    'version': '0.1',

    # any module necessary for this one to work correctly
    'depends': ['resource', 'base_setup'],

    # always loaded
    'data': [
        'data/cron_data.xml',
        'security/module_security.xml',
        'security/ir.model.access.csv',
        'views/res_config_view.xml',
        'views/rotating_token_views.xml',
    ],
    'images': [
        'static/description/main_screenshot.png'
    ],
    'installable': True,
    'auto_install': True,
    'license': 'Other proprietary'
}
