import psycopg

from app.core.config import settings


class ConversationService:

    async def create_conversation(
        self,
        user_id: str,
        title: str = "New Conversation"
    ) -> dict:

        async with await psycopg.AsyncConnection.connect(
            settings.DATABASE_URL
        ) as conn:

            cursor = await conn.execute(
                """
                INSERT INTO vibr_conversations (
                    user_id,
                    title
                )
                VALUES (%s, %s)
                RETURNING id, user_id, title, created_at, updated_at
                """,
                (user_id, title)
            )

            row = await cursor.fetchone()
            await conn.commit()

        return {
            "id": str(row[0]),
            "user_id": str(row[1]),
            "title": row[2],
            "created_at": row[3],
            "updated_at": row[4]
        }

    async def list_conversations(
        self,
        user_id: str
    ) -> list[dict]:

        async with await psycopg.AsyncConnection.connect(
            settings.DATABASE_URL
        ) as conn:

            cursor = await conn.execute(
                """
                SELECT id, title, created_at, updated_at
                FROM vibr_conversations
                WHERE user_id = %s
                ORDER BY updated_at DESC
                """,
                (user_id,)
            )

            rows = await cursor.fetchall()

        return [
            {
                "id": str(row[0]),
                "title": row[1],
                "created_at": row[2],
                "updated_at": row[3]
            }
            for row in rows
        ]

    async def get_conversation_messages(
        self,
        conversation_id: str,
        user_id: str,
        limit: int = 10
    ) -> list[dict]:

        async with await psycopg.AsyncConnection.connect(
            settings.DATABASE_URL
        ) as conn:

            # Pastikan conversation milik user
            cursor = await conn.execute(
                """
                SELECT id
                FROM vibr_conversations
                WHERE id = %s AND user_id = %s
                """,
                (conversation_id, user_id)
            )

            conversation = await cursor.fetchone()

            if not conversation:
                raise ValueError("Conversation not found.")

            # Ambil pesan terbaru, lalu urutkan dari lama ke baru
            cursor = await conn.execute(
                """
                SELECT id, role, content, created_at
                FROM (
                    SELECT id, role, content, created_at
                    FROM vibr_conversation_messages
                    WHERE conversation_id = %s
                    ORDER BY created_at DESC, id DESC
                    LIMIT %s
                ) AS recent_messages
                ORDER BY created_at ASC, id ASC
                """,
                (conversation_id, limit)
            )

            rows = await cursor.fetchall()

        return [
            {
                "id": str(row[0]),
                "role": row[1],
                "content": row[2],
                "created_at": row[3]
            }
            for row in rows
        ]

    async def add_message(
        self,
        conversation_id: str,
        user_id: str,
        role: str,
        content: str
    ) -> dict:

        if role not in ("user", "assistant"):
            raise ValueError("Invalid message role.")

        async with await psycopg.AsyncConnection.connect(
            settings.DATABASE_URL
        ) as conn:

            async with conn.transaction():

                # Kunci percakapan dan validasi pemiliknya
                cursor = await conn.execute(
                    """
                    SELECT id
                    FROM vibr_conversations
                    WHERE id = %s AND user_id = %s
                    FOR UPDATE
                    """,
                    (conversation_id, user_id)
                )

                if not await cursor.fetchone():
                    raise ValueError("Conversation not found.")

                cursor = await conn.execute(
                    """
                    INSERT INTO vibr_conversation_messages (
                        conversation_id,
                        role,
                        content
                    )
                    VALUES (%s, %s, %s)
                    RETURNING id, conversation_id, role, content, created_at
                    """,
                    (conversation_id, role, content)
                )

                row = await cursor.fetchone()

                # Judul otomatis menggunakan pesan pertama user
                if role == "user":
                    cursor = await conn.execute(
                        """
                        SELECT COUNT(*)
                        FROM vibr_conversation_messages
                        WHERE conversation_id = %s
                          AND role = 'user'
                        """,
                        (conversation_id,)
                    )

                    count = (await cursor.fetchone())[0]

                    if count == 1:
                        title = content.strip().replace("\n", " ")[:60]

                        await conn.execute(
                            """
                            UPDATE vibr_conversations
                            SET title = %s
                            WHERE id = %s
                            """,
                            (title or "New Conversation", conversation_id)
                        )

        return {
            "id": str(row[0]),
            "conversation_id": str(row[1]),
            "role": row[2],
            "content": row[3],
            "created_at": row[4]
        }

    async def delete_conversation(
        self,
        conversation_id: str,
        user_id: str
    ) -> bool:

        async with await psycopg.AsyncConnection.connect(
            settings.DATABASE_URL
        ) as conn:

            cursor = await conn.execute(
                """
                DELETE FROM vibr_conversations
                WHERE id = %s AND user_id = %s
                RETURNING id
                """,
                (conversation_id, user_id)
            )

            deleted = await cursor.fetchone()
            await conn.commit()

        return deleted is not None


conversation_service = ConversationService()