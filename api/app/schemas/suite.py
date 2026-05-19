from pydantic import BaseModel, HttpUrl
from typing import Optional


class SuiteCreate(BaseModel):
    name: str
    description: Optional[str] = None
    base_url: HttpUrl


class SuiteUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    base_url: Optional[HttpUrl] = None


class SuiteOut(BaseModel):
    id: str
    name: str
    description: Optional[str]
    base_url: str
    owner_id: str
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True
