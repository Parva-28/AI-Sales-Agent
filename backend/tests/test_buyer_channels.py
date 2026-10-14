"""Journey steps 3 and 4: the AI decides where a business's buyers post and discovery
searches there; a paid plan can be chosen without Stripe when the operator bills by
invoice.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
"""
import unittest
from unittest.mock import AsyncMock, patch

from sqlalchemy import select

import test_billing_campaign_safety as fixtures

from app.config import settings
from app.models.db_models import AuditLog, BusinessProfile, DiscoveryRun, utcnow
from app.services import buyer_channels, scheduler
from app.services.connectors import RawPost
from app.services.discovery import default_sources_for, fetch_posts, persona_sources

ONLY_FREE = "app.services.buyer_channels.source_available"
PLAN_CALL = "app.services.buyer_channels.gemini_service.generate_object"


def free_sources_and_search(source_id: str) -> bool:
    return source_id not in ("x", "samgov")


class ChannelPlanTests(unittest.TestCase):
    def test_unknown_sources_and_directory_sites_are_dropped(self):
        raw = {"sources": [{"id": "reddit", "reason": "Ops managers ask for tools there"}, {"id": "madeup"},
                           {"id": "reddit", "reason": "duplicate"}],
               "sites": [{"domain": "https://www.gem.gov.in/tenders", "reason": "Indian public buyers"},
                         {"domain": "clutch.co", "reason": "vendor directory"},
                         {"domain": "acme.example", "reason": "the seller's own site"},
                         {"domain": "not a domain", "reason": ""}]}
        with patch(ONLY_FREE, side_effect=free_sources_and_search):
            plan = buyer_channels.clean_plan(raw, own_site="https://acme.example")
        self.assertEqual([s["id"] for s in plan["sources"]], ["reddit"])
        self.assertEqual([s["domain"] for s in plan["sites"]], ["gem.gov.in"])

    def test_the_plan_decides_the_sources(self):
        profile = BusinessProfile(buyer_channels={"sources": [{"id": "reddit"}, {"id": "social"}, {"id": "hackernews"}],
                                                  "sites": [{"domain": "gem.gov.in"}]})
        with patch("app.services.discovery.source_available", side_effect=free_sources_and_search), \
                patch(ONLY_FREE, side_effect=free_sources_and_search):
            chosen = default_sources_for("business", profile)
        self.assertEqual(chosen, ["reddit", "social", "hackernews", "sites"])
        self.assertNotIn("freelancer", chosen)

    def test_a_narrow_plan_is_widened_from_the_persona(self):
        profile = BusinessProfile(buyer_channels={"sources": [{"id": "reddit"}], "sites": []})
        with patch("app.services.discovery.source_available", side_effect=free_sources_and_search), \
                patch(ONLY_FREE, side_effect=free_sources_and_search):
            chosen = default_sources_for("business", profile)
        self.assertEqual(chosen[0], "reddit")
        self.assertGreaterEqual(len(chosen), 3)

    def test_no_plan_falls_back_to_the_persona(self):
        with patch("app.services.discovery.source_available", side_effect=free_sources_and_search):
            self.assertEqual(default_sources_for("individual", BusinessProfile()), persona_sources("individual"))


