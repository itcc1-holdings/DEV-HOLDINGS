def migrate(cr, version):
    """Migration script for odoo_copilot_chat 17.0.2.0.0"""
    
    # Add new columns if they don't exist
    cr.execute("""
        DO $$
        BEGIN
            -- Add provider_type column if not exists
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'chatbot_config' AND column_name = 'provider_type'
            ) THEN
                ALTER TABLE chatbot_config ADD COLUMN provider_type VARCHAR DEFAULT 'openai';
            END IF;
            
            -- Add Azure OpenAI specific columns
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'chatbot_config' AND column_name = 'azure_deployment_name'
            ) THEN
                ALTER TABLE chatbot_config ADD COLUMN azure_deployment_name VARCHAR;
            END IF;
            
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'chatbot_config' AND column_name = 'azure_api_version'
            ) THEN
                ALTER TABLE chatbot_config ADD COLUMN azure_api_version VARCHAR DEFAULT '2024-02-15-preview';
            END IF;
            
            -- Add Copilot Studio specific columns
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'chatbot_config' AND column_name = 'copilot_studio_endpoint'
            ) THEN
                ALTER TABLE chatbot_config ADD COLUMN copilot_studio_endpoint VARCHAR;
            END IF;
            
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'chatbot_config' AND column_name = 'copilot_studio_key'
            ) THEN
                ALTER TABLE chatbot_config ADD COLUMN copilot_studio_key VARCHAR;
            END IF;
            
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'chatbot_config' AND column_name = 'copilot_studio_project_id'
            ) THEN
                ALTER TABLE chatbot_config ADD COLUMN copilot_studio_project_id VARCHAR;
            END IF;
            
        END $$;
    """)
    
    # Update existing records to have provider_type = 'openai'
    cr.execute("""
        UPDATE chatbot_config 
        SET provider_type = 'openai' 
        WHERE provider_type IS NULL OR provider_type = '';
    """)
    
    # Make api_key nullable (remove NOT NULL constraint if exists)
    cr.execute("""
        DO $$
        BEGIN
            -- Check if api_key has NOT NULL constraint
            IF EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'chatbot_config' 
                AND column_name = 'api_key' 
                AND is_nullable = 'NO'
            ) THEN
                ALTER TABLE chatbot_config ALTER COLUMN api_key DROP NOT NULL;
            END IF;
        END $$;
    """)
    
    # Make api_endpoint nullable (remove NOT NULL constraint if exists)
    cr.execute("""
        DO $$
        BEGIN
            -- Check if api_endpoint has NOT NULL constraint
            IF EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_name = 'chatbot_config' 
                AND column_name = 'api_endpoint' 
                AND is_nullable = 'NO'
            ) THEN
                ALTER TABLE chatbot_config ALTER COLUMN api_endpoint DROP NOT NULL;
            END IF;
        END $$;
    """) 