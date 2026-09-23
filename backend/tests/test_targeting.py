"""Target industries and locations filter results instead of only steering the prompt.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
"""
import unittest
from unittest.mock import AsyncMock, patch

import test_billing_campaign_safety as fixtures

from app.routers.leads import _clean_search_filters
from app.services.campaign_engine import enroll_leads
from app.services.gemini_service import gemini_service
from app.services.targeting import industry_matches, location_matches


class LocationTests(unittest.TestCase):
    def test_a_lead_elsewhere_is_removed(self):
        self.assertFalse(location_matches("Austin, Texas", "United States", ["Gujarat"]))

    def test_a_city_inside_the_chosen_state_is_kept(self):
        """Posts name the city, not the state."""
        self.assertTrue(location_matches("Surat", None, ["Gujarat"]))

    def test_a_city_in_a_different_state_is_removed(self):
        self.assertFalse(location_matches("Mumbai", "India", ["Gujarat"]))

    def test_choosing_india_covers_its_states_and_cities(self):
        self.assertTrue(location_matches("Chennai", None, ["India"]))

    def test_only_india_cannot_be_shown_to_be_outside_an_indian_state(self):
        self.assertTrue(location_matches(None, "India", ["Gujarat"]))

    def test_a_country_written_another_way_still_matches(self):
        self.assertTrue(location_matches("London", "UK", ["United Kingdom"]))

    def test_the_most_specific_part_of_a_typed_location_is_what_counts(self):
        self.assertTrue(location_matches("Ahmedabad", None, ["Ahmedabad, Gujarat"]))
        self.assertFalse(location_matches("Surat", None, ["Ahmedabad, Gujarat"]))

    def test_unknown_and_remote_are_never_evidence_of_being_elsewhere(self):
        self.assertTrue(location_matches(None, None, ["Gujarat"]), "no location is not a wrong location")
        self.assertTrue(location_matches("Remote", None, ["Gujarat"]))

    def test_no_target_keeps_everything(self):
        self.assertTrue(location_matches("Austin, Texas", "United States", []))

    def test_short_words_are_not_matched_inside_longer_ones(self):
        self.assertFalse(location_matches("Business Bay", "Unknownland", ["USA"]))


class IndustryTests(unittest.TestCase):
    def test_a_different_industry_is_removed(self):
        self.assertFalse(industry_matches("Retail", ["Healthcare"]))

    def test_abbreviations_and_spacing_match_their_long_form(self):
        self.assertTrue(industry_matches("IT Services", ["Information Technology"]))
        self.assertTrue(industry_matches("Hospitals and Health Care", ["Healthcare"]))

    def test_a_shared_generic_word_is_not_a_match(self):
        self.assertFalse(industry_matches("Education Technology", ["Information Technology"]))

    def test_an_unknown_industry_is_kept(self):
        self.assertTrue(industry_matches(None, ["Healthcare"]))
        self.assertTrue(industry_matches("", ["Healthcare"]))


class CampaignRegionTests(unittest.IsolatedAsyncioTestCase):
    """A campaign aimed at a region does not call people known to be outside it."""

    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown
    lead = fixtures.DatabaseTests.lead

    async def placed(self, location):
        lead = await self.lead()
        lead.location = location
        await self.db.flush()
        return lead

    async def test_only_leads_in_or_possibly_in_the_region_are_enrolled(self):
        self.campaign.target_regions = ["Gujarat"]
        inside, outside, unknown = await self.placed("Surat"), await self.placed("Austin, Texas"), await self.placed(None)
        result = await enroll_leads(self.db, self.campaign, [inside.id, outside.id, unknown.id])
        self.assertEqual(result["added"], 2, "Surat and the lead with no location are kept")
        self.assertEqual([s["leadId"] for s in result["skipped"]], [outside.id])
        self.assertIn("target regions", result["skipped"][0]["reason"])

    async def test_no_regions_means_anywhere(self):
        self.campaign.target_regions = []
        far = await self.placed("Austin, Texas")
        self.assertEqual((await enroll_leads(self.db, self.campaign, [far.id]))["added"], 1)


class SmartSearchTests(unittest.IsolatedAsyncioTestCase):
    """A sentence becomes the lead list's own filters, and nothing the list doesn't know."""

    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown
    lead = fixtures.DatabaseTests.lead

    def test_unknown_keys_and_impossible_values_are_dropped(self):
        cleaned = _clean_search_filters({
            "q": "sharepoint", "location": "Gujarat", "withinDays": 30, "hasPhone": True,
            "minFit": 500, "status": "wizard", "sort": "random", "deleteEverything": True, "hot": "yes"})
        self.assertEqual(cleaned, {"q": "sharepoint", "location": "Gujarat", "withinDays": 30, "hasPhone": True})

    async def test_without_an_ai_key_the_words_are_searched_as_typed(self):
        with patch.object(gemini_service, "is_configured", return_value=False):
            body = (await self.client.post("/leads/smart-search", json={"query": "sharepoint in Pune"})).json()
        self.assertEqual(body, {"filters": {"q": "sharepoint in Pune"}, "usedAI": False})

    async def test_the_models_answer_is_cleaned_before_it_is_used(self):
        answer = {"q": "sharepoint", "location": "Pune", "withinDays": 30, "invented": "x"}
        with patch.object(gemini_service, "is_configured", return_value=True), \
             patch.object(gemini_service, "generate_object", new=AsyncMock(return_value=answer)):
            body = (await self.client.post("/leads/smart-search",
                                           json={"query": "पुणे में SharePoint वाली कंपनियाँ"})).json()
        self.assertEqual(body["filters"], {"q": "sharepoint", "location": "Pune", "withinDays": 30})
        self.assertTrue(body["usedAI"])

    async def test_a_state_filter_finds_its_cities_and_nothing_elsewhere(self):
        surat, austin = await self.lead(), await self.lead()
        surat.location, austin.location = "Surat", "Austin, Texas"
        await self.db.commit()
        items = (await self.client.get("/leads", params={"location": "Gujarat"})).json()["items"]
        self.assertEqual([i["id"] for i in items], [surat.id])

    async def test_a_smart_search_can_be_saved_as_a_segment(self):
        response = await self.client.post("/lead-segments", json={
            "name": "Gujarat this month", "filters": {"location": "Gujarat", "withinDays": 30}})
        self.assertEqual(response.status_code, 201, response.text)


if __name__ == "__main__":
    unittest.main()