class SiteSearchTests(unittest.IsolatedAsyncioTestCase):
    async def test_suggested_sites_that_do_not_exist_are_dropped(self):
        sites = [{"domain": "gem.gov.in", "reason": ""}, {"domain": "tenders.gov.in", "reason": ""}]
        with patch("app.services.buyer_channels._answers", new=AsyncMock(side_effect=[True, False])):
            self.assertEqual([s["domain"] for s in await buyer_channels.keep_real_sites(sites)], ["gem.gov.in"])

    async def test_sites_are_searched_only_on_the_planned_domains(self):
        seen = {}

        async def fake_search(client, query, limit, domains=None):
            seen["domains"] = domains
            return [RawPost(platform="Web (gem.gov.in)", url="https://gem.gov.in/bid/1", title="Bid", text="need x")]

        with patch.dict("app.services.discovery.SOURCES", {"sites": {"fn": fake_search, "style": "phrase", "needs_sites": True}}):
            posts, stats = await fetch_posts(["sites"], ["x"], ["need x"], ["gem.gov.in"])
            self.assertEqual(seen["domains"], ["gem.gov.in"])
            self.assertEqual(len(posts), 1)
            # Without planned sites the source is skipped instead of searching the whole web.
            posts, stats = await fetch_posts(["sites"], ["x"], ["need x"], [])
        self.assertEqual(posts, [])
        self.assertNotIn("sites", stats)

    async def test_a_provider_out_of_credits_is_named_once_and_not_asked_again(self):
        """Seen 9 Oct 2026: every Tavily source said only "error" and no lead was found."""
        import httpx

        asked = []

        async def refused(client, query, limit):
            asked.append(query)
            request = httpx.Request("POST", "https://api.tavily.com/search")
            raise httpx.HTTPStatusError("432", request=request, response=httpx.Response(432, request=request))

        async def works(client, query, limit):
            return [RawPost(platform="Freelancer", url=f"https://f.test/{query}", title=query, text="need x")]

        keywords = ["a", "b", "c", "d", "e", "f", "g", "h"]
        with patch.dict("app.services.discovery.SOURCES", {"social": {"fn": refused, "style": "keyword"},
                                                          "freelancer": {"fn": works, "style": "keyword"}}):
            posts, stats = await fetch_posts(["social", "freelancer"], keywords, [])
        self.assertEqual(stats["social"]["errors"], ["Tavily: search credits used up (HTTP 432)"])
        self.assertLess(len(asked), len(keywords), "once refused, the provider is not asked for every query")
        self.assertEqual(len(posts), len(keywords), "the sources that work are unaffected")

    async def test_a_key_in_a_request_url_never_reaches_the_run(self):
        """Seen 9 Oct 2026: SAM.gov's api_key was stored in the run's source errors."""
        import httpx

        async def failing(client, query, limit):
            request = httpx.Request("GET", "https://api.sam.gov/opportunities/v2/search?api_key=SAM-secret123&q=x")
            raise httpx.HTTPStatusError("500 for url " + str(request.url), request=request,
                                        response=httpx.Response(500, request=request))

        async def unreachable(client, query, limit):
            raise httpx.ConnectError("failed for https://example.test/s?token=abc&key=k2")

        with patch.dict("app.services.discovery.SOURCES", {"samgov": {"fn": failing, "style": "keyword"},
                                                          "ted": {"fn": unreachable, "style": "keyword"}}):
            _, stats = await fetch_posts(["samgov", "ted"], ["x"], [])
        shown = " ".join(stats["samgov"]["errors"] + stats["ted"]["errors"])
        for secret in ("SAM-secret123", "abc", "k2"):
            self.assertNotIn(secret, shown)
        self.assertEqual(stats["samgov"]["errors"], ["HTTP 500 from api.sam.gov"])


class ChannelEndpointTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    async def profile(self, **kw):
        profile = BusinessProfile(tenant_id=self.tenant.id, company_name="Acme", description="SharePoint consulting",
                                  services=[{"name": "SharePoint migration"}], validation_status="approved",
                                  analyzed_at=utcnow(), **kw)
        self.db.add(profile)
        await self.db.commit()
        return profile

    async def test_replanning_stores_the_ai_choice(self):
        await self.profile()
        answer = {"sources": [{"id": "reddit", "reason": "IT managers ask r/sharepoint"}],
                  "sites": [{"domain": "techcommunity.microsoft.com", "reason": "SharePoint admins ask for help"}]}
        with patch("app.routers.business.gemini_service.is_configured", return_value=True), \
                patch("app.services.buyer_channels.gemini_service.is_configured", return_value=True), \
                patch(PLAN_CALL, new=AsyncMock(return_value=answer)), patch(ONLY_FREE, side_effect=free_sources_and_search),                 patch("app.services.buyer_channels._answers", new=AsyncMock(return_value=True)):
            result = await self.client.post("/business/channels")
        self.assertEqual(result.status_code, 200)
        channels = result.json()["buyerChannels"]
        self.assertEqual(channels["sources"][0]["id"], "reddit")
        self.assertEqual(channels["sites"][0]["domain"], "techcommunity.microsoft.com")

    async def test_editing_what_is_sold_clears_the_plan(self):
        await self.profile(buyer_channels={"sources": [{"id": "reddit", "reason": ""}], "sites": []})
        with patch("app.routers.business.gemini_service.is_configured", return_value=False):
            await self.client.put("/business/profile", json={"services": [{"name": "Power BI dashboards"}]})
        profile = (await self.db.execute(select(BusinessProfile))).scalar_one()
        await self.db.refresh(profile)
        self.assertIsNone(profile.buyer_channels)

    async def test_a_run_left_to_the_ai_is_marked_so_rescans_follow_the_plan(self):
        await self.profile(buyer_channels={"sources": [{"id": "hackernews", "reason": ""}], "sites": []})
        with patch("app.routers.discovery.gemini_service.is_configured", return_value=True), \
                patch("app.routers.discovery.start_background_run"):
            result = await self.client.post("/discovery/run", json={"onboarding": True})
        self.assertEqual(result.status_code, 202)
        self.assertEqual(result.json()["trigger"], "onboarding")
        self.assertTrue(result.json()["criteria"]["autoSources"])
        self.assertIn("hackernews", result.json()["sources"])

    async def test_scheduled_rescan_resolves_sources_again_when_left_to_the_ai(self):
        await self.profile()
        self.tenant.continuous_discovery = True
        old = utcnow().replace(year=2020)
        self.db.add(DiscoveryRun(tenant_id=self.tenant.id, status="completed", sources=["freelancer"],
                                 criteria={"minFit": 50, "autoSources": True}, started_at=old))
        await self.db.commit()
        # The sweep only queues the run; nothing executes until the job worker picks it up.
        await scheduler.scheduled_discovery()
        runs = (await self.db.execute(select(DiscoveryRun).where(DiscoveryRun.trigger == "scheduled"))).scalars().all()
        self.assertEqual(runs[0].sources, [])  # resolved from the channel plan when it runs


class InvoiceBillingTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    async def test_invoice_billing_applies_the_plan_and_says_so(self):
        with patch.object(settings, "stripe_secret_key", ""), patch.object(settings, "manual_billing", True):
            result = await self.client.post("/billing/change-plan", json={"plan": "starter"})
            sub = (await self.client.get("/billing/subscription")).json()
        self.assertEqual(result.status_code, 200)
        self.assertTrue(result.json()["invoiced"])
        self.assertEqual(sub["tenant"]["plan"], "starter")
        self.assertEqual(sub["paymentProvider"], "invoice")
        entry = (await self.db.execute(select(AuditLog).where(AuditLog.action == "billing.plan_changed"))).scalar_one()
        self.assertEqual(entry.detail["payment"], "invoice")


class LeadFreshnessAndRankingTests(unittest.IsolatedAsyncioTestCase):
    """Step 8: what reaches the AI is written by buyers, and an old post is never shown as new."""

    def test_vendor_pages_are_dropped_and_buyer_posts_come_first(self):
        from app.services.discovery import keyword_prefilter
        vendor = RawPost(platform="Web (acme)", url="u1", title="SharePoint Migration Services",
                         text="We offer SharePoint migration. Contact us today for a free quote. Why choose us?")
        article = RawPost(platform="Web (blog)", url="u2", title="SharePoint migration guide", text="Steps for a SharePoint migration.",
                          extra={"source_id": "web"})
        buyer = RawPost(platform="LinkedIn (public post)", url="u3", title="",
                        text="We are looking for a SharePoint migration partner for 400 users.", extra={"source_id": "social"})
        ranked = keyword_prefilter([vendor, article, buyer], ["sharepoint", "sharepoint migration"])
        self.assertEqual([p.url for p in ranked], ["u3", "u2"])

    async def test_an_undated_post_found_to_be_old_is_dropped(self):
        from datetime import timedelta
        from app.models.db_models import Lead
        from app.services.discovery import date_undated
        old = Lead(tenant_id="t", source_url="https://a.example/old", fit_intent=60, fit_icp=60, fit_urgency=40,
                   fit_freshness=50, fit_total=55)
        new = Lead(tenant_id="t", source_url="https://a.example/new", fit_intent=60, fit_icp=60, fit_urgency=40,
                   fit_freshness=50, fit_total=55)
        unknown = Lead(tenant_id="t", source_url="https://a.example/unknown", fit_total=55)
        found = {"https://a.example/old": utcnow() - timedelta(days=900), "https://a.example/new": utcnow() - timedelta(days=1)}
        with patch("app.services.discovery.resolve_dates", new=AsyncMock(return_value=found)):
            kept, dropped = await date_undated([old, new, unknown], 30)
        self.assertEqual((dropped, [l.source_url for l in kept]), (1, ["https://a.example/new", "https://a.example/unknown"]))
        self.assertEqual((new.fit_freshness, new.field_sources["source_posted_at"]), (100, "source_page"))
        self.assertIsNone(unknown.source_posted_at)

    def test_stack_exchange_urls_are_dated_through_the_api(self):
        from app.services.post_dates import date_from_markup, stack_exchange_ref
        self.assertEqual(stack_exchange_ref("https://sharepoint.stackexchange.com/a/288617"), ("sharepoint", "answers", "288617"))
        self.assertEqual(stack_exchange_ref("https://stackoverflow.com/questions/12/x"), ("stackoverflow", "questions", "12"))
        self.assertIsNone(stack_exchange_ref("https://example.com/questions/12"))
        page = '<meta property="article:published_time" content="2026-09-10T08:00:00Z"><time datetime="2026-09-12">'
        self.assertEqual(date_from_markup(page).day, 10)


class GroqRotationTests(unittest.IsolatedAsyncioTestCase):
    async def test_a_rate_limited_groq_model_hands_over_to_the_next(self):
        from app.services.gemini_service import GROQ_MODELS, TransientAIError, gemini_service
        tried = []

        async def fake_call(api_url, api_key, model, prompt, extra_headers=None, extra_payload=None, timeout=None):
            tried.append(model)
            if len(tried) < 3:
                raise TransientAIError("429 rate limit")
            return "{}"

        with patch.object(gemini_service, "_call_openai_compatible", side_effect=fake_call), \
                patch.object(gemini_service, "_provider_keys", return_value={"groq": "k", "openrouter": "", "openai": "", "gemini": ""}), \
                patch.object(gemini_service, "_model_override", return_value=""):
            self.assertEqual(await gemini_service._generate_with("groq", "p"), "{}")
        self.assertEqual(tried, list(GROQ_MODELS))
