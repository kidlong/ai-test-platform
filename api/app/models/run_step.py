import uuid
from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, String, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base


class RunStep(Base):
    __tablename__ = "run_steps"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id = Column(UUID(as_uuid=True), ForeignKey("test_runs.id"), nullable=False)
    step_id = Column(String(64), nullable=False)
    status = Column(String(20), default="pending")
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
    error_msg = Column(Text, nullable=True)
    screenshot_path = Column(String(512), nullable=True)
    healed = Column(Boolean, default=False)
    original_selector = Column(String(512), nullable=True)
    healed_selector = Column(String(512), nullable=True)
