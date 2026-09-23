"""Tenant-owned saved filters. Segments always reflect current matching leads."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.activity import audit
from app.core.security import CurrentUser, get_current_user
from app.db import get_db
from app.models.db_models import LeadSegment

router = APIRouter(prefix="/lead-segments", tags=["Lead segments"])


class LeadFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")
    q: str = Field(default="", max_length=300)
    status: str = Field(default="", max_length=200)
    origin: Literal["", "discovered", "imported", "manual", "crm"] = ""
    source: str = Field(default="", max_length=100)
    oppType: Literal["", "job", "project", "tender", "post"] = ""
    minFit: int = Field(default=0, ge=0, le=100)
    hot: bool = False
    hasPhone: bool = False
    runId: str = Field(default="", max_length=40)
    location: str = Field(default="", max_length=100)
    industry: str = Field(default="", max_length=100)
    withinDays: int = Field(default=0, ge=0, le=365)
    sort: Literal["fit", "newest", "interest", "posted"] = "fit"

    @field_validator("status")
    @classmethod
    def valid_status(cls, value):
        allowed = {"new", "reviewed", "in_campaign", "contacted", "callback", "interested",
                   "not_interested", "handed_off", "do_not_call"}
        if value and not set(value.split(",")).issubset(allowed):
            raise ValueError("Unknown lead status")
        return value


class SegmentIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    filters: LeadFilters

    @field_validator("name")
    @classmethod
    def nonempty_name(cls, value):
        if not value.strip():
            raise ValueError("Give the segment a name")
        return value.strip()


def segment_out(row):
    return {"id": row.id, "name": row.name, "filters": row.filters, "updatedAt": row.updated_at.isoformat()}


@router.get("")
async def list_segments(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    rows = (await db.execute(select(LeadSegment).where(LeadSegment.tenant_id == current.tenant_id)
                             .order_by(LeadSegment.name))).scalars().all()
    return [segment_out(row) for row in rows]


@router.post("", status_code=201)
async def create_segment(body: SegmentIn, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    row = LeadSegment(tenant_id=current.tenant_id, name=body.name, filters=body.filters.model_dump())
    db.add(row)
    await db.flush()
    audit(db, "segment.created", tenant_id=current.tenant_id, actor_user_id=current.id, target_id=row.id)
    await db.commit()
    return segment_out(row)


async def _get(db, current, segment_id):
    row = (await db.execute(select(LeadSegment).where(LeadSegment.tenant_id == current.tenant_id,
                                                     LeadSegment.id == segment_id))).scalar_one_or_none()
    if not row:
        raise HTTPException(404, "Segment not found")
    return row


@router.put("/{segment_id}")
async def update_segment(segment_id: str, body: SegmentIn, current: CurrentUser = Depends(get_current_user),
                         db: AsyncSession = Depends(get_db)):
    row = await _get(db, current, segment_id)
    row.name, row.filters = body.name, body.filters.model_dump()
    audit(db, "segment.updated", tenant_id=current.tenant_id, actor_user_id=current.id, target_id=row.id)
    await db.commit()
    return segment_out(row)


@router.delete("/{segment_id}", status_code=204)
async def delete_segment(segment_id: str, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    row = await _get(db, current, segment_id)
    await db.delete(row)
    audit(db, "segment.deleted", tenant_id=current.tenant_id, actor_user_id=current.id, target_id=segment_id)
    await db.commit()
