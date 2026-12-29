import asyncio
import selectors
import psycopg

from pgvector.psycopg import register_vector_async
from app.core.config import settings


async def test_connection():
    async with await psycopg.AsyncConnection.connect(
        settings.DATABASE_URL
    ) as conn:

        cursor = await conn.execute("""
            SELECT
                current_database(),
                current_schema(),
                current_setting('search_path'),
                to_regtype('vector')::text,
                to_regtype('public.vector')::text
        """)

        print("Database check:", await cursor.fetchone())

        cursor = await conn.execute("""
            SELECT
                n.nspname,
                t.typname,
                t.oid
            FROM pg_type t
            JOIN pg_namespace n
                ON n.oid = t.typnamespace
            WHERE t.typname = 'vector'
        """)

        print("Vector type:", await cursor.fetchall())


        await register_vector_async(conn)

        print("Vector registration: SUCCESS")


if __name__ == "__main__":
    asyncio.run(
        test_connection(),
        loop_factory=lambda: asyncio.SelectorEventLoop(
            selectors.SelectSelector()
        )
    )