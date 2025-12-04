def fill_workspace_all_readable_team_ids(cr):
    cr.execute("""
        CREATE TABLE IF NOT EXISTS document_workspace_all_readable_team (
            document_workspace_id INTEGER NOT NULL REFERENCES document_workspace ON DELETE CASCADE,
            document_team_id INTEGER NOT NULL REFERENCES document_team ON DELETE CASCADE
        )""")
    cr.execute("""
        INSERT INTO document_workspace_all_readable_team (document_workspace_id, document_team_id)
        SELECT document_workspace_id, document_team_id FROM document_workspace_write_team
        UNION
        SELECT document_workspace_id, document_team_id FROM document_workspace_read_team
        UNION
        SELECT document_workspace_id, document_team_id FROM document_workspace_specific_team
        """)


def fill_workspace_all_readable_user_ids(cr):
    cr.execute("""
        CREATE TABLE IF NOT EXISTS document_workspace_all_readable_user (
            document_workspace_id INTEGER NOT NULL REFERENCES document_workspace ON DELETE CASCADE,
            res_users_id INTEGER NOT NULL REFERENCES res_users ON DELETE CASCADE
        )""")
    cr.execute("""
        INSERT INTO document_workspace_all_readable_user (document_workspace_id, res_users_id)
        SELECT document_workspace_id, res_users_id FROM document_workspace_write_user
        UNION
        SELECT document_workspace_id, res_users_id FROM document_workspace_read_user
        UNION
        SELECT document_workspace_id, res_users_id FROM document_workspace_specific_user
        """)


def fill_workspace_all_readable_group_ids(cr):
    cr.execute("""
        CREATE TABLE IF NOT EXISTS document_workspace_all_readable_group (
            document_workspace_id INTEGER NOT NULL REFERENCES document_workspace ON DELETE CASCADE,
            res_groups_id INTEGER NOT NULL REFERENCES res_groups ON DELETE CASCADE
        )""")
    cr.execute("""
        INSERT INTO document_workspace_all_readable_group (document_workspace_id, res_groups_id)
        SELECT document_workspace_id, res_groups_id FROM document_workspace_write_group
        UNION
        SELECT document_workspace_id, res_groups_id FROM document_workspace_read_group
        UNION
        SELECT document_workspace_id, res_groups_id FROM document_workspace_specific_group
        """)


def migrate(cr, version):
    fill_workspace_all_readable_team_ids(cr)
    fill_workspace_all_readable_user_ids(cr)
    fill_workspace_all_readable_group_ids(cr)
