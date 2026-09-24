"""
Business profile router — AI business understanding, profile editing, product
subscription choice, and suitability review requests.
"""

import logging
from typing import Any, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.activity import audit, notify, record_usage
from app.core.security import CurrentUser, client_ip, get_current_user
from app.core.serializers import profile_out, tenant_out
from app.db import get_db
from app.models.db_models import BusinessProfile, User, utcnow
from app.services.business_analyzer import analyze_business, recheck_offering
from app.services.buyer_channels import refresh_channels
from app.services.documents import SUPPORTED_EXTENSIONS, extract_text
from app.services.gemini_service import gemini_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/business", tags=["Business"])

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_FILES = 5


async def get_profile(db: AsyncSession, tenant_id: str) -> BusinessProfile:
    profile = (
        await db.execute(select(BusinessProfile).where(BusinessProfile.tenant_id == tenant_id))
    ).scalar_one_or_none()
    if not profile:
        profile = BusinessProfile(tenant_id=tenant_id)
        db.add(profile)
        await db.flush()
    return profile


async def notify_platform_admins(db: AsyncSession, title: str, body: str, link: str) -> None:
    admins = (await db.execute(select(User).where(User.role == "platform_admin"))).scalars().all()
    for tenant_id in {a.tenant_id for a in admins}:
        notify(db, tenant_id, "admin.review_required", title, body, link)


