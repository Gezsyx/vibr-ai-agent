import sys
from datetime import datetime, timezone
from types import ModuleType
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from fastapi.testclient import TestClient

if "app.knowledge.retriever" not in sys.modules:
    _mock_retriever_module = ModuleType("app.knowledge.retriever")
    _mock_retriever_module.knowledge_retriever = MagicMock()
    sys.modules["app.knowledge.retriever"] = _mock_retriever_module

from app.core.config import settings
from app.main import app


client = TestClient(app)

VALID_HEADERS = {
    "X-Internal-API-Key": settings.INTERNAL_API_KEY,
    "X-User-ID": "cmxdeb1vt0003nm2kdg1sog6w",
}


def test_rejects_invalid_internal_api_key():
    response = client.get(
        "/api/v1/chat/conversations",
        headers={
            "X-Internal-API-Key": "wrong-key",
            "X-User-ID": "cmxdeb1vt0003nm2kdg1sog6w",
        },
    )

    assert response.status_code == 401


def test_rejects_blank_user_id():
    response = client.get(
        "/api/v1/chat/conversations",
        headers={
            "X-Internal-API-Key": settings.INTERNAL_API_KEY,
            "X-User-ID": "   ",
        },
    )

    assert response.status_code == 400


def test_post_chat_accepts_cuid_user_id():
    conv_id = str(uuid4())
    now = datetime.now(timezone.utc)

    with (
        patch(
            "app.api.routes.chat.conversation_service.create_conversation",
            new=AsyncMock(return_value={"id": conv_id, "user_id": VALID_HEADERS["X-User-ID"], "title": "New Conversation", "created_at": now, "updated_at": now}),
        ) as create_mock,
        patch(
            "app.api.routes.chat.conversation_service.add_message",
            new=AsyncMock(return_value={}),
        ) as add_msg_mock,
        patch(
            "app.api.routes.chat.conversation_service.get_conversation_messages",
            new=AsyncMock(return_value=[{"id": str(uuid4()), "role": "user", "content": "Apa itu Vibr?", "created_at": now}]),
        ),
        patch(
            "app.api.routes.chat.knowledge_retriever.search",
            new=AsyncMock(return_value=[]),
        ),
        patch(
            "app.api.routes.chat.llm_service.generate_response",
            new=AsyncMock(return_value="Vibr adalah aplikasi manajemen media sosial."),
        ),
    ):
        response = client.post(
            "/api/v1/chat/",
            json={"message": "Apa itu Vibr?"},
            headers=VALID_HEADERS,
        )

    assert response.status_code == 200
    body = response.json()
    assert body["conversation_id"] == conv_id
    assert body["reply"] == "Vibr adalah aplikasi manajemen media sosial."
    create_mock.assert_awaited_once_with(user_id="cmxdeb1vt0003nm2kdg1sog6w")
    assert add_msg_mock.await_count == 2


def test_list_conversations_accepts_cuid_and_uuid():
    conv_id = str(uuid4())
    now = datetime.now(timezone.utc)

    with patch(
        "app.api.routes.chat.conversation_service.list_conversations",
        new=AsyncMock(
            return_value=[
                {
                    "id": conv_id,
                    "title": "Pertanyaan pertama",
                    "created_at": now,
                    "updated_at": now,
                }
            ]
        ),
    ) as list_mock:
        response = client.get(
            "/api/v1/chat/conversations",
            headers=VALID_HEADERS,
        )

    assert response.status_code == 200
    body = response.json()
    assert len(body["conversations"]) == 1
    assert body["conversations"][0]["id"] == conv_id
    list_mock.assert_awaited_once_with(user_id="cmxdeb1vt0003nm2kdg1sog6w")


def test_get_conversation_messages_returns_messages():
    conv_id = str(uuid4())
    msg_id = str(uuid4())
    now = datetime.now(timezone.utc)

    with patch(
        "app.api.routes.chat.conversation_service.get_conversation_messages",
        new=AsyncMock(
            return_value=[
                {
                    "id": msg_id,
                    "role": "user",
                    "content": "Halo",
                    "created_at": now,
                }
            ]
        ),
    ) as get_mock:
        response = client.get(
            f"/api/v1/chat/conversations/{conv_id}/messages?limit=20",
            headers=VALID_HEADERS,
        )

    assert response.status_code == 200
    body = response.json()
    assert body["conversation_id"] == conv_id
    assert body["messages"][0]["id"] == msg_id
    assert body["messages"][0]["role"] == "user"
    get_mock.assert_awaited_once_with(
        conversation_id=conv_id,
        user_id="cmxdeb1vt0003nm2kdg1sog6w",
        limit=20,
    )


def test_get_conversation_messages_returns_404_when_not_owned():
    conv_id = str(uuid4())

    with patch(
        "app.api.routes.chat.conversation_service.get_conversation_messages",
        new=AsyncMock(side_effect=ValueError("Conversation not found.")),
    ):
        response = client.get(
            f"/api/v1/chat/conversations/{conv_id}/messages",
            headers=VALID_HEADERS,
        )

    assert response.status_code == 404


def test_delete_conversation_success_and_not_found():
    conv_id = str(uuid4())

    with patch(
        "app.api.routes.chat.conversation_service.delete_conversation",
        new=AsyncMock(return_value=True),
    ) as delete_mock:
        response = client.delete(
            f"/api/v1/chat/conversations/{conv_id}",
            headers=VALID_HEADERS,
        )

    assert response.status_code == 200
    assert response.json() == {"conversation_id": conv_id, "deleted": True}
    delete_mock.assert_awaited_once_with(
        conversation_id=conv_id,
        user_id="cmxdeb1vt0003nm2kdg1sog6w",
    )

    with patch(
        "app.api.routes.chat.conversation_service.delete_conversation",
        new=AsyncMock(return_value=False),
    ):
        not_found = client.delete(
            f"/api/v1/chat/conversations/{conv_id}",
            headers=VALID_HEADERS,
        )

    assert not_found.status_code == 404
