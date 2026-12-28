
import asyncio
import selectors
import psycopg

from app.core.config import settings

from urllib.parse import urlparse

parsed = urlparse(settings.DATABASE_URL)

print("Loaded database host:", parsed.hostname)
print("Loaded database port:", parsed.port)

async def test_connection():
    try:
        async with await psycopg.AsyncConnection.connect(
            settings.DATABASE_URL,
            connect_timeout=15
        ) as conn:
            cursor = await conn.execute("SELECT version()")
            result = await cursor.fetchone()

            print("Database connection successful!")
            print(result[0])

    except Exception as error:
        print("Database connection failed:")
        print(error)


if __name__ == "__main__":
    asyncio.run(
        test_connection(),
        loop_factory=lambda: asyncio.SelectorEventLoop(
            selectors.SelectSelector()
        )
    )
