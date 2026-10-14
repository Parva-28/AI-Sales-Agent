"""
Ask KHOJ — in-app help. Answers "how do I…?" from the written help guide
(services/help_guide.py) and says which button to light up for "Show me".
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.activity import record_usage
from app.core.entitlements import calling_blocker
from app.core.security import CurrentUser, get_current_user
from app.db import get_db
from app.services import help_guide
from app.services.persona import is_individual

router = APIRouter(prefix="/help", tags=["Help"])


class HelpQuestion(BaseModel):
    question: str = Field(min_length=2, max_length=300)
    language: str = Field("en", max_length=10)


@router.post("/ask")
async def ask(body: HelpQuestion, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    tenant = current.tenant
    # Whether calling is locked, and why, is worked out here so the answer can say so truthfully.
    blocker = None if is_individual(tenant.account_type) else await calling_blocker(db, tenant)
    result = await help_guide.answer(body.question.strip(), body.language, tenant.account_type, blocker)
    if result["source"] == "ai":
        record_usage(db, tenant.id, "ai_request", 1)
        await db.commit()
    return result
