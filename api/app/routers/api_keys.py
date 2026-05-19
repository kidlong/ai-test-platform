"""API key management router (JWT only)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_user
from app.models.api_key import ApiKey
from app.models.user import User
from app.schemas import ApiKeyCreate, ApiKeyOut
from app.security import generate_api_key, pwd_context

router = APIRouter(tags=["api-keys"])


@router.post("/api-keys")
async def create_api_key(
    data: ApiKeyCreate,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    raw_key = generate_api_key()
    key_hash = pwd_context.hash(raw_key)
    api_key = ApiKey(
        user_id=current_user.id,
        key_hash=key_hash,
        name=data.name,
    )
    db.add(api_key)
    await db.commit()
    await db.refresh(api_key)
    out = ApiKeyOut.model_validate(api_key)
    return {**out.model_dump(), "key": raw_key}


@router.get("/api-keys", response_model=list[ApiKeyOut])
async def list_api_keys(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[ApiKeyOut]:
    result = await db.execute(
        select(ApiKey).where(
            ApiKey.user_id == current_user.id,
            ApiKey.revoked.is_(False),
        )
    )
    keys = result.scalars().all()
    return [ApiKeyOut.model_validate(k) for k in keys]


@router.delete("/api-keys/{key_id}")
async def revoke_api_key(
    key_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    result = await db.execute(
        select(ApiKey).where(
            ApiKey.id == key_id,
            ApiKey.user_id == current_user.id,
        )
    )
    api_key = result.scalar_one_or_none()
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found",
        )
    api_key.revoked = True
    await db.commit()
    return {"status": "revoked"}
