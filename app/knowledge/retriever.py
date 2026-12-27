
import psycopg

from pgvector import Vector
from pgvector.psycopg import register_vector_async

from app.core.config import settings
from app.knowledge.embedding_service import embedding_service


class KnowledgeRetriever:

    async def search(
        self,
        query: str,
        limit: int = 5,
        threshold: float = 0.65
    ):

        if not query.strip():
            return []

        query_embedding = embedding_service.embed_query(query)
        vector = Vector(query_embedding.tolist())

        async with await psycopg.AsyncConnection.connect(
            settings.DATABASE_URL
        ) as conn:

            await register_vector_async(conn)

            cursor = await conn.execute(
                """
                SELECT
                    id,
                    title,
                    content,
                    category,
                    source,
                    1 - (embedding <=> %s) AS similarity
                FROM vibr_knowledge_documents
                ORDER BY embedding <=> %s
                LIMIT %s
                """,
                (vector, vector, limit)
            )

            rows = await cursor.fetchall()

        results = []

        for row in rows:
            similarity = float(row[5])

            if similarity < threshold:
                continue

            results.append({
                "id": str(row[0]),
                "title": row[1],
                "content": row[2],
                "category": row[3],
                "source": row[4],
                "similarity": similarity
            })

        return results


knowledge_retriever = KnowledgeRetriever()
