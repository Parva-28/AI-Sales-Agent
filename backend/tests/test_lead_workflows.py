"""Lead exports, saved segments and durable enrichment, using isolated test data."""
import io
import unittest
from datetime import timedelta
from unittest.mock import AsyncMock, patch

import test_billing_campaign_safety as fixtures
from openpyxl import load_workbook
from sqlalchemy import func, select

from app.core.security import start_session
from app.db import SessionLocal
from app.models.db_models import EnrichmentJob, Lead, LeadSegment, Tenant, User, utcnow
from app.routers.auth import _erase_workspace
from app.services import enrichment
from app.services.discovery import enrich_lead
from app.services.web_fetch import FetchError


class LeadWorkflowTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown
    lead = fixtures.DatabaseTests.lead

    async def other_tenant(self):
        other = Tenant(name="Other tenant")
        self.db.add(other)
        await self.db.flush()
        user = User(tenant_id=other.id, name="Other owner", email="other@example.invalid", password_hash="unused")
        self.db.add(user)
        await self.db.commit()
        tokens = await start_session(self.db, user)
        await self.db.commit()
        return other, {"Authorization": f"Bearer {tokens['token']}"}

    async def test_excel_is_literal_and_matches_all_filters(self):
        wanted, no_phone, other_run = await self.lead(), await self.lead(), await self.lead()
        wanted.prospect_name = '=HYPERLINK("https://example.invalid","untrusted")'
        wanted.discovery_run_id, no_phone.discovery_run_id, other_run.discovery_run_id = "chosen", "chosen", "other"
        no_phone.phone = None
        foreign, _ = await self.other_tenant()
        self.db.add(Lead(tenant_id=foreign.id, dedupe_key="other", discovery_run_id="chosen", phone="+12025550123"))
        await self.db.commit()
        for fmt in ("csv", "xlsx"):
            response = await self.client.get(f"/leads/export.{fmt}", params={"runId": "chosen", "hasPhone": "true"})
            self.assertEqual(response.status_code, 200)
            self.assertIn(fmt, response.headers["content-disposition"])
            if fmt == "xlsx":
                sheet = load_workbook(io.BytesIO(response.content)).active
                self.assertEqual(sheet.max_row, 2)
                self.assertEqual(sheet["A2"].value, wanted.id)
                self.assertEqual(sheet["G2"].value, wanted.prospect_name)
                self.assertEqual(sheet["G2"].data_type, "s")
                self.assertEqual(sheet["L2"].value, wanted.phone)
            else:
                self.assertIn(wanted.id, response.text)
                self.assertNotIn(no_phone.id, response.text)
                self.assertNotIn(other_run.id, response.text)
                self.assertIn("'=HYPERLINK", response.text)

    async def test_empty_excel_has_headers(self):
        response = await self.client.get("/leads/export.xlsx")
        sheet = load_workbook(io.BytesIO(response.content)).active
        self.assertEqual(sheet.max_row, 1)
        self.assertEqual(sheet["A1"].value, "id")

    async def test_segment_crud_validation_and_isolation(self):
        payload = {"name": "Ready to call", "filters": {"hasPhone": True, "minFit": 80}}
        created = await self.client.post("/lead-segments", json=payload)
        self.assertEqual(created.status_code, 201)
        segment_id = created.json()["id"]
        _, other_auth = await self.other_tenant()
        self.assertEqual((await self.client.get("/lead-segments", headers=other_auth)).json(), [])
        for method in ("PUT", "DELETE"):
            response = await self.client.request(method, f"/lead-segments/{segment_id}", headers=other_auth,
                                                 **({"json": payload} if method == "PUT" else {}))
            self.assertEqual(response.status_code, 404)
        payload["filters"]["minFit"] = 70
        self.assertEqual((await self.client.put(f"/lead-segments/{segment_id}", json=payload)).status_code, 200)
        saved = (await self.client.get("/lead-segments")).json()
        self.assertEqual(saved[0]["filters"]["minFit"], 70)
        self.assertEqual((await self.client.post("/lead-segments", json={"name": " ", "filters": {}})).status_code, 422)
        self.assertEqual((await self.client.post("/lead-segments", json={"name": "bad", "filters": {"tenant_id": "x"}})).status_code, 422)
        self.assertEqual((await self.client.delete(f"/lead-segments/{segment_id}")).status_code, 204)

    async def test_queue_has_no_eight_lead_limit_and_deduplicates(self):
        for _ in range(12):
            lead = await self.lead()
            lead.company_website = "https://example.invalid"
        await self.db.commit()
        first = await self.client.post("/enrichment", json={"filters": {}})
        self.assertEqual(first.status_code, 202)
        self.assertEqual(first.json()["queued"], 12)
        second = await self.client.post("/enrichment", json={"filters": {}})
        self.assertEqual(second.json()["alreadyPending"], 12)
        self.assertEqual(second.json()["queued"], 0)
        _, other_auth = await self.other_tenant()
        self.assertEqual((await self.client.get("/enrichment", headers=other_auth)).json()["items"], [])
        self.assertEqual((await self.client.post("/enrichment", headers=other_auth, json={"filters": {}})).json()["queued"], 0)

    async def queue_one(self):
        lead = await self.lead()
        lead.phone = None
        lead.company_website = "https://example.invalid"
        await enrichment.enqueue_leads(self.db, self.tenant.id, [lead])
        await self.db.commit()
        job = (await self.db.execute(select(EnrichmentJob).where(EnrichmentJob.lead_id == lead.id))).scalar_one()
        job_id = job.id
        await self.db.commit()
        return lead.id, job_id

    async def test_worker_keeps_exact_contact_provenance(self):
        lead_id, job_id = await self.queue_one()
        crawl = {"pages": [{"url": "https://example.invalid", "text": "Welcome"},
                           {"url": "https://example.invalid/contact", "text": "Email hello@example.invalid"}], "errors": []}
        with patch("app.services.discovery.crawl_site", new=AsyncMock(return_value=crawl)):
            await enrichment.process_job(job_id, self.tenant.id)
        async with SessionLocal() as db:
            lead, job = await db.get(Lead, lead_id), await db.get(EnrichmentJob, job_id)
            self.assertEqual(job.status, "completed")
            self.assertEqual(lead.email, "hello@example.invalid")
            self.assertEqual(lead.field_sources["email"], "company_website:https://example.invalid/contact")
            self.assertIsNone(lead.phone)

    async def test_no_contacts_is_not_reported_as_success(self):
        _, job_id = await self.queue_one()
        with patch("app.services.discovery.crawl_site", new=AsyncMock(return_value={
                "pages": [{"url": "https://example.invalid", "text": "About our company"}], "errors": []})):
            await enrichment.process_job(job_id, self.tenant.id)
        async with SessionLocal() as db:
            self.assertEqual((await db.get(EnrichmentJob, job_id)).status, "no_contacts")

    async def test_failed_fetch_retries_then_stops_and_can_be_requeued(self):
        lead_id, job_id = await self.queue_one()
        for attempt in range(1, 4):
            with patch("app.services.discovery.crawl_site", new=AsyncMock(side_effect=FetchError("offline"))):
                await enrichment.process_job(job_id, self.tenant.id)
            async with SessionLocal() as db:
                job = await db.get(EnrichmentJob, job_id)
                self.assertEqual(job.attempts, attempt)
                self.assertEqual(job.status, "failed" if attempt == 3 else "retrying")
                job.next_attempt_at = utcnow() - timedelta(seconds=1)
                await db.commit()
        response = await self.client.post("/enrichment", json={"leadIds": [lead_id], "retry": True})
        self.assertEqual(response.json()["queued"], 1)

    async def test_stale_running_job_is_recovered(self):
        _, job_id = await self.queue_one()
        async with SessionLocal() as db:
            job = await db.get(EnrichmentJob, job_id)
            job.status, job.lease_until = "running", utcnow() - timedelta(seconds=1)
            await db.commit()
        with patch("app.services.discovery.crawl_site", new=AsyncMock(return_value={
                "pages": [{"url": "https://example.invalid", "text": "No contacts here"}], "errors": []})):
            await enrichment.tick()
        async with SessionLocal() as db:
            self.assertEqual((await db.get(EnrichmentJob, job_id)).status, "no_contacts")

    async def test_existing_contact_and_provenance_are_preserved(self):
        lead = await self.lead()
        lead.email, lead.company_website = "owner@example.invalid", "https://example.invalid"
        lead.field_sources = {"email": "user", "phone": "user"}
        with patch("app.services.discovery.crawl_site", new=AsyncMock(return_value={
                "pages": [{"url": "https://example.invalid/contact", "text": "another@example.invalid"}], "errors": []})):
            await enrich_lead(lead, strict=True)
        self.assertEqual(lead.email, "owner@example.invalid")
        self.assertEqual(lead.field_sources["email"], "user")

    async def test_contact_edit_during_fetch_is_not_overwritten(self):
        lead_id, job_id = await self.queue_one()

        async def fetch_with_edit(*args, **kwargs):
            async with SessionLocal() as db:
                lead = await db.get(Lead, lead_id)
                lead.email, lead.field_sources = "edited@example.invalid", {"email": "user"}
                await db.commit()
            return {"pages": [{"url": "https://example.invalid/contact", "text": "public@example.invalid"}], "errors": []}

        with patch("app.services.discovery.crawl_site", new=fetch_with_edit):
            await enrichment.process_job(job_id, self.tenant.id)
        async with SessionLocal() as db:
            lead = await db.get(Lead, lead_id)
            self.assertEqual(lead.email, "edited@example.invalid")
            self.assertEqual(lead.field_sources["email"], "user")

    async def test_repeated_interruption_stops_at_three_attempts(self):
        _, job_id = await self.queue_one()
        async with SessionLocal() as db:
            job = await db.get(EnrichmentJob, job_id)
            job.status, job.attempts, job.lease_until = "running", 3, utcnow() - timedelta(seconds=1)
            await db.commit()
        with patch("app.services.discovery.crawl_site", new=AsyncMock()) as fetch:
            await enrichment.process_job(job_id, self.tenant.id)
            fetch.assert_not_awaited()
        async with SessionLocal() as db:
            job = await db.get(EnrichmentJob, job_id)
            self.assertEqual((job.status, job.attempts), ("failed", 3))

    async def test_workspace_deletion_cleans_new_tables(self):
        await self.queue_one()
        self.db.add(LeadSegment(tenant_id=self.tenant.id, name="Saved", filters={}))
        await self.db.commit()
        await _erase_workspace(self.db, self.tenant.id)
        await self.db.commit()
        for model in (LeadSegment, EnrichmentJob):
            self.assertEqual((await self.db.execute(select(func.count()).select_from(model))).scalar_one(), 0)


if __name__ == "__main__":
    unittest.main()