@router.get("/profile")
async def read_profile(current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    profile = await get_profile(db, current.tenant_id)
    await db.commit()
    return profile_out(profile)


@router.post("/analyze")
async def analyze(
    request: Request,
    website: str = Form(""),
    description: str = Form(""),
    files: list[UploadFile] = File(default=[]),
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not gemini_service.is_configured():
        raise HTTPException(503, "No AI provider is configured on the server.")
    if not website.strip() and not description.strip() and not files:
        raise HTTPException(400, "Provide your website, a description, or at least one document.")
    if len(files) > MAX_FILES:
        raise HTTPException(400, f"Upload at most {MAX_FILES} documents.")

    documents: list[tuple[str, str]] = []
    doc_meta: list[dict[str, Any]] = []
    for f in files:
        data = await f.read()
        if len(data) > MAX_UPLOAD_BYTES:
            raise HTTPException(400, f"{f.filename} is larger than 10 MB.")
        try:
            text = extract_text(f.filename or "", data)
        except ValueError as e:
            raise HTTPException(400, str(e))
        except Exception:
            logger.exception("Document parse failed: %s", f.filename)
            raise HTTPException(400, f"Could not read {f.filename}. Supported: {', '.join(SUPPORTED_EXTENSIONS)}")
        documents.append((f.filename or "document", text))
        doc_meta.append({"filename": f.filename, "characters": len(text)})

    try:
        result = await analyze_business(website.strip(), description, documents, current.tenant.account_type,
                                        current.tenant.name)
    except ValueError as e:
        raise HTTPException(422, str(e))
    except Exception:
        logger.exception("Business analysis failed")
        raise HTTPException(502, "The AI could not analyze your business right now. Please try again.")

    profile = await get_profile(db, current.tenant_id)
    profile.company_name = result["company_name"] or profile.company_name or current.tenant.name
    profile.website = website.strip() or profile.website
    profile.industry = result["industry"]
    profile.location = result["location"]
    profile.description = result["description"] or description.strip()
    profile.services = result["services"]
    profile.value_propositions = result["value_propositions"]
    profile.icp = result["icp"]
    profile.faqs = result["faqs"]
    profile.search_queries = result["search_queries"]
    profile.source_documents = doc_meta + [{"url": p["url"], "title": p["title"]} for p in result["pages"]]
    profile.raw_context = result["raw_context"]
    profile.validation_status = result["validation_status"]
    profile.validation_reason = result["validation_reason"]
    profile.validation_confidence = result["validation_confidence"]
    profile.reviewed_by = "AI" if result["validation_status"] != "needs_review" else None
    profile.reviewed_at = utcnow() if result["validation_status"] != "needs_review" else None
    profile.analyzed_at = utcnow()
    # Journey step 3: where this business's buyers post. A failure leaves discovery on
    # the persona defaults, and the first discovery run tries again.
    profile.buyer_channels = None
    planned = await refresh_channels(profile, current.tenant.account_type)

    record_usage(db, current.tenant_id, "ai_request", 2 if planned else 1, profile.id)
    audit(db, "business.analyzed", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="business_profile", target_id=profile.id,
          detail={"validation": result["validation_status"], "pages": len(result["pages"]), "documents": len(documents)},
          ip=client_ip(request))

    if result["validation_status"] == "needs_review":
        notify(db, current.tenant_id, "validation.pending", "Your offering is under review",
               "Our team is reviewing your products/services before AI calling is enabled. Discovery is available now.",
               "/onboarding")
        await notify_platform_admins(db, f"Review required: {profile.company_name}",
                                     result["validation_reason"], "/admin?tab=approvals")
    elif result["validation_status"] == "rejected":
        notify(db, current.tenant_id, "validation.rejected", "Offering not eligible for AI calling",
               result["validation_reason"], "/onboarding")
    else:
        notify(db, current.tenant_id, "validation.approved", "Business profile ready",
               "Your offering was validated for AI selling. Start discovering leads.", "/discover")

    await db.commit()
    return {**profile_out(profile), "fetchErrors": result["fetch_errors"]}


class ManualSetup(BaseModel):
    companyName: str
    description: str


@router.post("/manual")
async def manual_setup(
    body: ManualSetup,
    request: Request,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Journey step 2 without the AI, for customers who only want AI calling.

    Someone who uploads their own list has no reason to have their website crawled,
    and on a server with no AI key `/analyze` cannot run at all. Nothing here is
    invented: the customer's own words are stored as written. Because no check was
    made of whether the offering suits AI selling, it goes to an administrator —
    the same queue an inconclusive AI verdict uses.
    """
    name, description = body.companyName.strip(), body.description.strip()
    if not name or not description:
        raise HTTPException(400, "Give your company name and describe what you sell.")

    profile = await get_profile(db, current.tenant_id)
    profile.company_name = name
    profile.description = description
    profile.validation_status = "needs_review"
    profile.validation_reason = "Entered by the customer without AI analysis, so the offering has not been checked for AI selling."
    profile.validation_confidence = 0.0
    profile.reviewed_by = None
    profile.reviewed_at = None
    profile.analyzed_at = utcnow()

    notify(db, current.tenant_id, "validation.pending", "Your offering is under review",
           "You set your profile up yourself, so an administrator checks it before AI calling is enabled.",
           "/onboarding")
    await notify_platform_admins(db, f"Review required: {name}", profile.validation_reason, "/admin?tab=approvals")
    audit(db, "business.manual_setup", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="business_profile", target_id=profile.id,
          ip=client_ip(request))
    await db.commit()
    return profile_out(profile)


class ProfileUpdate(BaseModel):
    companyName: Optional[str] = None
    website: Optional[str] = None
    industry: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    services: Optional[list[dict[str, Any]]] = None
    valuePropositions: Optional[list[str]] = None
    icp: Optional[dict[str, list[str]]] = None
    faqs: Optional[list[dict[str, str]]] = None
    searchQueries: Optional[list[str]] = None


@router.put("/profile")
async def update_profile(
    body: ProfileUpdate,
    request: Request,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    profile = await get_profile(db, current.tenant_id)
    mapping = {
        "companyName": "company_name", "website": "website", "industry": "industry", "location": "location",
        "description": "description", "services": "services", "valuePropositions": "value_propositions",
        "icp": "icp", "faqs": "faqs", "searchQueries": "search_queries",
    }
    changed = []
    for field, column in mapping.items():
        value = getattr(body, field)
        if value is not None and value != getattr(profile, column):
            setattr(profile, column, value)
            changed.append(field)
    if CHANNEL_FIELDS & set(changed):
        profile.buyer_channels = None  # re-planned by the next discovery run that leaves sources to the AI
    revalidated = None
    if profile.analyzed_at and profile.validation_status != "needs_review" and OFFERING_FIELDS & set(changed):
        revalidated = await revalidate(db, profile, current)
    audit(db, "business.updated", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="business_profile", target_id=profile.id,
          detail={"fields": changed, "revalidation": revalidated}, ip=client_ip(request))
    await db.commit()
    return profile_out(profile)


# What the voice agent sells and says. Editing any of these after a verdict re-runs
# journey step 6; the ICP, search phrases and contact fields do not change the offering.
OFFERING_FIELDS = {"companyName", "description", "services", "valuePropositions", "faqs"}
# What decides where the buyers post (services/buyer_channels.py).
CHANNEL_FIELDS = {"website", "location", "description", "services", "icp"}


@router.post("/channels")
async def replan_channels(request: Request, current: CurrentUser = Depends(get_current_user),
                          db: AsyncSession = Depends(get_db)):
    """Journey step 3 on demand: ask the AI again where this business's buyers post."""
    if not gemini_service.is_configured():
        raise HTTPException(503, "No AI provider is configured on the server.")
    profile = await get_profile(db, current.tenant_id)
    if not profile.analyzed_at:
        raise HTTPException(409, "Complete business onboarding first so the AI knows what you sell.")
    if not await refresh_channels(profile, current.tenant.account_type):
        raise HTTPException(502, "The AI could not work out where your buyers post right now. Please try again.")
    record_usage(db, current.tenant_id, "ai_request", 1, profile.id)
    audit(db, "business.channels_planned", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="business_profile", target_id=profile.id,
          detail={"sources": [s["id"] for s in profile.buyer_channels["sources"]],
                  "sites": [s["domain"] for s in profile.buyer_channels["sites"]]}, ip=client_ip(request))
    await db.commit()
    return profile_out(profile)


async def revalidate(db: AsyncSession, profile: BusinessProfile, current: CurrentUser) -> str:
    """Judge an edited offering again, so an approval never outlives what was approved.

    Without an AI provider, or if the check fails, the edit goes to an administrator
    — the same queue an inconclusive verdict uses. An administrator's rejection is
    never overturned by the AI alone: an approving verdict on a rejected profile
    goes to review instead.
    """
    previous, admin_decided = profile.validation_status, profile.reviewed_by not in (None, "AI")
    status, reason, confidence = "needs_review", "The offering was edited and has not been re-checked for AI selling.", 0.0
    if gemini_service.is_configured():
        try:
            status, reason, confidence = await recheck_offering(profile, current.tenant.account_type)
            record_usage(db, current.tenant_id, "ai_request", 1, profile.id)
        except Exception:
            logger.exception("Re-validating the edited offering for tenant %s failed", current.tenant_id)
    if status == "approved" and previous == "rejected" and admin_decided:
        status, reason = "needs_review", "Edited after an administrator declined it: " + (reason or "the AI found no issue.")

    profile.validation_status, profile.validation_reason, profile.validation_confidence = status, reason, confidence
    profile.reviewed_by = "AI" if status != "needs_review" else None
    profile.reviewed_at = utcnow() if status != "needs_review" else None
    if status == previous:
        return status
    if status == "needs_review":
        notify(db, current.tenant_id, "validation.pending", "Your edited offering is under review",
               "You changed what you sell, so AI calling pauses until it is checked again. Discovery keeps running.",
               "/settings?tab=business")
        await notify_platform_admins(db, f"Review required: {profile.company_name}", reason, "/admin?tab=approvals")
    elif status == "rejected":
        notify(db, current.tenant_id, "validation.rejected", "Edited offering not eligible for AI calling", reason,
               "/settings?tab=business")
    else:
        notify(db, current.tenant_id, "validation.approved", "Edited offering approved for AI selling",
               reason or "AI calling is available.", "/campaigns")
    return status


@router.post("/request-review")
async def request_review(request: Request, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    profile = await get_profile(db, current.tenant_id)
    if profile.validation_status == "approved":
        return profile_out(profile)
    profile.validation_status = "needs_review"
    await notify_platform_admins(db, f"Review requested: {profile.company_name}",
                                 "The customer requested a manual review of their offering.", "/admin?tab=approvals")
    audit(db, "business.review_requested", tenant_id=current.tenant_id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="business_profile", target_id=profile.id, ip=client_ip(request))
    await db.commit()
    return profile_out(profile)


class SubscriptionChoice(BaseModel):
    leadGenEnabled: bool
    callingEnabled: bool
    continuousDiscovery: Optional[bool] = None


@router.put("/products")
async def choose_products(
    body: SubscriptionChoice,
    request: Request,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Journey step 4: Lead Generation, AI Calling, or both."""
    if not body.leadGenEnabled and not body.callingEnabled:
        raise HTTPException(400, "Choose Lead Generation, AI Calling, or both.")
    tenant = current.tenant
    tenant.lead_gen_enabled = body.leadGenEnabled
    tenant.calling_enabled = body.callingEnabled
    if body.continuousDiscovery is not None:
        tenant.continuous_discovery = body.continuousDiscovery and body.leadGenEnabled
    audit(db, "subscription.products_changed", tenant_id=tenant.id, actor_user_id=current.id,
          actor_email=current.user.email, target_type="tenant", target_id=tenant.id,
          detail=body.model_dump(), ip=client_ip(request))
    await db.commit()
    return tenant_out(tenant)
