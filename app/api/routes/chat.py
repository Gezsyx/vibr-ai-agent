
from fastapi import APIRouter, HTTPException

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.llm_service import llm_service
from app.prompts.system_prompt import VIBR_SYSTEM_PROMPT
from app.core.config import settings
from app.knowledge.retriever import knowledge_retriever

router = APIRouter(
    prefix="/chat",
    tags=["Chat"]
)


@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest):

    try:
        # 1. Ambil knowledge yang relevan
        knowledge = await knowledge_retriever.search(
            query=request.message,
            limit=5,
            threshold=0.65
        )

        # 2. Susun konteks dokumentasi
        if knowledge:
            context = "\n\n".join(
                [
                    f"""
Judul: {item['title']}
Kategori: {item['category']}
Informasi:
{item['content']}
"""
                    for item in knowledge
                ]
            )
        else:
            context = "Tidak ada dokumentasi yang relevan ditemukan."

        # 3. Gabungkan system prompt
        system_prompt = f"""
{VIBR_SYSTEM_PROMPT}

KONTEKS DOKUMENTASI VIBR:
<context>
{context}
</context>


ATURAN PENGGUNAAN DOKUMENTASI:
- Dokumentasi merupakan satu-satunya sumber kebenaran
  untuk informasi spesifik mengenai fitur Vibr.
- Jangan menyimpulkan bahwa suatu platform didukung
  hanya karena namanya disebut oleh pengguna.
- Jangan menganggap fitur berstatus Planned atau
  In Development sebagai fitur yang sudah tersedia.
- Jangan mengklaim fitur Released jika statusnya
  tidak tercantum dalam dokumentasi.
- Jika informasi tidak ditemukan, katakan bahwa
  informasi tersebut belum tersedia.
- Jangan mengarang prosedur penggunaan.
- Jawab menggunakan bahasa pengguna.
- Berikan jawaban yang jelas dan mudah dipahami.

"""

        # 4. Susun messages
        messages = [
            {
                "role": "system",
                "content": system_prompt
            }
        ]

        for item in request.history:
            messages.append({
                "role": item.role,
                "content": item.content
            })

        messages.append({
            "role": "user",
            "content": request.message
        })

        # 5. Generate jawaban melalui 9Router
        reply = await llm_service.generate_response(messages)

        return ChatResponse(
            reply=reply,
            model=settings.LLM_MODEL
        )

    except Exception as error:
        print(f"Chat error: {error}")

        raise HTTPException(
            status_code=502,
            detail="Failed to process chat request."
        )
