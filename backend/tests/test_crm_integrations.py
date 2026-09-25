"""Zoho CRM and Pipedrive next to HubSpot: connect, import, push, deliver.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
Zoho and Pipedrive are replaced by in-process fakes that answer the way their
documented APIs do (Zoho CRM v8 with a Self Client, Pipedrive v2 with an API
token); nothing leaves the machine.
"""
import json
import unittest
from datetime import timedelta
from unittest.mock import patch
from urllib.parse import parse_qs

import httpx
import test_billing_campaign_safety as fixtures
from sqlalchemy import select

from app.core.security import decrypt_secret
from app.models.db_models import CrmConnection, Delivery, Lead, utcnow
from app.services import crm, delivery

LEAD = {"id": "lead_1", "prospectName": "Asha Mehta", "companyName": "Acme Textiles", "email": "asha@acme.example",
        "phone": "+919876543210", "title": "Procurement head", "companyWebsite": "https://acme.example",
        "country": "India", "sourcePlatform": "Reddit", "sourceUrl": "https://reddit.com/r/x/1",
        "requirementTitle": "Needs an ERP partner", "fit": {"total": 82, "label": "Strong Fit"}}
NOTE = "<b>AI Sales Agent — hot prospect</b><br>Wants a demo next week."


class FakeZoho:
    """Zoho's accounts and CRM v8 endpoints, for one India-hosted org."""

    def __init__(self):
        self.requests: list[httpx.Request] = []
        self.refreshes = 0
        self.reject_field: str | None = None
        self.leads_pages = [[{"id": "1", "Last_Name": "Shah", "First_Name": "Ravi", "Email": "ravi@shah.example",
                              "Company": "Shah & Co", "City": "Surat", "Country": "India"}],
                            [{"id": "2", "Last_Name": "Iyer", "Phone": "+919000000002", "Company": "Iyer Steel"}]]

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        url = str(request.url)
        if url == "https://accounts.zoho.in/oauth/v2/token":
            form = parse_qs(request.content.decode())
            if form["grant_type"] == ["authorization_code"]:
                if form["code"] != ["good-code"]:
                    return httpx.Response(200, json={"error": "invalid_code"})
                return httpx.Response(200, json={"access_token": "at-1", "refresh_token": "rt-1", "expires_in": 3600,
                                                 "api_domain": "https://www.zohoapis.in", "token_type": "Bearer"})
            self.refreshes += 1
            return httpx.Response(200, json={"access_token": f"at-r{self.refreshes}", "expires_in": 3600})
        if not url.startswith("https://www.zohoapis.in/crm/v8/"):
            return httpx.Response(404)
        path = request.url.path.removeprefix("/crm/v8")
        if path == "/org":
            return httpx.Response(200, json={"org": [{"company_name": "Futurrizon Technologies"}]})
        if path == "/Leads/upsert":
            record = json.loads(request.content)["data"][0]
            if self.reject_field and self.reject_field in record:
                return httpx.Response(202, json={"data": [{"code": "INVALID_DATA", "status": "error",
                                                           "message": "invalid data",
                                                           "details": {"api_name": self.reject_field}}]})
            return httpx.Response(201, json={"data": [{"code": "SUCCESS", "action": "insert",
                                                       "details": {"id": "5001"}, "status": "success"}]})
        if path == "/Leads/5001/Notes":
            return httpx.Response(201, json={"data": [{"code": "SUCCESS", "details": {"id": "9001"}}]})
        if path == "/Leads" and request.method == "GET":
            page = int(request.url.params["page"])
            if page > len(self.leads_pages):
                return httpx.Response(204)
            return httpx.Response(200, json={"data": self.leads_pages[page - 1],
                                             "info": {"more_records": page < len(self.leads_pages)}})
        return httpx.Response(404)

    def calls(self, path: str) -> list[httpx.Request]:
        return [r for r in self.requests if r.url.path == path]


