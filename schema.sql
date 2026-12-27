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