import secrets

from fastapi import Header, HTTPException, status

from app.core.config import settings


async def verify_internal_api_key(
    x_internal_api_key: str = Header(..., alias="X-Internal-API-Key")
):
    if not secrets.compare_digest(
        x_internal_api_key,
        settings.INTERNAL_API_KEY
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid internal API key"
        )

    return True


async def get_user_id(
    x_user_id: str = Header(..., alias="X-User-ID")
) -> str:
    normalized = x_user_id.strip()

    if not normalized or len(normalized) > 255 or any(ch.isspace() for ch in normalized):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid X-User-ID header"
        )

    return normalized
