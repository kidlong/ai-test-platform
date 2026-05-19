from pydantic import BaseModel
from typing import Optional, Any


class TestCaseCreate(BaseModel):
    suite_id: str
    name: str
    natural_language_spec: str


class TestCaseUpdate(BaseModel):
    name: Optional[str] = None
    natural_language_spec: Optional[str] = None
    steps_json: Optional[list[dict[str, Any]]] = None


class TestCaseOut(BaseModel):
    id: str
    suite_id: str
    name: str
    natural_language_spec: str
    steps_json: list[dict[str, Any]]
    selectors_version: int
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class GenerateStepsRequest(BaseModel):
    natural_language_spec: str
