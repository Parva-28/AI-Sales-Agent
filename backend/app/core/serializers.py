"""
ORM -> JSON dict serializers. The API speaks camelCase to the frontend.
"""

from datetime import datetime
from typing import Any, Optional

from app.models.db_models import (
    AuditLog, BusinessProfile, Call, Campaign, CampaignLead, DiscoveryRun, FraudFlag, Lead,
    Notification, Tenant, User,
)


def iso(dt: Optional[datetime]) -> Optional[str]:
    return dt.isoformat() if dt else None


def tenant_out(t: Tenant) -> dict[str, Any]:
    return {
        "id": t.id,
        "name": t.name,
        "accountType": t.account_type,
        "plan": t.plan,
        "status": t.status,
        "trialEndsAt": iso(t.trial_ends_at),
        "leadGenEnabled": t.lead_gen_enabled,
        "callingEnabled": t.calling_enabled,
        "continuousDiscovery": t.continuous_discovery,
        "leadQuota": t.lead_quota,
        "voiceMinutesQuota": t.voice_minutes_quota,
        "telephonyMode": t.telephony_mode,
        "twilioFromNumber": t.twilio_from_number,
        "ownTelephonyConfigured": bool(t.twilio_account_sid_enc and t.twilio_auth_token_enc and t.twilio_from_number),
        "createdAt": iso(t.created_at),
    }


def user_out(u: User) -> dict[str, Any]:
    return {
        "id": u.id,
        "tenantId": u.tenant_id,
        "email": u.email,
        "name": u.name,
        "role": u.role,
        "isActive": u.is_active,
        "preferredLanguage": u.preferred_language,
        "createdAt": iso(u.created_at),
        "lastLoginAt": iso(u.last_login_at),
    }


def profile_out(p: BusinessProfile) -> dict[str, Any]:
    return {
        "id": p.id,
        "companyName": p.company_name,
        "website": p.website,
        "industry": p.industry,
        "location": p.location,
        "description": p.description,
        "services": p.services or [],
        "valuePropositions": p.value_propositions or [],
        "icp": p.icp or {},
        "faqs": p.faqs or [],
        "searchQueries": p.search_queries or [],
        "sourceDocuments": p.source_documents or [],
        "validationStatus": p.validation_status,
        "validationReason": p.validation_reason,
        "validationConfidence": p.validation_confidence,
        "reviewedBy": p.reviewed_by,
        "reviewedAt": iso(p.reviewed_at),
        "analyzedAt": iso(p.analyzed_at),
        "updatedAt": iso(p.updated_at),
    }


def lead_out(l: Lead) -> dict[str, Any]:
    return {
        "id": l.id,
        "origin": l.origin,
        "prospectName": l.prospect_name,
        "title": l.title,
        "companyName": l.company_name,
        "companyWebsite": l.company_website,
        "companyIndustry": l.company_industry,
        "companySize": l.company_size,
        "location": l.location,
        "country": l.country,
        "timezone": l.timezone,
        "email": l.email,
        "phone": l.phone,
        "linkedinUrl": l.linkedin_url,
        "preferredLanguage": l.preferred_language,
        "sourcePlatform": l.source_platform,
        "sourceUrl": l.source_url,
        "sourcePostedAt": iso(l.source_posted_at),
        "requirementTitle": l.requirement_title,
        "requirementText": l.requirement_text,
        "evidenceSnippets": l.evidence_snippets or [],
        "fieldSources": l.field_sources or {},
        "fit": {
            "intent": l.fit_intent,
            "icp": l.fit_icp,
            "urgency": l.fit_urgency,
            "freshness": l.fit_freshness,
            "total": l.fit_total,
            "label": l.fit_label,
            "reasoning": l.fit_reasoning,
        },
        "dataConfidence": l.data_confidence,
        "recommendedApproach": l.recommended_approach,
        "enrichedAt": iso(l.enriched_at),
        "status": l.status,
        "interestScore": l.interest_score,
        "isHot": l.is_hot,
        "assignedUserId": l.assigned_user_id,
        "notes": l.notes,
        "createdAt": iso(l.created_at),
        "updatedAt": iso(l.updated_at),
    }


