"""
ORM -> JSON dict serializers. The API speaks camelCase to the frontend.
"""

from datetime import datetime
from typing import Any, Optional

from app.models.db_models import (
    AuditLog, BusinessProfile, Call, Campaign, CampaignLead, DiscoveryRun, FraudFlag, Lead,
    Notification, Tenant, User,
)
from app.models.db_models import AgentSession, Match, Meeting, TalentProfile
from app.models.db_models import BookingInvite, DiscoveredContact, EnrichmentJob, SmsMessage
from app.services import language_switch
from app.services.persona import opportunity_type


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
        # For the "taking live transfers" switch in the app header.
        "handoffConfigured": bool(t.handoff_number),
        "handoffAvailable": bool(t.handoff_available),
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
        "buyerChannels": p.buyer_channels or None,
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
        "opportunityType": opportunity_type(l.source_platform, l.origin),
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
        "marketIntelligence": l.market_intelligence,
        "enrichedAt": iso(l.enriched_at),
        "discoveredContacts": discovered_by(l.field_sources),
        "status": l.status,
        "interestScore": l.interest_score,
        "isHot": l.is_hot,
        "assignedUserId": l.assigned_user_id,
        "notes": l.notes,
        "createdAt": iso(l.created_at),
        "updatedAt": iso(l.updated_at),
    }


def discovered_by(field_sources: Optional[dict[str, str]]) -> dict[str, Optional[str]]:
    """Which scraper or provider filled each contact field after the lead was generated, if any."""
    out: dict[str, Optional[str]] = {}
    for key in ("email", "phone"):
        src = str((field_sources or {}).get(key) or "")
        out[key] = ("website_contact_scraper" if src.startswith("company_website:")
                    # Hunter answers email questions only; it is never a phone's source.
                    else "hunter" if src.startswith("hunter_api:") and key == "email" else None)
    return out


PROVIDER_LABELS = {"website_contact_scraper": "Website Contact Scraper", "hunter": "Hunter API"}


def discovered_contact_out(c: DiscoveredContact, lead: Lead) -> dict[str, Any]:
    evidence = list(c.evidence or [])
    if c.kind == "phone":
        # Hunter returns emails only, so no phone may carry Hunter evidence or credit.
        evidence = [e for e in evidence if e.get("provider") != "hunter"]
    providers = sorted({e.get("provider") or c.provider for e in evidence} or {c.provider})
    return {
        "id": c.id,
        "kind": c.kind,
        "value": c.value,
        "displayValue": c.display_value or c.value,
        "scope": c.scope,
        "personName": c.person_name,
        "role": c.role,
        "method": c.method,
        "provider": c.provider,
        "providerLabel": PROVIDER_LABELS.get(c.provider, c.provider),
        "providers": providers,
        "sourceUrl": c.source_url,
        "evidence": evidence,
        # Independent tools agreeing (our scraper and Hunter). One site repeating its own
        # footer on every page is one source, counted separately as pages.
        "multipleSources": len(providers) > 1,
        "pagesSeen": len({e.get("sourceUrl") for e in evidence
                          if e.get("sourceUrl") and e.get("provider") == "website_contact_scraper"}),
        "confidence": c.confidence,
        "verificationStatus": c.verification_status,
        "verificationNote": c.verification_note,
        "status": c.status,
        "reviewReason": c.review_reason,
        "onLead": (getattr(lead, c.kind) or "").lower() == c.value.lower(),
        "foundAt": iso(c.found_at),
    }


def enrichment_job_out(j: EnrichmentJob) -> dict[str, Any]:
    return {
        "id": j.id,
        "status": j.status,
        "outcome": j.outcome,
        "attempts": j.attempts,
        "maxAttempts": 3,
        "message": j.message,
        "originalMissing": j.original_missing or [],
        "events": j.events or [],
        "website": j.website,
        "websiteSource": j.website_source,
        "websiteCandidates": j.website_candidates or [],
        "flags": j.flags or [],
        "nextAttemptAt": iso(j.next_attempt_at),
        "createdAt": iso(j.created_at),
        "updatedAt": iso(j.updated_at),
        "finishedAt": iso(j.finished_at),
    }


def run_progress(r: DiscoveryRun) -> int:
    """How far a run has got, 0-100, from the work its chunks have actually done.

    Fetching counts sources done (to 30%), qualifying counts posts the model has
    graded (to 95%: it is the slow part, a batch at a time on a free-tier model),
    and saving the leads is the rest. Never 100 until the run has finished.
    """
    if r.status != "running":
        return 100
    cursor, staged = r.cursor or {}, r.staged or {}
    if r.phase == "fetching":
        total = len(r.sources or []) or 1
        return min(29, round(30 * len(cursor.get("sourcesDone") or []) / total))
    if r.phase == "qualifying":
        total = len(staged.get("posts") or []) or 1
        return min(94, 30 + round(65 * int(cursor.get("qualifyIndex") or 0) / total))
    return 97  # finalising: scoring, deduplicating and saving what qualified


