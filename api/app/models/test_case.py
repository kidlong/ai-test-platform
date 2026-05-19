import uuid
from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from app.database import Base


class TestCase(Base):
    __tablename__ = "test_cases"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    suite_id = Column(UUID(as_uuid=True), ForeignKey("suites.id"), nullable=False)
    name = Column(String(255), nullable=False)
    natural_language_spec = Column(Text, nullable=False)
    steps_json = Column(JSONB, default=list)
    selectors_version = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
