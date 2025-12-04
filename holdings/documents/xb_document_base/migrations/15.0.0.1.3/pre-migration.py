def migrate(cr, version):
    cr.execute("""ALTER TABLE document_run_manual_rule_wizard DROP COLUMN rule_id; """)
