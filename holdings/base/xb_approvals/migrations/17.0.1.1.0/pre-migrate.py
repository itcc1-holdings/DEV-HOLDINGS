

def migrate(cr, version):
    
    cr.execute(r"""
        UPDATE request_approval_user_line
        SET state = 'new' WHERE state = 'draft'
    """)
