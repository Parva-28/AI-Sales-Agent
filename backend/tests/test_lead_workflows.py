"""Lead exports, saved segments and durable enrichment, using isolated test data."""
import io
import json
import unittest
from datetime import timedelta
from unittest.mock import AsyncMock, patch

import test_billing_campaign_safety as fixtures
from openpyxl import load_workbook
from sqlalchemy import delete, func, select

from app.core.security import start_session
from app.db import SessionLocal
from app.models.db_models import DiscoveredContact, EnrichmentJob, Lead, LeadSegment, Tenant, User, utcnow
from app.routers.auth import _erase_workspace
from app.services import enrichment
from app.services.languages import COUNTRY_LANG, DIAL_CODE_LANG, LANGUAGES, REGION_LANG, resolve_language
from app.services.discovery import enrich_lead
from app.services.safe_fetch import Unreachable
from app.services.web_fetch import FetchError


def fake_site(pages, before=None):
    """contact_scraper.scrape replaced by a site made of (url, html) pages; nothing is fetched."""
    from app.services.contact_extract import read_page
    from app.services.contact_scraper import ScrapeResult

    async def scrape(website, log, **kwargs):
        if before:
            await before()
        result = ScrapeResult(site=pages[0][0], domain="example.invalid", fetched_at=utcnow().isoformat())
        for i, (url, html) in enumerate(pages):
            read = read_page(html, url, is_home=i == 0, site_domain="example.invalid")
            result.findings.extend(read.findings)
            result.pages.append({"url": url, "kind": "home" if i == 0 else "contact", "status": "read",
                                 "found": len(read.findings)})
        return result
    return scrape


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

    async def test_approach_survives_a_flattened_model_response(self):
        """Smaller models hoist keys out of their section, or drop one entirely.

        The nested shape is what the prompt asks for, not what always comes back,
        so the parse reads either — and a market_intelligence section that never
        arrived must stay unset rather than being stored empty.
        """
        from app.models.db_models import BusinessProfile

        lead = await self.lead()
        lead.requirement_text = "We need a SharePoint migration partner."
        self.db.add(BusinessProfile(tenant_id=self.tenant.id, analyzed_at=utcnow(), validation_status="approved"))
        await self.db.commit()

        flattened = {
            "recommended_approach": {"opening_message": "Hello", "suggested_questions": ["When?"]},
            "next_action": "Book a discovery call",          # hoisted out of its section
            "best_contact_time": "Tue-Thu 10:00 GMT",        # hoisted out of its section
        }                                                     # market_intelligence omitted entirely
        with patch("app.routers.leads.gemini_service.is_configured", return_value=True), \
                patch("app.routers.leads.gemini_service.generate_approach",
                      new=AsyncMock(return_value=flattened)):
            response = await self.client.post(f"/leads/{lead.id}/approach")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["recommendedApproach"]["nextAction"], "Book a discovery call")
        self.assertEqual(body["recommendedApproach"]["bestContactTime"], "Tue-Thu 10:00 GMT")
        self.assertIsNone(body["marketIntelligence"], "an absent section must not be stored empty")

        nested = {
            "recommended_approach": {"opening_message": "Hello", "next_action": "Send the case study"},
            "market_intelligence": {"tech_stack": ["SharePoint 2016"], "current_need": "Consolidate file shares",
                                    "hiring_signal": "No signals detected", "funding_signal": "No signals detected",
                                    "competitor_insight": ["A local MSP may bid"]},
        }
        with patch("app.routers.leads.gemini_service.is_configured", return_value=True), \
                patch("app.routers.leads.gemini_service.generate_approach",
                      new=AsyncMock(return_value=nested)):
            response = await self.client.post(f"/leads/{lead.id}/approach")
        intelligence = response.json()["marketIntelligence"]
        self.assertEqual(intelligence["techStack"], ["SharePoint 2016"])
        self.assertEqual(intelligence["currentNeed"], "Consolidate file shares")
        self.assertEqual(intelligence["competitorInsight"], ["A local MSP may bid"])
        # With nothing verified, every signal is labelled as the model's inference.
        self.assertEqual(intelligence["evidence"]["techStack"]["basis"], "inferred")
        self.assertEqual(intelligence["evidence"]["hiringSignal"]["sources"], [])

    async def test_fields_the_model_ran_together_are_pulled_back_apart(self):
        """A model that forgets to close an array keeps writing into it.

        The result is valid JSON, so nothing raises: the questions list silently grows
        the next field's name and contents, and that field ends up empty.
        """
        from app.models.db_models import BusinessProfile

        lead = await self.lead()
        self.db.add(BusinessProfile(tenant_id=self.tenant.id, analyzed_at=utcnow(), validation_status="approved"))
        await self.db.commit()

        runaway = {"recommended_approach": {
            "opening_message": "Hello",
            "suggested_questions": ["What is the data volume?", "What is your timeline?",
                                    "likely_objections", ":", "Cost — Handling: phased rollout",
                                    "next_action", "Book a discovery call"],
        }}
        with patch("app.routers.leads.gemini_service.is_configured", return_value=True),              patch("app.routers.leads.market_intel.gather", new=AsyncMock(return_value={})),              patch("app.routers.leads.gemini_service.generate_approach", new=AsyncMock(return_value=runaway)):
            response = await self.client.post(f"/leads/{lead.id}/approach")

        approach = response.json()["recommendedApproach"]
        self.assertEqual(approach["suggestedQuestions"],
                         ["What is the data volume?", "What is your timeline?"])
        self.assertEqual(approach["likelyObjections"], ["Cost — Handling: phased rollout"])
        self.assertEqual(approach["nextAction"], "Book a discovery call")

    async def test_observed_signals_override_the_model_and_carry_their_source(self):
        """What was read from a real page beats what the model imagined of the same field."""
        from app.models.db_models import BusinessProfile

        lead = await self.lead()
        lead.company_name, lead.company_website = "Acme", "https://acme.example"
        self.db.add(BusinessProfile(tenant_id=self.tenant.id, analyzed_at=utcnow(), validation_status="approved"))
        await self.db.commit()

        guessed = {"market_intelligence": {
            "tech_stack": ["Guessed CMS"], "current_need": "Something",
            "hiring_signal": "Probably growing", "funding_signal": "No signals detected",
            "competitor_insight": ["Someone else"]}}
        observed = {
            "techStack": {"values": ["WordPress", "HubSpot"],
                          "sources": [{"label": "acme.example", "url": "https://acme.example"}]},
            "hiringSignal": {"text": "Publishes open roles on its own careers page (acme.example).",
                             "sources": [{"label": "Careers", "url": "https://acme.example/careers"}]},
        }
        with patch("app.routers.leads.gemini_service.is_configured", return_value=True),              patch("app.routers.leads.market_intel.gather", new=AsyncMock(return_value=observed)),              patch("app.routers.leads.gemini_service.generate_approach", new=AsyncMock(return_value=guessed)):
            response = await self.client.post(f"/leads/{lead.id}/approach")

        intelligence = response.json()["marketIntelligence"]
        self.assertEqual(intelligence["techStack"], ["WordPress", "HubSpot"], "the observed stack must win")
        self.assertIn("careers page", intelligence["hiringSignal"])
        self.assertEqual(intelligence["evidence"]["techStack"]["basis"], "observed")
        self.assertEqual(intelligence["evidence"]["techStack"]["sources"][0]["url"], "https://acme.example")
        self.assertEqual(intelligence["evidence"]["hiringSignal"]["sources"][0]["url"],
                         "https://acme.example/careers")
        # Nothing was verified about funding or competitors, so the model keeps those.
        self.assertEqual(intelligence["fundingSignal"], "No signals detected")
        self.assertEqual(intelligence["evidence"]["competitorInsight"]["basis"], "inferred")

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
                # Look columns up by header: their order is not part of the contract,
                # but the fields themselves are — the brief names each one.
                header = [c.value for c in sheet[1]]
                row = {name: sheet.cell(2, i + 1) for i, name in enumerate(header)}
                for field in ("linkedin_url", "company_industry", "company_size",
                              "source_platform", "source_url", "created_at"):
                    self.assertIn(field, header, f"export must carry {field}")
                self.assertEqual(row["id"].value, wanted.id)
                self.assertEqual(row["prospect_name"].value, wanted.prospect_name)
                self.assertEqual(row["prospect_name"].data_type, "s")
                self.assertEqual(row["phone"].value, wanted.phone)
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
        site = fake_site([("https://example.invalid", "Welcome"),
                          ("https://example.invalid/contact", "Email hello@example.invalid")])
        with patch("app.services.contact_scraper.scrape", new=site):
            await enrichment.process_job(job_id, self.tenant.id)
        async with SessionLocal() as db:
            lead, job = await db.get(Lead, lead_id), await db.get(EnrichmentJob, job_id)
            self.assertEqual(job.status, "completed")
            self.assertEqual(lead.email, "hello@example.invalid")
            self.assertEqual(lead.field_sources["email"], "company_website:https://example.invalid/contact")
            self.assertIsNone(lead.phone)

    async def test_no_contacts_is_not_reported_as_success(self):
        _, job_id = await self.queue_one()
        with patch("app.services.contact_scraper.scrape",
                   new=fake_site([("https://example.invalid", "About our company")])):
            await enrichment.process_job(job_id, self.tenant.id)
        async with SessionLocal() as db:
            self.assertEqual((await db.get(EnrichmentJob, job_id)).status, "no_contacts")

    async def test_failed_fetch_retries_then_stops_and_can_be_requeued(self):
        lead_id, job_id = await self.queue_one()
        for attempt in range(1, 4):
            with patch("app.services.contact_scraper.scrape", new=AsyncMock(side_effect=Unreachable("offline"))):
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
        with patch("app.services.contact_scraper.scrape",
                   new=fake_site([("https://example.invalid", "No contacts here")])):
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

        async def edit():
            async with SessionLocal() as db:
                lead = await db.get(Lead, lead_id)
                lead.email, lead.field_sources = "edited@example.invalid", {"email": "user"}
                await db.commit()

        site = fake_site([("https://example.invalid/contact", "public@example.invalid")], before=edit)
        with patch("app.services.contact_scraper.scrape", new=site):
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
        with patch("app.services.contact_scraper.scrape", new=AsyncMock()) as fetch:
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
        for model in (LeadSegment, EnrichmentJob, DiscoveredContact):
            self.assertEqual((await self.db.execute(select(func.count()).select_from(model))).scalar_one(), 0)


