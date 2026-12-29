-- Migration: Allow string user IDs (e.g. Prisma CUID and UUID) in vibr_conversations.user_id
ALTER TABLE vibr_conversations
ALTER COLUMN user_id TYPE VARCHAR(255)
USING user_id::text;