def run_out(r: DiscoveryRun) -> dict[str, Any]:
    return {
        "phase": r.phase if r.status == "running" else None,
        "progress": run_progress(r),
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
        # Call-drop recovery. null means "follow the platform default", which is
        # a different thing from the value that default happens to hold today.
        "recoveryEnabled": c.recovery_enabled,
        "recoveryDisconnectSeconds": c.recovery_disconnect_seconds,
        "recoveryInitialDelayMinutes": c.recovery_initial_delay_minutes,
        "recoveryFollowupHours": c.recovery_followup_hours,
        "recoveryMaxFollowups": c.recovery_max_followups,
        "recoveryAutoReply": c.recovery_auto_reply,
        "recoveryAutoCallback": c.recovery_auto_callback,
        "recoveryBusinessHoursOnly": c.recovery_business_hours_only,
        "recoveryRequireApproval": c.recovery_require_approval,
        "recoveryMentionSource": c.recovery_mention_source,
        "targetRegions": c.target_regions or [],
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
        "language": c.language,  # the language in use now (or when the call ended)
        **language_switch.public_state(c),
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
        "meetingAt": iso(c.meeting_at),
        "agentOutcome": c.agent_outcome,
        "outcomeClass": c.outcome_class,
        "contactOutcome": c.contact_outcome,
        "dialPurpose": c.dial_purpose,
        "attemptNumber": c.attempt_number,
        "nextRetryAt": iso(c.next_retry_at),
        "retryCancelled": c.retry_cancelled,
        "voicemailLeft": c.voicemail_left,
        "transferStatus": c.transfer_status,
        "transferredAt": iso(c.transferred_at),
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


# ───────────────────────── Talent marketplace ─────────────────────────


def talent_out(t: TalentProfile) -> dict[str, Any]:
    """The individual's own view of their profile."""
    return {
        "id": t.id,
        "headline": t.headline,
        "summary": t.summary,
        "skills": t.skills or [],
        "roleTitles": t.role_titles or [],
        "yearsExperience": t.years_experience,
        "seniority": t.seniority,
        "engagement": t.engagement or [],
        "availability": t.availability,
        "hoursPerWeek": t.hours_per_week,
        "noticePeriod": t.notice_period,
        "rateExpectation": t.rate_expectation,
        "locations": t.locations or [],
        "remoteOk": t.remote_ok,
        "languages": t.languages or [],
        "timezone": t.timezone,
        "portfolioUrl": t.portfolio_url,
        "agentName": t.agent_name,
        "hasResumeContext": bool(t.resume_context),
        "published": t.published,
        "publishedAt": iso(t.published_at),
        "updatedAt": iso(t.updated_at),
    }


def talent_card_out(t: TalentProfile, name: str, fit: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """What a company sees. Contact details are never included — they talk to the agent first."""
    return {
        "talentTenantId": t.tenant_id,
        "name": name,
        "headline": t.headline,
        "summary": t.summary,
        "skills": t.skills or [],
        "roleTitles": t.role_titles or [],
        "yearsExperience": t.years_experience,
        "seniority": t.seniority,
        "engagement": t.engagement or [],
        "availability": t.availability,
        "hoursPerWeek": t.hours_per_week,
        "noticePeriod": t.notice_period,
        "rateExpectation": t.rate_expectation,
        "locations": t.locations or [],
        "remoteOk": t.remote_ok,
        "languages": t.languages or [],
        "portfolioUrl": t.portfolio_url,
        "agentName": t.agent_name,
        "fit": fit,
    }


def agent_session_out(s: AgentSession, include_transcript: bool = True) -> dict[str, Any]:
    data = {
        "id": s.id,
        "matchId": s.match_id,
        "language": s.language,
        "status": s.status,
        "turnCount": s.turn_count,
        "outcome": s.outcome,
        "summary": s.summary,
        "questionsAsked": s.questions_asked or [],
        "openPoints": s.open_points or [],
        "nextStep": s.next_step,
        "startedAt": iso(s.started_at),
        "endedAt": iso(s.ended_at),
        "durationSeconds": s.duration_seconds,
    }
    if include_transcript:
        data["transcript"] = s.transcript or []
    return data


def meeting_out(m: Meeting) -> dict[str, Any]:
    return {
        "id": m.id,
        "matchId": m.match_id,
        "companyTenantId": m.company_tenant_id,
        "talentTenantId": m.talent_tenant_id,
        "proposedBy": m.proposed_by,
        "title": m.title,
        "agenda": m.agenda,
        "startAt": iso(m.start_at),
        "durationMinutes": m.duration_minutes,
        "timezone": m.timezone,
        "joinUrl": m.join_url,
        "status": m.status,
        "decidedAt": iso(m.decided_at),
        "createdAt": iso(m.created_at),
    }


def match_out(m: Match, *, talent_name: str = "", company_name: str = "", talent: Optional[TalentProfile] = None,
              meetings: Optional[list[Meeting]] = None, sessions: Optional[list[AgentSession]] = None) -> dict[str, Any]:
    return {
        "id": m.id,
        "companyTenantId": m.company_tenant_id,
        "talentTenantId": m.talent_tenant_id,
        "companyName": company_name,
        "talentName": talent_name,
        "createdBy": m.created_by,
        "roleTitle": m.role_title,
        "roleDescription": m.role_description,
        "fit": {
            "total": m.fit_total,
            "skills": m.fit_skills,
            "experience": m.fit_experience,
            "availability": m.fit_availability,
            "reasoning": m.fit_reasoning,
        },
        "evidence": m.evidence or [],
        "gaps": m.gaps or [],
        "status": m.status,
        "companyInterest": m.company_interest,
        "talent": talent_card_out(talent, talent_name) if talent else None,
        "meetings": [meeting_out(x) for x in (meetings or [])],
        "sessions": [agent_session_out(s, include_transcript=False) for s in (sessions or [])],
        "createdAt": iso(m.created_at),
        "updatedAt": iso(m.updated_at),
    }


def sms_out(m: SmsMessage) -> dict[str, Any]:
    return {
        "id": m.id,
        "direction": m.direction,
        "purpose": m.purpose,
        "provider": m.provider,
        "recipient": m.recipient,
        "body": m.body,
        "status": m.status,
        "providerState": m.provider_state,
        "attempts": m.attempts,
        "lastError": m.last_error,
        "submittedAt": iso(m.submitted_at),
        "sentAt": iso(m.sent_at),
        "deliveredAt": iso(m.delivered_at),
        "createdAt": iso(m.created_at),
        "updatedAt": iso(m.updated_at),
    }


LIVE_CALL_STATUSES = ("queued", "ringing", "in_progress")


def booking_stage(i: BookingInvite, followup_call: Optional[Call], max_followups: int) -> str:
    """The one word the UI shows for where this invite stands."""
    if i.status in ("booked", "stopped", "expired", "paused"):
        return i.status
    if followup_call and followup_call.status in LIVE_CALL_STATUSES:
        return "followup_calling"
    if i.followup_count >= max_followups and i.followup_count > 0:
        return "followup_completed"
    if i.next_followup_at:
        return "followup_scheduled"
    return "waiting"


def booking_invite_out(i: BookingInvite, *, booking_url: str, messages: list[SmsMessage],
                       followup_call: Optional[Call] = None, max_followups: int = 0,
                       followups_off: Optional[str] = None) -> dict[str, Any]:
    return {
        "id": i.id,
        "leadId": i.lead_id,
        "campaignId": i.campaign_id,
        "sourceCallId": i.source_call_id,
        "phone": i.phone,
        "reason": i.reason,
        "status": i.status,
        "stage": booking_stage(i, followup_call, max_followups),
        "bookingUrl": booking_url,
        "consentRecordedAt": iso(i.consent_recorded_at),
        "sentAt": iso(i.sent_at),
        "firstOpenedAt": iso(i.first_opened_at),
        "lastOpenedAt": iso(i.last_opened_at),
        "bookedAt": iso(i.booked_at),
        "meetingStartAt": iso(i.meeting_start_at),
        "matchMethod": i.match_method,
        "followupCount": i.followup_count,
        "maxFollowupCalls": max_followups,
        "followupsOff": followups_off,
        "nextFollowupAt": iso(i.next_followup_at),
        "lastFollowupCall": ({"id": followup_call.id, "status": followup_call.status,
                              "startedAt": iso(followup_call.started_at)} if followup_call else None),
        "stoppedAt": iso(i.stopped_at),
        "stopReason": i.stop_reason,
        "expiresAt": iso(i.expires_at),
        "error": i.error,
        "sms": [sms_out(m) for m in messages],
        "createdAt": iso(i.created_at),
    }