class FakePipedrive:
    """One Pipedrive company, answering on its own domain with an x-api-token."""

    def __init__(self):
        self.requests: list[httpx.Request] = []
        self.people = {"asha@acme.example": None}

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.headers.get("x-api-token") != "pd-token":
            return httpx.Response(401, json={"success": False, "error": "unauthorized access"})
        if request.url.host != "acme.pipedrive.com":
            return httpx.Response(404)
        path, q = request.url.path, request.url.params
        if path == "/api/v1/users/me":
            return httpx.Response(200, json={"data": {"company_name": "Acme Sales", "company_domain": "acme"}})
        if path == "/api/v2/organizations/search":
            return httpx.Response(200, json={"data": {"items": []}})
        if path == "/api/v2/organizations" and request.method == "POST":
            return httpx.Response(201, json={"data": {"id": 11, "name": json.loads(request.content)["name"]}})
        if path == "/api/v2/persons/search":
            return httpx.Response(200, json={"data": {"items": []}})
        if path == "/api/v2/persons" and request.method == "POST":
            return httpx.Response(201, json={"data": {"id": 21}})
        if path == "/api/v1/notes":
            return httpx.Response(201, json={"data": {"id": 31}})
        if path == "/api/v2/persons" and request.method == "GET":
            return httpx.Response(200, json={
                "data": [{"id": 1, "name": "Neha Rao", "first_name": "Neha", "last_name": "Rao",
                          "emails": [{"value": "neha@rao.example", "primary": True}], "phones": [], "org_id": 7}],
                "additional_data": {"next_cursor": None}})
        if path == "/api/v2/organizations" and request.method == "GET":
            assert q["ids"] == "7"
            return httpx.Response(200, json={"data": [{"id": 7, "name": "Rao Exports"}]})
        return httpx.Response(404)


def served_by(fake):
    return patch("app.services.crm._http", new=lambda: httpx.AsyncClient(transport=httpx.MockTransport(fake)))


class CrmTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    async def zoho_connected(self, fake: FakeZoho) -> CrmConnection:
        with served_by(fake):
            conn = await crm.connect_zoho(self.db, self.tenant, "in", "1000.CLIENT", "secret", "good-code")
        await self.db.commit()
        return conn

    # ── Zoho CRM ──

    async def test_zoho_connects_with_a_self_client_code_in_the_india_data_centre(self):
        fake = FakeZoho()
        conn = await self.zoho_connected(fake)
        self.assertEqual(conn.api_base, "https://www.zohoapis.in")
        self.assertEqual(conn.account_label, "Futurrizon Technologies")
        stored = json.loads(decrypt_secret(conn.credentials_enc))
        self.assertEqual((stored["region"], stored["refresh_token"]), ("in", "rt-1"))
        self.assertNotIn("rt-1", conn.credentials_enc, "the refresh token is stored encrypted")

    async def test_an_expired_code_says_how_to_get_a_new_one(self):
        with served_by(FakeZoho()), self.assertRaises(crm.CrmError) as caught:
            await crm.connect_zoho(self.db, self.tenant, "in", "1000.CLIENT", "secret", "stale-code")
        self.assertIn("Generate Code", str(caught.exception))

    async def test_a_token_is_never_sent_to_an_api_host_that_is_not_zohos(self):
        def elsewhere(request):
            return httpx.Response(200, json={"access_token": "at", "refresh_token": "rt", "expires_in": 3600,
                                             "api_domain": "https://evil.example"})
        with served_by(elsewhere), self.assertRaises(crm.CrmError):
            await crm.connect_zoho(self.db, self.tenant, "in", "1000.CLIENT", "secret", "good-code")

    async def test_zoho_push_upserts_the_lead_and_attaches_the_note(self):
        fake = FakeZoho()
        await self.zoho_connected(fake)
        with served_by(fake):
            record_id = await crm.push(self.db, self.tenant, "zoho", LEAD, NOTE)
        self.assertEqual(record_id, "5001")
        upsert = fake.calls("/crm/v8/Leads/upsert")[0]
        body = json.loads(upsert.content)
        record = body["data"][0]
        self.assertEqual((record["First_Name"], record["Last_Name"], record["Company"]),
                         ("Asha", "Mehta", "Acme Textiles"))
        self.assertEqual(body["duplicate_check_fields"], ["Email", "Phone"])
        self.assertEqual(upsert.headers["Authorization"], "Zoho-oauthtoken at-1")
        note = json.loads(fake.calls("/crm/v8/Leads/5001/Notes")[0].content)["data"][0]
        self.assertEqual(note["Parent_Id"], {"module": {"api_name": "Leads"}, "id": "5001"})
        self.assertNotIn("<b>", note["Note_Content"], "Zoho shows tags literally, so the note is plain text")
        self.assertEqual(fake.refreshes, 0, "a token that is still valid is reused, not renewed")

    async def test_an_expired_zoho_token_is_renewed_and_kept(self):
        fake = FakeZoho()
        conn = await self.zoho_connected(fake)
        conn.access_expires_at = utcnow() - timedelta(minutes=1)
        await self.db.commit()
        with served_by(fake):
            await crm.push(self.db, self.tenant, "zoho", LEAD, NOTE)
        await self.db.commit()
        self.assertEqual(fake.refreshes, 1)
        self.assertEqual(decrypt_secret(conn.access_token_enc), "at-r1")
        self.assertGreater(conn.access_expires_at, utcnow() + timedelta(minutes=50))

    async def test_a_field_zoho_refuses_is_dropped_rather_than_losing_the_lead(self):
        fake = FakeZoho()
        fake.reject_field = "Website"
        await self.zoho_connected(fake)
        with served_by(fake):
            self.assertEqual(await crm.push(self.db, self.tenant, "zoho", LEAD, NOTE), "5001")
        sent = [json.loads(r.content)["data"][0] for r in fake.calls("/crm/v8/Leads/upsert")]
        self.assertEqual(len(sent), 2)
        self.assertNotIn("Website", sent[1])

    async def test_a_lead_with_no_named_person_or_company_is_named_for_where_it_was_found(self):
        record = crm._zoho_record({"sourcePlatform": "Hacker News (Who is hiring)"})
        self.assertEqual(record["Last_Name"], "Prospect via Hacker News")
        self.assertEqual(record["Company"], "Not stated (found on Hacker News)")

    async def test_zoho_contacts_are_read_page_by_page(self):
        fake = FakeZoho()
        await self.zoho_connected(fake)
        with served_by(fake):
            contacts = await crm.list_contacts(self.db, self.tenant, "zoho")
        self.assertEqual([c["ref"] for c in contacts], ["zoho:lead/1", "zoho:lead/2"])
        self.assertEqual(contacts[1]["phone"], "+919000000002")
        fields = fake.calls("/crm/v8/Leads")[0].url.params["fields"]
        self.assertIn("Last_Name", fields)

    # ── Pipedrive ──

    async def test_pipedrive_connects_with_its_token_in_a_header(self):
        fake = FakePipedrive()
        with served_by(fake):
            conn = await crm.connect_pipedrive(self.db, self.tenant, "https://acme.pipedrive.com/deals", "pd-token")
        self.assertEqual((conn.api_base, conn.account_label), ("https://acme.pipedrive.com", "Acme Sales"))
        self.assertTrue(all("pd-token" not in str(r.url) for r in fake.requests), "the token never goes in a URL")

    async def test_a_wrong_pipedrive_token_is_refused_with_where_to_find_it(self):
        with served_by(FakePipedrive()), self.assertRaises(crm.CrmError) as caught:
            await crm.connect_pipedrive(self.db, self.tenant, "acme", "wrong")
        self.assertIn("Personal preferences", str(caught.exception))

    async def test_pipedrive_push_creates_the_organisation_person_and_note(self):
        fake = FakePipedrive()
        with served_by(fake):
            await crm.connect_pipedrive(self.db, self.tenant, "acme", "pd-token")
            await self.db.commit()
            person_id = await crm.push(self.db, self.tenant, "pipedrive", LEAD, NOTE)
        self.assertEqual(person_id, "21")
        person = json.loads(next(r.content for r in fake.requests
                                 if r.url.path == "/api/v2/persons" and r.method == "POST"))
        self.assertEqual(person["org_id"], 11)
        self.assertEqual(person["emails"][0]["value"], "asha@acme.example")
        note = json.loads(next(r.content for r in fake.requests if r.url.path == "/api/v1/notes"))
        self.assertEqual((note["person_id"], note["org_id"]), (21, 11))

    async def test_pipedrive_people_are_imported_with_their_organisation(self):
        fake = FakePipedrive()
        with served_by(fake):
            await crm.connect_pipedrive(self.db, self.tenant, "acme", "pd-token")
            await self.db.commit()
            contacts = await crm.list_contacts(self.db, self.tenant, "pipedrive")
        self.assertEqual(contacts[0]["company"], "Rao Exports")
        self.assertEqual(contacts[0]["ref"], "pipedrive:person/1")

    # ── One interface for all three ──

    async def test_settings_lists_every_crm_and_which_are_connected(self):
        await self.zoho_connected(FakeZoho())
        body = (await self.client.get("/integrations")).json()
        cards = {c["id"]: c for c in body["crms"]}
        self.assertEqual(list(cards), ["hubspot", "zoho", "pipedrive"])
        self.assertTrue(cards["zoho"]["connected"])
        self.assertEqual(cards["zoho"]["account"], "Futurrizon Technologies")
        self.assertFalse(cards["pipedrive"]["connected"])
        self.assertIn({"id": "in", "label": "India (zoho.in)"}, body["zoho"]["regions"])

    async def test_connecting_through_the_api_stores_nothing_when_zoho_refuses(self):
        with served_by(FakeZoho()):
            result = await self.client.put("/integrations/crm/zoho", json={
                "region": "in", "clientId": "1000.CLIENT", "clientSecret": "secret", "code": "stale-code"})
        self.assertEqual(result.status_code, 400)
        self.assertIsNone((await self.db.execute(select(CrmConnection))).scalar_one_or_none())

    async def test_importing_from_zoho_creates_deduplicated_leads(self):
        fake = FakeZoho()
        await self.zoho_connected(fake)
        with served_by(fake):
            first = (await self.client.post("/integrations/crm/zoho/import", params={"defaultCountryCode": "91"})).json()
            again = (await self.client.post("/integrations/crm/zoho/import", params={"defaultCountryCode": "91"})).json()
        self.assertEqual((first["created"], again["created"], again["duplicates"]), (2, 0, 2))
        lead = (await self.db.execute(select(Lead).where(Lead.source_url == "zoho:lead/1"))).scalar_one()
        self.assertEqual((lead.source_platform, lead.company_name), ("Zoho CRM", "Shah & Co"))

    async def test_an_unconnected_crm_is_a_clear_400(self):
        result = await self.client.post("/integrations/crm/pipedrive/import")
        self.assertEqual(result.status_code, 400)
        self.assertIn("Connect Pipedrive first", result.json()["detail"])

    async def test_an_interested_prospect_is_queued_for_each_connected_crm_and_delivered(self):
        fake = FakeZoho()
        await self.zoho_connected(fake)
        providers = await crm.stored_connected(self.db, self.tenant)
        self.assertEqual(providers, ["zoho"])
        delivery.queue(self.db, self.tenant, "call.analyzed", {}, lead=LEAD, call={"id": "c"}, crms=providers)
        delivery.queue(self.db, self.tenant, "prospect.interested", {}, lead=LEAD, call={"id": "c", "summary": "Hot"},
                       crms=providers)
        await self.db.commit()
        row = (await self.db.execute(select(Delivery))).scalar_one()
        self.assertEqual((row.target, row.event, row.endpoint), ("zoho", "prospect.interested", "Zoho CRM"))
        with served_by(fake):
            await delivery.process(row.id)
        await self.db.refresh(row)
        self.assertEqual(row.status, "delivered")
        self.assertIn("5001", fake.calls("/crm/v8/Leads/5001/Notes")[0].url.path)


if __name__ == "__main__":
    unittest.main()