class ImportTests(unittest.IsolatedAsyncioTestCase):
    """Uploading a list somebody else's system produced."""

    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    async def upload(self, body: str | bytes, mapping: dict | None = None, name: str = "leads.csv"):
        data = {"defaultCountryCode": "+91"}
        if mapping is not None:
            data["mapping"] = json.dumps(mapping)
        raw = body if isinstance(body, bytes) else body.encode()
        return await self.client.post("/leads/import", data=data, files={"file": (name, raw, "text/csv")})

    async def preview(self, body: str, name: str = "leads.csv"):
        return await self.client.post("/leads/import/preview",
                                      files={"file": (name, body.encode(), "text/csv")})

    async def test_one_column_of_phone_numbers_is_a_list_not_an_error(self):
        """No delimiter to sniff. It is also the likeliest file anyone uploads."""
        response = await self.upload("Phone\n+919876543210\n+919876543211\n", {"Phone": "phone"})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["created"], 2)

    async def test_a_name_split_across_two_columns_is_put_back_together(self):
        response = await self.upload("First Name,Last Name,Phone\nAsha,Iyer,+919876543210\n",
                                     {"First Name": "first_name", "Last Name": "last_name", "Phone": "phone"})
        self.assertEqual(response.status_code, 200, response.text)
        lead = (await self.db.execute(select(Lead).where(Lead.tenant_id == self.tenant.id))).scalar_one()
        self.assertEqual(lead.prospect_name, "Asha Iyer", "neither half of the name may be dropped")
        self.assertEqual(lead.field_sources.get("prospect_name"), "customer_import")

    async def test_a_crm_export_suggests_both_halves_of_the_name(self):
        suggested = (await self.preview("First Name,Last Name,Phone\nAsha,Iyer,+919876543210\n")).json()["suggestedMapping"]
        self.assertEqual(suggested.get("First Name"), "first_name")
        self.assertEqual(suggested.get("Last Name"), "last_name")

    async def test_our_own_export_headers_map_themselves(self):
        """A file exported from this app must come back in without hand-mapping."""
        suggested = (await self.preview("prospect_name,company_name,company_website,phone\nAsha,Acme,acme.test,+919876543210\n")).json()["suggestedMapping"]
        self.assertEqual(suggested.get("prospect_name"), "prospect_name")
        self.assertEqual(suggested.get("company_name"), "company_name")
        self.assertEqual(suggested.get("company_website"), "company_website")

    async def test_a_malformed_email_is_reported_instead_of_stored(self):
        response = await self.upload("Email\nnot-an-email\n", {"Email": "email"})
        body = response.json()
        self.assertEqual(body["created"], 0)
        self.assertIn("Invalid email", body["invalid"][0]["reason"])

    async def test_a_lead_is_called_in_the_language_of_where_they_are(self):
        await self.upload("Phone,Location\n+919876543210,Surat Gujarat\n",
                          {"Phone": "phone", "Location": "location"})
        lead = (await self.db.execute(select(Lead).where(Lead.tenant_id == self.tenant.id))).scalar_one()
        self.assertEqual(lead.preferred_language, "gu", "nobody had to set a language by hand")

    async def test_a_language_column_beats_the_location(self):
        await self.upload("Phone,Location,Language\n+919876543210,Surat,ta\n",
                          {"Phone": "phone", "Location": "location", "Language": "preferred_language"})
        lead = (await self.db.execute(select(Lead).where(Lead.tenant_id == self.tenant.id))).scalar_one()
        self.assertEqual(lead.preferred_language, "ta", "what the customer stated wins over what we inferred")

    async def test_rows_past_the_limit_are_counted_rather_than_vanishing(self):
        rows = "".join(f"+91987654{n:04d}\n" for n in range(5))
        with patch("app.routers.leads.MAX_IMPORT_ROWS", 2):
            body = (await self.upload("Phone\n" + rows, {"Phone": "phone"})).json()
        self.assertEqual(body["totalRows"], 5)
        self.assertEqual(body["created"], 2)
        self.assertEqual(body["skippedBeyondLimit"], 3, "the rows left behind must be reported")

    async def test_numbers_excel_rounded_are_refused_not_merged_into_one(self):
        """Excel saves 919876543210 as 9.19877E+11, the same for every similar number.

        Read as digits, those rows all became one bogus number, so the first was
        imported and the rest vanished as its "duplicates".
        """
        body = (await self.upload("Name,Phone\nA,9.19877E+11\nB,9.19877E+11\nC,9.19812E+11\n",
                                  {"Name": "prospect_name", "Phone": "phone"})).json()
        self.assertEqual((body["created"], body["duplicates"], body["invalidCount"]), (0, 0, 3))
        self.assertIn("cut short by Excel", body["invalid"][0]["reason"])
        preview = (await self.preview("Name,Phone\nA,9.19877E+11\nB,+919876543210\n")).json()
        self.assertEqual(preview["excelRoundedPhones"], 1, "warned before the upload, not after")

    async def test_a_scientific_number_holding_every_digit_is_expanded(self):
        await self.upload("Phone\n9.19876543210E+11\n", {"Phone": "phone"})
        lead = (await self.db.execute(select(Lead).where(Lead.tenant_id == self.tenant.id))).scalar_one()
        self.assertEqual(lead.phone, "+919876543210")

    async def test_files_in_the_formats_excel_saves_are_all_read(self):
        rows = ["Name,Phone", "Zoë,+919876543210", "José,+919876543211", "Asha,+919876543212"]
        files = {
            "mac line endings": ("\r".join(rows) + "\r").encode(),
            "windows ansi": ("\r\n".join(rows) + "\r\n").encode("cp1252"),
            "unicode text": ("\r\n".join(r.replace(",", "\t") for r in rows) + "\r\n").encode("utf-16"),
        }
        for label, raw in files.items():
            with self.subTest(label):
                await self.db.execute(delete(Lead).where(Lead.tenant_id == self.tenant.id))
                await self.db.commit()
                response = await self.upload(raw, {"Name": "prospect_name", "Phone": "phone"})
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(response.json()["created"], 3)
                names = set((await self.db.execute(select(Lead.prospect_name).where(
                    Lead.tenant_id == self.tenant.id))).scalars())
                self.assertEqual(names, {"Zoë", "José", "Asha"}, "accented names must survive")

    async def test_a_demo_list_sharing_one_phone_can_be_kept_whole(self):
        """Ten companies, one phone: the only number a trial Twilio account may call."""
        body = "Name,Company,Phone,Email\n" + "".join(
            f"Person {n},Company {n},+919876543210,demo@example.test\n" for n in range(10))
        mapping = {"Name": "prospect_name", "Company": "company_name", "Phone": "phone", "Email": "email"}
        self.assertEqual((await self.preview(body)).json()["sharedContactRows"], 9, "offered before the upload")

        plain = (await self.upload(body, mapping)).json()
        self.assertEqual((plain["created"], plain["duplicates"]), (1, 9), "by default one phone is one person")

        async def upload_shared():
            return (await self.client.post("/leads/import", data={
                "defaultCountryCode": "+91", "mapping": json.dumps(mapping), "allowSharedContacts": "true"},
                files={"file": ("leads.csv", body.encode(), "text/csv")})).json()

        kept = await upload_shared()
        self.assertEqual(kept["created"], 9, "the other nine companies come in beside the first")
        again = await upload_shared()
        self.assertEqual((again["created"], again["duplicates"]), (0, 10), "the same file twice is not doubled")

    async def test_every_row_not_added_is_listed_with_its_reason(self):
        await self.upload("Phone\n+919876543210\n", {"Phone": "phone"})
        self.tenant.lead_quota = 3  # one used above, two left
        await self.db.commit()
        body = (await self.upload(
            "Phone\n+919876543210\n+919876543211\n+919876543211\n+919876543212\n+919876543213\n",
            {"Phone": "phone"})).json()
        self.assertEqual(body["created"], 2)
        self.assertEqual([(r["row"], r["reason"].split(" (")[0]) for r in body["duplicateRows"]],
                         [(2, "Already in your leads"), (4, "Same contact as row 3")])
        self.assertEqual((body["overLeadLimit"], body["overLeadLimitRows"]), (1, [6]))
        self.assertEqual(body["invalidCount"], 0, "a full quota is not the row's fault")
        preview = (await self.preview("Phone\n+919876543299\n")).json()
        self.assertEqual((preview["quotaRemaining"], preview["leadQuota"]), (0, 3))


