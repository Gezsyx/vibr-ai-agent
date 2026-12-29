from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.config import settings
from app.core.security import get_user_id, verify_internal_api_key
from app.knowledge.retriever import knowledge_retriever
from app.prompts.system_prompt import VIBR_SYSTEM_PROMPT
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ConversationListResponse,
    ConversationMessagesResponse,
    DeleteConversationResponse,
)
from app.services.conversation_service import conversation_service
from app.services.llm_service import llm_service

router = APIRouter(
    prefix="/chat",
    tags=["Chat"]
)

MAX_HISTORY_MESSAGES = 10


@router.post(
    "/",
    response_model=ChatResponse,
    dependencies=[Depends(verify_internal_api_key)]
)
async def chat(
    request: ChatRequest,
    user_id: str = Depends(get_user_id)
):

    try:
        # 1. Buat atau validasi conversation
        if request.conversation_id is None:

            conversation = await conversation_service.create_conversation(
                user_id=user_id
            )

            conversation_id = conversation["id"]

        else:

            conversation_id = str(request.conversation_id)

            # Validasi kepemilikan conversation
            await conversation_service.get_conversation_messages(
                conversation_id=conversation_id,
                user_id=user_id,
                limit=1
            )

        # 2. Simpan pesan user
        await conversation_service.add_message(
            conversation_id=conversation_id,
            user_id=user_id,
            role="user",
            content=request.message
        )

        # 3. Ambil history dari database
        stored_messages = await conversation_service.get_conversation_messages(
            conversation_id=conversation_id,
            user_id=user_id,
            limit=MAX_HISTORY_MESSAGES + 1
        )

        # Pesan terakhir adalah pesan user saat ini.
        # Keluarkan agar tidak dikirim dua kali ke LLM.
        history = stored_messages[:-1][-MAX_HISTORY_MESSAGES:]

        # 4. Retrieve knowledge dari RAG
        knowledge = await knowledge_retriever.search(
            query=request.message,
            limit=5,
            threshold=0.65
        )

        # 5. Susun konteks dokumentasi
        if knowledge:
            context = "\n\n".join(
                [
                    f"""
Judul: {item['title']}
Kategori: {item['category']}
Similarity: {item['similarity']:.4f}

Informasi:
{item['content']}
"""
                    for item in knowledge
                ]
            )
        else:
            context = "Tidak ada dokumentasi yang relevan ditemukan."

        # 6. Susun system prompt
        system_prompt = f"""
{VIBR_SYSTEM_PROMPT}

KONTEKS DOKUMENTASI VIBR:
<context>
{context}
</context>

ATURAN PENGGUNAAN DOKUMENTASI:
- Dokumentasi merupakan sumber kebenaran untuk informasi
  spesifik mengenai fitur Vibr.
- Jangan menyimpulkan dukungan platform hanya dari
  penyebutan nama platform.
- Jangan menganggap fitur In Development atau Planned
  sebagai fitur yang sudah tersedia.
- Jika Availability adalah Not Available, jelaskan
  bahwa fitur belum dapat digunakan.
- Jangan mengarang prosedur penggunaan.
- Jika informasi tidak ditemukan, katakan bahwa
  informasi belum tersedia dalam dokumentasi.

ATURAN CONVERSATION MEMORY:
- Gunakan riwayat percakapan untuk memahami konteks
  pertanyaan pengguna.
- Pahami referensi seperti "fitur itu", "akun tersebut",
  dan "bagaimana caranya".
- Jangan meminta pengguna mengulang informasi yang
  sudah tersedia dalam riwayat percakapan.
- Jangan menganggap informasi dari percakapan sebelumnya
  sebagai fakta fitur jika bertentangan dengan dokumentasi.
- Dokumentasi Vibr tetap menjadi sumber kebenaran
  untuk informasi fitur.
- Jika pengguna mengganti topik, ikuti topik terbaru.
- Jawab menggunakan bahasa pengguna.
- Berikan jawaban yang jelas dan mudah dipahami.
"""

        # 7. Susun messages untuk LLM
        messages = [
            {
                "role": "system",
                "content": system_prompt
            }
        ]

        for item in history:
            messages.append({
                "role": item["role"],
                "content": item["content"]
            })

        messages.append({
            "role": "user",
            "content": request.message
        })

        # 8. Generate jawaban
        reply = await llm_service.generate_response(messages)

        # 9. Simpan jawaban assistant
        await conversation_service.add_message(
            conversation_id=conversation_id,
            user_id=user_id,
            role="assistant",
            content=reply
        )

        # 10. Return response
        return ChatResponse(
            conversation_id=conversation_id,
            reply=reply,
            model=settings.LLM_MODEL
        )

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except Exception as error:
        print(f"Chat error: {error}")

        raise HTTPException(
            status_code=502,
            detail="Failed to process chat request."
        )


@router.get(
    "/conversations",
    response_model=ConversationListResponse,
    dependencies=[Depends(verify_internal_api_key)]
)
async def list_conversations(
    user_id: str = Depends(get_user_id)
):
    try:
        conversations = await conversation_service.list_conversations(
            user_id=user_id
        )

        return ConversationListResponse(conversations=conversations)

    except Exception as error:
        print(f"List conversations error: {error}")

        raise HTTPException(
            status_code=502,
            detail="Failed to retrieve conversations."
        )


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=ConversationMessagesResponse,
    dependencies=[Depends(verify_internal_api_key)]
)
async def get_conversation_messages(
    conversation_id: UUID,
    limit: int = Query(default=50, ge=1, le=200),
    user_id: str = Depends(get_user_id)
):
    try:
        messages = await conversation_service.get_conversation_messages(
            conversation_id=str(conversation_id),
            user_id=user_id,
            limit=limit
        )

        return ConversationMessagesResponse(
            conversation_id=conversation_id,
            messages=messages
        )

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except Exception as error:
        print(f"Get conversation messages error: {error}")

        raise HTTPException(
            status_code=502,
            detail="Failed to retrieve conversation messages."
        )


@router.delete(
    "/conversations/{conversation_id}",
    response_model=DeleteConversationResponse,
    dependencies=[Depends(verify_internal_api_key)]
)
async def delete_conversation(
    conversation_id: UUID,
    user_id: str = Depends(get_user_id)
):
    try:
        deleted = await conversation_service.delete_conversation(
            conversation_id=str(conversation_id),
            user_id=user_id
        )

        if not deleted:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found."
            )

        return DeleteConversationResponse(
            conversation_id=conversation_id,
            deleted=True
        )

    except HTTPException:
        raise

    except Exception as error:
        print(f"Delete conversation error: {error}")

        raise HTTPException(
            status_code=502,
            detail="Failed to delete conversation."
        )
