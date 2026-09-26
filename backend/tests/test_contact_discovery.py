"""Contact discovery: finding a lead's missing email/phone with evidence, against a fake web.

Every website, search engine and Hunter answer here is served by FakeWeb through
httpx.MockTransport, and DNS is faked, so nothing leaves this machine. These are
mocked tests; live checks against a real public site are separate (see the
contact-discovery section of docs/LEAD_WORKFLOWS.md).
"""
import asyncio
import json
import unittest
from uuid import uuid4
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

import test_billing_campaign_safety as fixtures  # noqa: F401  (must precede app imports)
import httpx
from sqlalchemy import func, select

from app.config import settings
from app.db import SessionLocal
from app.models.db_models import (Call, Campaign, CampaignLead, DiscoveredContact, EmailMessage, EnrichmentJob, Lead,
                                  utcnow)
from app.services import enrichment, hunter, safe_fetch
from app.services.contact_extract import clean_email, normalize_phone, read_page

REAL_CLIENT = httpx.AsyncClient
PUBLIC_IP = "93.184.216.34"


class FakeWeb:
    def __init__(self):
        self.routes: dict[str, object] = {}
        self.requests: list[httpx.Request] = []
        self.private_hosts: set[str] = set()

    def page(self, url, body, status=200, headers=None, ctype="text/html; charset=utf-8"):
        self.routes[url] = (status, {"content-type": ctype, **(headers or {})}, body)

    def json(self, url, data, status=200):
        self.routes[url] = (status, {"content-type": "application/json"}, json.dumps(data))

    async def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        full, bare = str(request.url), str(request.url).split("?")[0]
        route = self.routes.get(full, self.routes.get(bare))
        if callable(route):
            return route(request)
        if route is None:
            return httpx.Response(404, text="not found", headers={"content-type": "text/html"})
        status, headers, body = route
        return httpx.Response(status, headers=headers, content=body.encode() if isinstance(body, str) else body)

    def hits(self, fragment: str) -> list[httpx.Request]:
        return [r for r in self.requests if fragment in str(r.url)]


ACME_HOME = """<html><head><title>Acme Solutions Pvt Ltd | IT services, Ahmedabad</title></head><body>
<nav><a href="/about-us">About us</a> <a href="/contact-us">Contact</a> <a href="/blog/news">Blog</a></nav>
<h1>Acme Solutions</h1><p>Microsoft 365 consultants in Ahmedabad, Gujarat, India.</p>
<footer id="footer">&copy; 2026 Acme Solutions Pvt Ltd</footer></body></html>"""
ACME_CONTACT = """<html><head><title>Contact | Acme Solutions</title></head><body>
<h2>Get in touch</h2>
<p>Sales enquiries: <a href="mailto:sales@acmesolutions.in">sales@acmesolutions.in</a></p>
<p>Phone: <a href="tel:+917926303456">+91 79 2630 3456</a></p>
<p>GSTIN 24AAACA1234A1Z5 · Fax: 079-2630-9999 · Sample: 9876543210, you@example.com</p>
</body></html>"""


class ContactDiscoveryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixtures.DatabaseTests.asyncSetUp(self)
        self.web = FakeWeb()
        web = self.web

        def client(*args, **kwargs):
            kwargs["transport"] = httpx.MockTransport(web.handle)
            return REAL_CLIENT(*args, **kwargs)

        real_resolve = safe_fetch.resolve_public

        async def resolve(host):
            if host in web.private_hosts:
                raise safe_fetch.UnsafeTarget(f"{host} points at a private or internal address; not fetched.")
            if host.replace(".", "").isdigit() or ":" in host:
                return await real_resolve(host)  # IP literals: the real check, no DNS needed
            return [PUBLIC_IP]

        self.patches = [patch("httpx.AsyncClient", client),
                        patch("app.services.safe_fetch.resolve_public", resolve),
                        patch("app.services.safe_fetch.Robots.delay", lambda self, url: 0),
                        patch.object(settings, "tavily_api_key", ""),
                        patch.object(settings, "hunter_api_key", "")]
        for p in self.patches:
            p.start()
        hunter._account.update(at=0.0, remaining=None)
        self.web.json("https://autocomplete.clearbit.com/v1/companies/suggest", [])

    async def asyncTearDown(self):
        for p in reversed(self.patches):
            p.stop()
        await fixtures.DatabaseTests.asyncTearDown(self)

    def acme_site(self, host="acmesolutions.in", contact=ACME_CONTACT, home=ACME_HOME):
        self.web.page(f"https://{host}/", home)
        self.web.page(f"https://{host}/contact-us", contact)
        self.web.page(f"https://{host}/about-us", "<html><body><p>About Acme Solutions.</p></body></html>")

    async def make_lead(self, **fields) -> Lead:
        values = {"company_name": "Acme Solutions Pvt Ltd", "company_website": "https://acmesolutions.in",
                  "location": "Ahmedabad, Gujarat", "country": "India", "phone": None, "email": None}
        values.update(fields)
        lead = Lead(tenant_id=self.tenant.id, dedupe_key=f"test:{uuid4().hex}",
                    origin="discovered", **values)
        self.db.add(lead)
        await self.db.flush()
        await self.db.commit()
        return lead

    async def run_discovery(self, lead: Lead) -> EnrichmentJob:
        await enrichment.enqueue_leads(self.db, self.tenant.id, [lead], retry=True)
        await self.db.commit()
        job = (await self.db.execute(select(EnrichmentJob).where(EnrichmentJob.lead_id == lead.id))).scalar_one()
        job_id = job.id
        await enrichment.process_job(job_id, self.tenant.id)
        async with SessionLocal() as db:
            return await db.get(EnrichmentJob, job_id)

    async def contacts(self, lead_id: str) -> list[DiscoveredContact]:
        async with SessionLocal() as db:
            return list((await db.execute(select(DiscoveredContact).where(
                DiscoveredContact.lead_id == lead_id))).scalars())

    async def reload(self, lead_id: str) -> Lead:
        async with SessionLocal() as db:
            return await db.get(Lead, lead_id)

    # ── Core cases ───────────────────────────────────────────────────────────

    async def test_both_missing_are_filled_from_the_contact_page_with_evidence(self):
        self.acme_site()
        lead = await self.make_lead()
        job = await self.run_discovery(lead)
        self.assertEqual((job.status, job.outcome), ("completed", "enriched"))
        self.assertEqual(job.original_missing, ["email", "phone"])
        self.assertIn("Contact enriched: email and phone discovered after lead generation.", job.message)
        saved = await self.reload(lead.id)
        self.assertEqual(saved.email, "sales@acmesolutions.in")
        self.assertEqual(saved.phone, "+917926303456")
        self.assertEqual(saved.field_sources["email"], "company_website:https://acmesolutions.in/contact-us")
        found = {c.kind: c for c in await self.contacts(lead.id)}
        for kind in ("email", "phone"):
            c = found[kind]
            self.assertEqual((c.provider, c.method, c.scope, c.status), ("website_contact_scraper", "website_scraping",
                                                                         "company", "applied"))
            self.assertEqual(c.source_url, "https://acmesolutions.in/contact-us")
            self.assertEqual(c.evidence[0]["extraction"], "mailto" if kind == "email" else "tel")
        self.assertEqual(found["email"].verification_status, "not_verified")
        self.assertEqual(found["phone"].verification_status, "format_checked")
        self.assertNotIn("+919876543210", {c.value for c in found.values()}, "placeholder numbers are ignored")
        self.assertNotIn("+917926309999", {c.value for c in found.values()}, "fax numbers are not phones")
        # The fetched pages are in the activity log, and finding a contact reached out to nobody.
        self.assertTrue(any("contact-us" in (e.get("url") or "") for e in job.events))
        for model in (Call, EmailMessage):
            self.assertEqual((await self.db.execute(select(func.count()).select_from(model))).scalar_one(), 0)

    async def test_only_the_missing_field_is_filled(self):
        self.acme_site()
        lead = await self.make_lead(email="owner@acmesolutions.in")
        lead.field_sources = {"email": "source_post"}
        await self.db.commit()
        job = await self.run_discovery(lead)
        saved = await self.reload(lead.id)
        self.assertEqual(saved.email, "owner@acmesolutions.in", "an existing value is never replaced")
        self.assertEqual(saved.field_sources["email"], "source_post")
        self.assertEqual(saved.phone, "+917926303456")
        self.assertEqual(job.original_missing, ["phone"])
        self.assertEqual(job.message, "Contact enriched: phone discovered after lead generation.")
        self.assertEqual({c.kind for c in await self.contacts(lead.id)}, {"phone"})

    async def test_a_site_without_contacts_is_reported_honestly(self):
        self.acme_site(contact="<html><body><p>Use the form below.</p></body></html>")
        lead = await self.make_lead()
        job = await self.run_discovery(lead)
        self.assertEqual((job.status, job.outcome), ("no_contacts", "no_public_contact"))
        saved = await self.reload(lead.id)
        self.assertIsNone(saved.email)
        self.assertIsNone(saved.phone)
        self.assertTrue(any(e["tool"] == "hunter" and "not configured" in e["message"] for e in job.events))

    async def test_similar_company_names_are_not_guessed_between(self):
        settings.tavily_api_key = "test-key"
        self.web.json("https://api.tavily.com/search", {"results": [
            {"url": "https://www.acmesolutions.in/", "title": "Acme Solutions"},
            {"url": "https://acmesolutions.co.in/", "title": "Acme Solutions Pvt Ltd"},
            {"url": "https://www.justdial.com/Ahmedabad/Acme-Solutions", "title": "Acme Solutions - Justdial"}]})
        self.web.page("https://www.acmesolutions.in/", "<title>Acme Solutions | Software</title><p>Pune, India</p>")
        self.web.page("https://acmesolutions.co.in/", "<title>Acme Solutions Pvt Ltd</title><p>Chennai, India</p>"
                      '<a href="/contact">Contact</a>')
        self.web.page("https://acmesolutions.co.in/contact", '<a href="mailto:hello@acmesolutions.co.in">mail</a>')
        lead = await self.make_lead(company_website=None, location="Bengaluru")
        job = await self.run_discovery(lead)
        self.assertEqual((job.status, job.outcome), ("needs_review", "website_ambiguous"))
        self.assertEqual({c["domain"] for c in job.website_candidates}, {"acmesolutions.in", "acmesolutions.co.in"})
        self.assertFalse(self.web.hits("/contact"), "no contact page is read on a guess")
        self.assertFalse(self.web.hits("justdial"), "directory listings are never treated as the company site")
        saved = await self.reload(lead.id)
        self.assertEqual((saved.email, saved.company_website), (None, None))

    async def test_a_known_phone_on_the_site_settles_which_namesake_it_is(self):
        settings.tavily_api_key = "test-key"
        self.web.json("https://api.tavily.com/search", {"results": [
            {"url": "https://acmesolutions.in/", "title": "Acme Solutions"},
            {"url": "https://acmesolutions.co.in/", "title": "Acme Solutions Pvt Ltd"}]})
        self.web.page("https://acmesolutions.in/", "<title>Acme Solutions</title><p>Call 079 2630 3456</p>"
                      '<a href="/contact-us">Contact</a>')
        self.web.page("https://acmesolutions.in/contact-us", '<a href="mailto:info@acmesolutions.in">info</a>')
        self.web.page("https://acmesolutions.co.in/", "<title>Acme Solutions Pvt Ltd</title><p>Chennai</p>")
        lead = await self.make_lead(company_website=None, phone="+917926303456")
        job = await self.run_discovery(lead)
        self.assertEqual(job.outcome, "enriched")
        saved = await self.reload(lead.id)
        self.assertEqual(saved.email, "info@acmesolutions.in")
        self.assertEqual(saved.company_website, "https://acmesolutions.in/")
        self.assertEqual(saved.field_sources["company_website"], "web_search:tavily")
        self.assertEqual(job.website_source, "web_search")

    async def test_without_web_search_the_user_can_supply_the_website(self):
        lead = await self.make_lead(company_website=None)
        job = await self.run_discovery(lead)
        self.assertEqual((job.status, job.outcome), ("needs_input", "website_discovery_unconfigured"))
        self.assertIn("TAVILY_API_KEY", job.message)
        self.acme_site()
        response = await self.client.post(f"/enrichment/leads/{lead.id}/run", json={"website": "acmesolutions.in"})
        self.assertEqual(response.status_code, 202, response.text)
        self.assertEqual(response.json()["job"]["status"], "queued")
        job_id = response.json()["job"]["id"]
        await enrichment.process_job(job_id, self.tenant.id)
        view = (await self.client.get(f"/enrichment/leads/{lead.id}")).json()
        self.assertEqual(view["job"]["outcome"], "enriched")
        self.assertEqual(view["job"]["websiteSource"], "user")
        self.assertEqual(view["originalMissing"], ["email", "phone"])
        self.assertEqual({c["providerLabel"] for c in view["contacts"]}, {"Website Contact Scraper"})
        self.assertFalse(view["config"]["websiteSearch"])

    async def test_an_anonymous_lead_stays_unresolved(self):
        lead = await self.make_lead(company_name="Freelancer", company_website=None, phone="+919825012345")
        result = await enrichment.enqueue_leads(self.db, self.tenant.id, [lead], retry=True)
        self.assertEqual(result["queued"], 0)
        response = await self.client.post(f"/enrichment/leads/{lead.id}/run", json={})
        self.assertEqual(response.status_code, 422)
        view = (await self.client.get(f"/enrichment/leads/{lead.id}")).json()
        self.assertFalse(view["identity"]["sufficient"])
        self.assertFalse(self.web.requests, "nothing was searched for")

    # ── Company vs person ────────────────────────────────────────────────────

    async def test_a_switchboard_is_never_a_persons_direct_line(self):
        home = ACME_HOME.replace('<a href="/about-us">', '<a href="/our-team">Team</a> <a href="/about-us">').replace(
            '<footer id="footer">', '<footer id="footer">Call <a href="tel:+917926303456">079 2630 3456</a> ')
        team = """<html><body>
        <div class="member"><h3>Rahul Sharma</h3><p>Director</p><a href="tel:+917926303456">Office</a></div>
        <div class="member"><h3>Priya Patel</h3><p>Sales</p><a href="tel:+919825012345">98250 12345</a>
          <a href="mailto:priya.patel@acmesolutions.in">email</a></div></body></html>"""
        self.acme_site(home=home, contact="<p>Use the form</p>")
        self.web.page("https://acmesolutions.in/our-team", team)
        rahul = await self.make_lead(prospect_name="Rahul Sharma")
        await self.run_discovery(rahul)
        found = {c.value: c for c in await self.contacts(rahul.id)}
        switchboard = found["+917926303456"]
        self.assertEqual((switchboard.scope, switchboard.status), ("company", "applied"),
                         "the number in the footer is the company's, even beside Rahul's name")
        self.assertEqual(found["+919825012345"].scope, "company")
        self.assertEqual(found["priya.patel@acmesolutions.in"].status, "candidate",
                         "another person's address is not Rahul's")

        priya = await self.make_lead(prospect_name="Priya Patel", company_name="Acme Solutions")
        await self.run_discovery(priya)
        found = {c.value: c for c in await self.contacts(priya.id)}
        direct = found["+919825012345"]
        self.assertEqual((direct.scope, direct.person_name, direct.status), ("person", "Priya Patel", "applied"))
        self.assertEqual((found["priya.patel@acmesolutions.in"].scope,
                          found["priya.patel@acmesolutions.in"].status), ("person", "applied"))

    # ── Hunter fallback ──────────────────────────────────────────────────────

    def hunter_account(self, used=3, available=50):
        self.web.json("https://api.hunter.io/v2/account",
                      {"data": {"requests": {"credits": {"used": used, "available": available}}}})

    async def test_hunter_fills_the_email_and_is_labelled_as_a_provider(self):
        settings.hunter_api_key = "hk"
        self.acme_site(contact='<p>Phone: <a href="tel:+917926303456">call</a></p>')
        self.hunter_account()
        self.web.json("https://api.hunter.io/v2/domain-search", {"data": {"emails": [
            {"value": "info@acmesolutions.in", "type": "generic", "confidence": 92,
             "sources": [{"uri": "https://acmesolutions.in/brochure", "extracted_on": "2026-05-01"}],
             "verification": {"date": "2026-09-01", "status": "valid"}}]}})
        lead = await self.make_lead()
        job = await self.run_discovery(lead)
        self.assertEqual(job.outcome, "enriched")
        saved = await self.reload(lead.id)
        self.assertEqual(saved.email, "info@acmesolutions.in")
        self.assertEqual(saved.field_sources["email"], "hunter_api:acmesolutions.in")
        self.assertTrue(saved.field_sources["phone"].startswith("company_website:"))
        found = {c.kind: c for c in await self.contacts(lead.id)}
        self.assertEqual((found["email"].provider, found["email"].method), ("hunter", "provider_api"))
        self.assertEqual(found["email"].verification_status, "provider_reported_valid")
        self.assertIn("Not verified by us", found["email"].verification_note)
        self.assertEqual((found["phone"].provider, found["phone"].method), ("website_contact_scraper", "website_scraping"))
        request = self.web.hits("domain-search")[0]
        self.assertEqual(parse_qs(urlparse(str(request.url)).query)["limit"], [str(settings.hunter_domain_search_limit)])
        self.assertNotIn("hk", str(request.url), "the key travels in a header, not the URL")

    async def test_hunter_out_of_credits_does_not_spend_or_break_scraping(self):
        settings.hunter_api_key = "hk"
        self.acme_site(contact='<p>Phone: <a href="tel:+917926303456">call</a></p>')
        self.hunter_account(used=50, available=50)
        lead = await self.make_lead()
        job = await self.run_discovery(lead)
        self.assertEqual(job.outcome, "partially_enriched")
        self.assertIn("phone found; email still missing", job.message)
        self.assertIn("credits are used up", job.message)
        self.assertFalse(self.web.hits("domain-search") + self.web.hits("email-finder"), "no paid call was made")
        self.assertEqual((await self.reload(lead.id)).phone, "+917926303456")

    async def test_hunter_usage_limit_answer_is_handled(self):
        settings.hunter_api_key = "hk"
        self.acme_site(contact="<p>nothing</p>")
        self.hunter_account()
        self.web.json("https://api.hunter.io/v2/domain-search", {"errors": [
            {"id": "too_many_requests", "code": 429, "details": "You have reached your usage limit."}]}, status=429)
        job = await self.run_discovery(await self.make_lead())
        self.assertEqual(job.outcome, "no_public_contact")
        self.assertTrue(any(e["status"] == "quota" for e in job.events))

    async def test_agreeing_sources_are_one_contact_with_both_evidences(self):
        settings.hunter_api_key = "hk"
        self.acme_site(contact='<p>Rahul: <a href="mailto:rahul@acmesolutions.in">write</a></p>')
        self.hunter_account()
        self.web.json("https://api.hunter.io/v2/email-finder", {"data": {
            "email": "rahul@acmesolutions.in", "score": 88, "first_name": "Rahul", "last_name": "Sharma",
            "verification": {"date": "2026-09-10", "status": "accept_all"}, "sources": []}})
        lead = await self.make_lead(prospect_name="Rahul Sharma")
        job = await self.run_discovery(lead)
        self.assertEqual((await self.reload(lead.id)).email, "rahul@acmesolutions.in")
        email = next(c for c in await self.contacts(lead.id) if c.kind == "email")
        self.assertEqual({e["provider"] for e in email.evidence}, {"website_contact_scraper", "hunter"})
        self.assertEqual(email.verification_status, "provider_reported_accept_all",
                         "agreement between sources is not a deliverability check")
        view = (await self.client.get(f"/enrichment/leads/{lead.id}")).json()
        shown = next(c for c in view["contacts"] if c["kind"] == "email")
        self.assertTrue(shown["multipleSources"])
        self.assertEqual(job.outcome, "partially_enriched")

    # ── Queue behaviour ──────────────────────────────────────────────────────

    async def test_a_lead_has_one_job_and_one_run_at_a_time(self):
        self.acme_site()
        lead = await self.make_lead()
        first = await enrichment.enqueue_leads(self.db, self.tenant.id, [lead], retry=True)
        second = await enrichment.enqueue_leads(self.db, self.tenant.id, [lead], retry=True)
        await self.db.commit()
        self.assertEqual((first["queued"], second["alreadyPending"]), (1, 1))
        job = (await self.db.execute(select(EnrichmentJob).where(EnrichmentJob.lead_id == lead.id))).scalar_one()
        await asyncio.gather(enrichment.process_job(job.id, self.tenant.id),
                             enrichment.process_job(job.id, self.tenant.id))
        self.assertEqual(len([r for r in self.web.hits("acmesolutions.in/") if r.url.path == "/"]), 1,
                         "two workers never read the site twice for one job")
        self.assertEqual((await self.db.execute(select(func.count()).select_from(EnrichmentJob))).scalar_one(), 1)

    async def test_a_second_lead_for_the_same_company_reuses_the_read(self):
        self.acme_site()
        await self.run_discovery(await self.make_lead())
        again = await self.run_discovery(await self.make_lead(prospect_name="Someone Else"))
        self.assertEqual(again.outcome, "enriched")
        self.assertEqual(len([r for r in self.web.hits("acmesolutions.in") if r.url.path == "/"]), 1)
        self.assertTrue(any(e["status"] == "cached" for e in again.events))

    async def test_an_unreachable_site_is_retried_then_given_up(self):
        def down(request):
            raise httpx.ConnectError("connection refused", request=request)
        self.web.routes["https://acmesolutions.in/"] = down
        self.web.routes["http://acmesolutions.in/"] = down
        lead = await self.make_lead()
        job = await self.run_discovery(lead)
        self.assertEqual(job.status, "retrying")
        for _ in range(2):
            async with SessionLocal() as db:
                row = await db.get(EnrichmentJob, job.id)
                row.next_attempt_at = utcnow()
                await db.commit()
            await enrichment.process_job(job.id, self.tenant.id)
        async with SessionLocal() as db:
            job = await db.get(EnrichmentJob, job.id)
        self.assertEqual((job.status, job.outcome, job.attempts), ("failed", "website_unreachable", 3))

    async def test_a_dismissed_contact_is_not_written_back(self):
        self.acme_site(contact=ACME_CONTACT.replace(
            "</body>", '<p>Support: <a href="mailto:support@acmesolutions.in">support</a></p></body>'))
        lead = await self.make_lead(phone="+917926303456")
        await self.run_discovery(lead)
        applied = next(c for c in await self.contacts(lead.id) if c.status == "applied")
        self.assertEqual(applied.value, "sales@acmesolutions.in")
        # A person clears the email and dismisses it; the next run uses the other address.
        await self.client.patch(f"/leads/{lead.id}", json={"email": ""})
        response = await self.client.post(f"/enrichment/contacts/{applied.id}/dismiss")
        self.assertEqual(response.status_code, 200, response.text)
        await self.run_discovery(await self.reload(lead.id))
        self.assertEqual((await self.reload(lead.id)).email, "support@acmesolutions.in")

    async def test_a_candidate_is_used_only_when_a_person_accepts_it(self):
        self.acme_site(contact='<p><a href="mailto:ravi.k@acmesolutions.in">Ravi K</a></p>')
        lead = await self.make_lead(phone="+917926303456")
        job = await self.run_discovery(lead)
        self.assertEqual(job.outcome, "needs_review")
        self.assertIsNone((await self.reload(lead.id)).email)
        candidate = next(c for c in await self.contacts(lead.id) if c.status == "candidate")
        view = (await self.client.post(f"/enrichment/contacts/{candidate.id}/accept")).json()
        self.assertEqual((await self.reload(lead.id)).email, "ravi.k@acmesolutions.in")
        self.assertTrue(next(c for c in view["contacts"] if c["id"] == candidate.id)["onLead"])

    async def test_saving_a_lead_without_a_contact_queues_discovery(self):
        body = ("Name,Company,Website,Phone,Email\n"
                "Asha Iyer,Acme Solutions,acmesolutions.in,+919876512345,\n"
                "Ravi Rao,Both Ltd,both.in,+919876512346,ravi@both.in\n"
                "No Company,,,+919876512347,\n")
        response = await self.client.post("/leads/import", data={"defaultCountryCode": "+91", "mapping": json.dumps(
            {"Name": "prospect_name", "Company": "company_name", "Website": "company_website", "Phone": "phone",
             "Email": "email"})}, files={"file": ("leads.csv", body.encode(), "text/csv")})
        self.assertEqual(response.json()["contactDiscoveryQueued"], 1, response.text)
        job = (await self.db.execute(select(EnrichmentJob))).scalar_one()
        self.assertEqual(job.original_missing, ["email"])
        created = await self.client.post("/leads", json={"companyName": "Globex", "phone": "+919876512348"})
        self.assertEqual(created.status_code, 200, created.text)
        self.assertEqual((await self.db.execute(select(func.count()).select_from(EnrichmentJob))).scalar_one(), 2)

    async def test_a_lead_can_be_added_with_only_a_company_name_and_website(self):
        response = await self.client.post("/leads", json={
            "companyName": "Charotar University of Science and Technology", "companyWebsite": "https://www.charusat.ac.in",
            "email": "", "phone": ""})
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual((body["email"], body["phone"], body["companyWebsite"]),
                         (None, None, "https://www.charusat.ac.in/"))
        job = (await self.db.execute(select(EnrichmentJob).where(EnrichmentJob.lead_id == body["id"]))).scalar_one()
        self.assertEqual((job.status, job.original_missing), ("queued", ["email", "phone"]))
        again = await self.client.post("/leads", json={"companyName": "CHARUSAT", "companyWebsite": "charusat.ac.in"})
        self.assertEqual(again.status_code, 409, "the same company website is one lead")
        for incomplete in ({"companyName": "Acme"}, {"companyWebsite": "acme.in"}, {"companyName": "Acme", "companyWebsite": "not a url"}):
            self.assertEqual((await self.client.post("/leads", json=incomplete)).status_code, 400, incomplete)

    async def test_a_javascript_only_site_is_not_reported_as_having_no_contact(self):
        self.web.page("https://acmesolutions.in/", '<html><head><title>Acme</title><script src="/a.js"></script>'
                      '<script src="/b.js"></script><script src="/c.js"></script></head>'
                      '<body><div id="root"></div><noscript>Please enable JavaScript</noscript></body></html>')
        job = await self.run_discovery(await self.make_lead())
        self.assertEqual((job.status, job.outcome), ("unreadable", "website_js_rendered"))
        self.assertTrue(job.message.startswith("Could not inspect this JavaScript-rendered website"))
        self.assertIn("js_rendered", job.flags)
        self.assertTrue(any(e["status"] == "unreadable" for e in job.events))

    async def test_hunter_is_never_credited_with_a_phone(self):
        settings.hunter_api_key = "hk"
        self.acme_site(contact='<p>Phone: <a href="tel:+917926303456">call</a></p>')
        self.hunter_account()
        self.web.json("https://api.hunter.io/v2/domain-search", {"data": {"emails": [
            {"value": "info@acmesolutions.in", "type": "generic", "confidence": 95, "sources": [],
             "verification": {"date": "2026-09-01", "status": "valid"}}]}})
        lead = await self.make_lead()
        await self.run_discovery(lead)
        view = (await self.client.get(f"/enrichment/leads/{lead.id}")).json()
        phone = next(c for c in view["contacts"] if c["kind"] == "phone")
        self.assertEqual((phone["provider"], phone["providers"]), ("website_contact_scraper", ["website_contact_scraper"]))
        listed = (await self.client.get("/leads")).json()["items"][0]["discoveredContacts"]
        self.assertEqual(listed, {"email": "hunter", "phone": "website_contact_scraper"})
        counts = (await self.client.get("/enrichment")).json()["discovered"]["byProvider"]
        self.assertEqual(counts["hunter"], {"emails": 1, "phones": 0})

    async def test_auto_enroll_never_dials_a_phone_discovery_found(self):
        from app.services.campaign_engine import _auto_enroll
        campaign = Campaign(tenant_id=self.tenant.id, name="Auto", mode="leads_and_calling", auto_enroll_min_fit=50)
        self.db.add(campaign)
        found = await self.make_lead(phone="+917926303456")
        found.fit_total, found.field_sources = 90, {"phone": "company_website:https://acmesolutions.in/contact-us"}
        own = await self.make_lead(phone="+919825012345", company_name="Other Co")
        own.fit_total, own.field_sources = 90, {"phone": "source_post"}
        await self.db.commit()
        await _auto_enroll(self.db, campaign)
        await self.db.commit()
        enrolled = set((await self.db.execute(select(CampaignLead.lead_id))).scalars())
        self.assertEqual(enrolled, {own.id})

    # ── Safety of the fetcher ────────────────────────────────────────────────

    async def test_robots_txt_is_obeyed(self):
        self.acme_site()
        self.web.page("https://acmesolutions.in/robots.txt", "User-agent: *\nDisallow: /\n", ctype="text/plain")
        job = await self.run_discovery(await self.make_lead())
        self.assertEqual((job.status, job.outcome), ("blocked", "website_blocked"))
        self.assertFalse([r for r in self.web.hits("acmesolutions.in") if r.url.path != "/robots.txt"])

    async def test_a_slow_robots_txt_is_retried_not_called_a_refusal(self):
        """Seen on 26 Sep 2026: robots.txt timed out once and the site was reported as blocking us."""
        self.acme_site()

        def slow(request):
            raise httpx.ReadTimeout("timed out", request=request)
        self.web.routes["https://acmesolutions.in/robots.txt"] = slow
        self.web.routes["http://acmesolutions.in/robots.txt"] = slow
        job = await self.run_discovery(await self.make_lead())
        self.assertEqual(job.status, "retrying", "a timeout is tried again later")
        self.assertIsNone(job.outcome)
        self.assertNotIn("does not allow", job.message)
        self.assertFalse([r for r in self.web.hits("acmesolutions.in") if r.url.path != "/robots.txt"],
                         "no page is read while robots.txt is unknown")
        # Once robots.txt answers, the next attempt reads the site as normal.
        self.web.page("https://acmesolutions.in/robots.txt", "User-agent: *\nAllow: /\n", ctype="text/plain")
        async with SessionLocal() as db:
            row = await db.get(EnrichmentJob, job.id)
            row.next_attempt_at = utcnow()
            await db.commit()
        await enrichment.process_job(job.id, self.tenant.id)
        async with SessionLocal() as db:
            self.assertEqual((await db.get(EnrichmentJob, job.id)).outcome, "enriched")

    async def test_a_bot_check_is_reported_not_bypassed(self):
        self.web.page("https://acmesolutions.in/", "<html><title>Just a moment...</title><script>window._cf_chl_opt={}"
                      "</script></html>", status=403, headers={"cf-mitigated": "challenge"})
        job = await self.run_discovery(await self.make_lead())
        self.assertEqual(job.outcome, "website_blocked")
        self.assertIn("not bypassed", job.message)

    async def test_a_redirect_into_the_private_network_is_refused(self):
        self.web.page("https://acmesolutions.in/", "", status=302, headers={"location": "http://169.254.169.254/latest"})
        job = await self.run_discovery(await self.make_lead())
        self.assertEqual(job.outcome, "website_unreachable")
        self.assertFalse(self.web.hits("169.254.169.254"), "the internal address was never requested")

    async def test_private_and_odd_targets_are_refused_before_any_request(self):
        for host in ("127.0.0.1", "10.1.2.3", "169.254.169.254", "::1", "100.64.0.1"):
            with self.assertRaises(safe_fetch.UnsafeTarget, msg=host):
                await safe_fetch.resolve_public(host)
        for url in ("ftp://acme.in/", "https://user:pw@acme.in/", "https://acme.in:8080/"):
            with self.assertRaises(safe_fetch.UnsafeTarget, msg=url):
                safe_fetch.check_url(url)
        self.assertTrue(safe_fetch.is_public_ip("8.8.8.8"))
        self.assertFalse(safe_fetch.is_public_ip("::ffff:127.0.0.1"))

    async def test_a_huge_page_is_cut_off(self):
        self.web.page("https://big.example.in/", "<p>" + "x" * (safe_fetch.MAX_BYTES + 500_000) + "</p>")
        async with safe_fetch.new_client() as client:
            page = await safe_fetch.fetch(client, "https://big.example.in/")
        self.assertTrue(page.truncated)
        self.assertLessEqual(len(page.text), safe_fetch.MAX_BYTES)