class LanguageFromLocationTests(unittest.TestCase):
    """Calling a prospect in their own language without anyone choosing it."""

    def test_an_indian_region_picks_its_own_language(self):
        self.assertEqual(resolve_language("India", "Ahmedabad, Gujarat", None), "gu")
        self.assertEqual(resolve_language("India", "Chennai", None), "ta")
        self.assertEqual(resolve_language(None, "Bengaluru", None), "kn")
        self.assertEqual(resolve_language(None, "Kolkata", None), "bn")

    def test_india_without_a_region_stays_on_indian_english(self):
        """Nothing here says which of India's languages this prospect speaks."""
        self.assertEqual(resolve_language("India", None, None), "en-IN")
        self.assertEqual(resolve_language(None, None, "+91 98765 43210"), "en-IN")

    def test_the_dialling_code_answers_when_there_is_no_location(self):
        self.assertEqual(resolve_language(None, None, "+33123456789"), "fr")
        self.assertEqual(resolve_language(None, None, "+971501234567"), "ar")
        self.assertEqual(resolve_language(None, None, "+12025550123"), "en")

    def test_somewhere_unknown_leaves_the_choice_to_the_campaign(self):
        self.assertIsNone(resolve_language("Atlantis", None, None))
        self.assertIsNone(resolve_language(None, None, "2025550123"),
                          "digits without a + are not a dialling code")

    def test_every_language_these_tables_name_is_one_the_agent_can_speak(self):
        for table in (REGION_LANG, COUNTRY_LANG, DIAL_CODE_LANG):
            for place, code in table.items():
                self.assertIn(code, LANGUAGES, f"'{place}' maps to a language the agent cannot speak")


if __name__ == "__main__":
    unittest.main()
