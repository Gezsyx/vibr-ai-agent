import asyncio
import selectors
import psycopg
from pgvector import Vector
from pgvector.psycopg import register_vector_async

from app.core.config import settings
from app.knowledge.document_loader import load_documents
from app.knowledge.text_splitter import split_text
from app.knowledge.embedding_service import embedding_service


async def ingest_knowledge():

    documents = load_documents()

    if not documents:
        print("No knowledge documents found.")
        return

    total_chunks = 0

    async with await psycopg.AsyncConnection.connect(
        settings.DATABASE_URL
    ) as conn:

        await register_vector_async(conn)

        for document in documents:

            chunks = split_text(
                document["content"]
            )

            embeddings = embedding_service.embed_documents(
                chunks
            )

            for index, (chunk, embedding) in enumerate(
                zip(chunks, embeddings)
            ):

                await conn.execute(
                    """
                    INSERT INTO vibr_knowledge_documents
                    (
                        title,
                        content,
                        category,
                        source,
                        chunk_index,
                        embedding
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (source, chunk_index)
                    DO UPDATE SET
                        title = EXCLUDED.title,
                        content = EXCLUDED.content,
                        category = EXCLUDED.category,
                        embedding = EXCLUDED.embedding,
                        updated_at = NOW()
                    """,
                    (
                        document["title"],
                        chunk,
                        document["category"],
                        document["source"],
                        index,
                        Vector(embedding.tolist())
                    )
                )

                total_chunks += 1

        await conn.commit()

    print("Knowledge indexing completed.")
    print(f"Documents: {len(documents)}")
    print(f"Chunks processed: {total_chunks}")


if __name__ == "__main__":
    asyncio.run(
        ingest_knowledge(),
        loop_factory=lambda: asyncio.SelectorEventLoop(
            selectors.SelectSelector()
        )
    )