class ExtractionTests(unittest.TestCase):
    def test_indian_phone_formats(self):
        self.assertEqual(normalize_phone("098250 12345"), ("+919825012345", False))
        self.assertEqual(normalize_phone("+91-79-2630-3456"), ("+917926303456", False))
        self.assertEqual(normalize_phone("91 79 26303456"), ("+917926303456", False))
        self.assertEqual(normalize_phone("+91 (0)79 2630 3456"), ("+917926303456", False))
        self.assertEqual(normalize_phone("tel:1800-266-1234"), ("+9118002661234", True))
        self.assertEqual(normalize_phone("+44 20 7946 0555"), ("+442079460555", False))
        for placeholder in ("9876543210", "+91 00000 00000", "1234567890", "9999999999", "12345"):
            self.assertIsNone(normalize_phone(placeholder), placeholder)

    def test_placeholder_and_third_party_emails_are_dropped(self):
        for bad in ("you@example.com", "email@acme.in", "abc123def456abc789def0@o1.ingest.sentry.io",
                    "logo@2x.png", "user@yourdomain.com"):
            self.assertIsNone(clean_email(bad), bad)
        self.assertEqual(clean_email("mailto:Sales@Acme.co.in?subject=Hi"), "sales@acme.co.in")

    def test_structured_data_says_whose_contact_it_is(self):
        html = """<script type="application/ld+json">{"@type":"Organization","name":"Acme","telephone":"+91 79 2630 3456",
        "employee":{"@type":"Person","name":"Rahul Sharma","email":"rahul.sharma@acme.in"}}</script>"""
        found = {f.value: f for f in read_page(html, "https://acme.in/").findings}
        self.assertIsNone(found["+917926303456"].person_name)
        self.assertEqual(found["rahul.sharma@acme.in"].person_name, "Rahul Sharma")

    def test_what_a_live_university_site_showed(self):
        """Regressions from the live check of charusat.ac.in (26 Sep 2026)."""
        html = ("<footer>Changa-388421 +91 2697 265011/21 info@charusat.ac.in</footer>"
                "<p>Sports Section Dr. Pritesh Patel sports.officer@charusat.ac.in +91-2697-265036</p>"
                "<p>the problem. Dr. Vijay Panchal vijaypanchal.cv@charusat.ac.in</p>"
                "<p>see https://x.in/2023/12345678/page</p>")
        found = {f.value: f for f in read_page(html, "https://www.charusat.ac.in/contact-us").findings}
        self.assertEqual(found["+912697265011"].section, "footer", "a '/21' second line must not hide the first")
        self.assertEqual(found["sports.officer@charusat.ac.in"].role, "department")
        self.assertIsNone(found["sports.officer@charusat.ac.in"].person_name, "a desk's mailbox is not its head's")
        self.assertEqual(found["vijaypanchal.cv@charusat.ac.in"].person_name, "Vijay Panchal")
        self.assertNotIn("+9112345678", found, "digits inside a URL are not a phone")

    def test_a_frameset_homepage_leads_to_its_framed_page(self):
        read = read_page('<frameset><frame src="https://ai.futurrizon.com" /></frameset>', "https://futurrizon.com/")
        self.assertIn(("https://ai.futurrizon.com", "(frame)"), read.links)

    def test_protected_emails_are_counted_not_decoded(self):
        read = read_page('<a href="/cdn-cgi/l/email-protection#0a6b">[email&#160;protected]</a>', "https://acme.in/")
        self.assertEqual((read.protected_emails, read.findings), (1, []))


if __name__ == "__main__":
    unittest.main()