def run_out(r: DiscoveryRun) -> dict[str, Any]:
    return {
        "id": r.id,
        "trigger": r.trigger,
        "status": r.status,
        "criteria": r.criteria,
        "sources": r.sources,
        "sourceStats": r.source_stats,
        "recordsScanned": r.records_scanned,
        "relevantFound": r.relevant_found,
        "leadsCreated": r.leads_created,
        "duplicatesSkipped": r.duplicates_skipped,
        "error": r.error,
        "startedAt": iso(r.started_at),
        "finishedAt": iso(r.finished_at),
    }


def campaign_out(c: Campaign, stats: Optional[dict[str, int]] = None) -> dict[str, Any]:
    return {
        "id": c.id,
        "name": c.name,
        "mode": c.mode,
        "status": c.status,
        "language": c.language,
        "agentName": c.agent_name,
        "objective": c.objective,
        "qualifyingQuestions": c.qualifying_questions or [],
        "startAt": iso(c.start_at),
        "windowStart": c.window_start,
        "windowEnd": c.window_end,
        "respectLeadTimezone": c.respect_lead_timezone,
        "defaultTimezone": c.default_timezone,
        "maxAttempts": c.max_attempts,
        "retryIntervalMinutes": c.retry_interval_minutes,
        "voicemailEnabled": c.voicemail_enabled,
        "voicemailMessage": c.voicemail_message,
        "recurrence": c.recurrence,
        "nextRunAt": iso(c.next_run_at),
        "runCount": c.run_count,
        "autoEnrollMinFit": c.auto_enroll_min_fit,
        "createdAt": iso(c.created_at),
        "stats": stats or {},
    }


def campaign_lead_out(cl: CampaignLead, lead: Optional[Lead] = None) -> dict[str, Any]:
    return {
        "id": cl.id,
        "campaignId": cl.campaign_id,
        "leadId": cl.lead_id,
        "status": cl.status,
        "outcome": cl.outcome,
        "attempts": cl.attempts,
        "lastAttemptAt": iso(cl.last_attempt_at),
        "nextAttemptAt": iso(cl.next_attempt_at),
        "callbackAt": iso(cl.callback_at),
        "lastCallId": cl.last_call_id,
        "skipReason": cl.skip_reason,
        "lead": lead_out(lead) if lead else None,
    }


def call_out(c: Call, lead: Optional[Lead] = None, include_transcript: bool = True) -> dict[str, Any]:
    data = {
        "id": c.id,
        "leadId": c.lead_id,
        "campaignId": c.campaign_id,
        "direction": c.direction,
        "channel": c.channel,
        "toNumber": c.to_number,
        "fromNumber": c.from_number,
        "status": c.status,
        "answeredBy": c.answered_by,
        "language": c.language,
        "startedAt": iso(c.started_at),
        "endedAt": iso(c.ended_at),
        "durationSeconds": c.duration_seconds,
        "recordingUrl": c.recording_url,
        "turnCount": c.turn_count,
        "analyzed": c.analyzed,
        "summary": c.summary,
        "sentiment": c.sentiment,
        "interestLevel": c.interest_level,
        "interestScore": c.interest_score,
        "qualification": c.qualification or {},
        "objections": c.objections or [],
        "questionsAsked": c.questions_asked or [],
        "nextBestAction": c.next_best_action,
        "nextBestActionReason": c.next_best_action_reason,
        "callbackRequestedAt": iso(c.callback_requested_at),
        "error": c.error,
        "createdAt": iso(c.created_at),
        "lead": {"id": lead.id, "prospectName": lead.prospect_name, "companyName": lead.company_name, "phone": lead.phone}
        if lead
        else None,
    }
    if include_transcript:
        data["transcript"] = c.transcript or []
    return data


def notification_out(n: Notification) -> dict[str, Any]:
    return {
        "id": n.id,
        "type": n.type,
        "title": n.title,
        "body": n.body,
        "link": n.link,
        "read": n.read,
        "createdAt": iso(n.created_at),
    }


def audit_out(a: AuditLog) -> dict[str, Any]:
    return {
        "id": a.id,
        "tenantId": a.tenant_id,
        "actorEmail": a.actor_email,
        "action": a.action,
        "targetType": a.target_type,
        "targetId": a.target_id,
        "detail": a.detail,
        "ip": a.ip,
        "createdAt": iso(a.created_at),
    }


def fraud_out(f: FraudFlag) -> dict[str, Any]:
    return {
        "id": f.id,
        "tenantId": f.tenant_id,
        "userId": f.user_id,
        "rule": f.rule,
        "severity": f.severity,
        "detail": f.detail,
        "resolved": f.resolved,
        "createdAt": iso(f.created_at),
    }
