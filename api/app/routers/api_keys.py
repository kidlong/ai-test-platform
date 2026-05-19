from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.models.api_key import ApiKey
from app.schemas.auth import ApiKeyCreate, ApiKeyOut
from app.security import generate_api_key, pwd_context

router = APIRouter(prefix="/api-keys", tags=["api-keys"])

@router.post("", response_model=ApiKeyOut)
async def create_key(data: ApiKeyCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    raw_key = generate_api_key()
    key = ApiKey(user_id=user.id, key_hash=pwd_context.hash(raw_key), name=data.name)
    db.add(key)
    await db.commit()
    await db.refresh(key)
    out = ApiKeyOut.model_validate(key)
    out.key = raw_key  # type: ignore
    return out

@router.get("", response_model=list[ApiKeyOut])
async def list_keys(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ApiKey).where(ApiKey.user_id == user.id, ApiKey.revoked == False))
    return result.scalars().all()

@router.delete("/{key_id}")
async def revoke_key(key_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ApiKey).where(ApiKey.id == key_id, ApiKey.user_id == user.id))
    key = result.scalar_one_or_none()
    if not key:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Key not found")
    key.revoked = True
    await db.commit()
    return {"status": "revoked"}
