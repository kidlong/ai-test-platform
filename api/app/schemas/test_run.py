from pydantic import BaseModel
from typing import Optional, Any


class RunCreate(BaseModel):
    test_id: str
    browser: Optional[str] = "chromium"
    headless: Optional[bool] = True
    env_vars: Optional[dict[str, Any]] = None


class RunOut(BaseModel):
    id: str
    test_id: str
    status: str
    browser: str
    headless: bool
    env_vars: Optional[dict[str, Any]]
    started_at: Optional[str]
    finished_at: Optional[str]
    created_at: str

    class Config:
        from_attributes = True


class RunStatusOut(BaseModel):
    id: str
    status: str
    progress_pct: float
    current_step: Optional[str]
    started_at: Optional[str]
    finished_at: Optional[str]
