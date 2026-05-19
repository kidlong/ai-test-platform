from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.services.report_service import ReportService
from app.services.llm_orchestrator import LLMOrchestrator

router = APIRouter(prefix="/reports", tags=["reports"])

@router.get("/{run_id}")
async def get_report(run_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    service = ReportService(db)
    return await service.get_run_report(run_id)

@router.post("/{run_id}/analyze")
async def analyze_failure(run_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    orchestrator = LLMOrchestrator(db)
    return await orchestrator.analyze_failure(run_id)
