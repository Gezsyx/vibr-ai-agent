CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS vibr_knowledge_documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    title TEXT NOT NULL,

    content TEXT NOT NULL,

    category VARCHAR(100),

    source VARCHAR(255) NOT NULL,

    chunk_index INTEGER NOT NULL DEFAULT 0,

    embedding VECTOR(384) NOT NULL,

    metadata JSONB DEFAULT '{}'::jsonb,

    created_at TIMESTAMPTZ DEFAULT NOW(),

    updated_at TIMESTAMPTZ DEFAULT NOW()
);


CREATE INDEX IF NOT EXISTS
idx_vibr_knowledge_embedding
ON vibr_knowledge_documents
USING hnsw (embedding vector_cosine_ops);

ALTER TABLE vibr_knowledge_documents
ADD CONSTRAINT unique_knowledge_source_chunk
UNIQUE (source, chunk_index);


-- =================================================

-- =========================================
-- CONVERSATIONS
-- =========================================

CREATE TABLE IF NOT EXISTS vibr_conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    user_id VARCHAR(255) NOT NULL,

    title VARCHAR(255) NOT NULL DEFAULT 'New Conversation',

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- =========================================
-- CONVERSATION MESSAGES
-- =========================================

CREATE TABLE IF NOT EXISTS vibr_conversation_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    conversation_id UUID NOT NULL
        REFERENCES vibr_conversations(id)
        ON DELETE CASCADE,

    role VARCHAR(20) NOT NULL
        CHECK (role IN ('user', 'assistant')),

    content TEXT NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- =========================================
-- INDEXES
-- =========================================

CREATE INDEX IF NOT EXISTS idx_vibr_conversations_user
ON vibr_conversations(user_id, updated_at DESC);

CREATE INDEX IF NOT EXISTS idx_vibr_messages_conversation
ON vibr_conversation_messages(conversation_id, created_at ASC);


-- =========================================
-- UPDATE TIMESTAMP
-- =========================================

CREATE OR REPLACE FUNCTION update_vibr_conversation_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE vibr_conversations
    SET updated_at = NOW()
    WHERE id = NEW.conversation_id;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;


DROP TRIGGER IF EXISTS trigger_update_vibr_conversation_timestamp
ON vibr_conversation_messages;

CREATE TRIGGER trigger_update_vibr_conversation_timestamp
AFTER INSERT ON vibr_conversation_messages
FOR EACH ROW
EXECUTE FUNCTION update_vibr_conversation_timestamp();