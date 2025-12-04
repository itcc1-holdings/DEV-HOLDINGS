
{
    'name':'Attachment Preview',
    'version':'17.0.0.0.1',
    'summary':'Preview attached images and pdf files without downloading them',
    'description':"""
        Preview attached images and pdf files without downloading them.
        
        Ex: <field name="m2m_fields" widget="many2many_attachment_preview"/>
        
        <field name="m2m_fields" widget="many2many_attachment_preview" options="{'quick_preview': true}"/>
    """,
    'author': 'XBoss',
    'category': 'Services/Tools',
    'depends':[
        'web',
    ],
    'assets':{
        'web.assets_backend':[
            'xb_attachment_preview/static/src/**/*',
        ]
    },
    'installable': True,
    'application': False,
    "auto_install": False,
    "license": "OPL-1",
}
