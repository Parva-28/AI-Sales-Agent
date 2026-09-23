"""A workspace sets its own scoring weights, and a campaign can target a saved segment.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
"""
import unittest

import test_billing_campaign_safety as fixtures

from app.models.db_models import Lead, LeadSegment
from app.services.scoring import WEIGHTS, normalize_weights, weighted_total


class WeightTests(unittest.TestCase):
    def test_weights_are_scaled_to_sum_to_one(self):
        w = normalize_weights({"intent": 2, "icp": 1, "urgency": 1, "freshness": 0})
        self.assertAlmostEqual(sum(w.values()), 1.0)
        self.assertAlmostEqual(w["intent"], 0.5)

    def test_nothing_usable_falls_back_to_the_defaults(self):
        self.assertEqual(normalize_weights(None), WEIGHTS)
        self.assertEqual(normalize_weights({"intent": 0, "icp": 0, "urgency": 0, "freshness": 0}), WEIGHTS)
        self.assertEqual(normalize_weights({"intent": -5, "icp": 1, "urgency": 1, "freshness": 1}), WEIGHTS)

    def test_a_weighting_changes_the_total(self):
        self.assertEqual(weighted_total(100, 0, 0, 0, {"intent": 1, "icp": 0, "urgency": 0, "freshness": 0}), 100)
        self.assertEqual(weighted_total(100, 0, 0, 0), 35, "the default weighting is unchanged")


class WorkspaceScoringTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown
    lead = fixtures.DatabaseTests.lead

    async def scored_lead(self, intent, icp, urgency, freshness):
        lead = await self.lead()
        lead.fit_intent, lead.fit_icp, lead.fit_urgency, lead.fit_freshness = intent, icp, urgency, freshness
        lead.fit_total = weighted_total(intent, icp, urgency, freshness)
        await self.db.commit()
        return lead

    async def test_new_weights_rescore_every_lead_without_asking_the_model(self):
        urgent = await self.scored_lead(10, 10, 100, 10)
        before = urgent.fit_total
        response = await self.client.put("/workspace/scoring",
                                         json={"intent": 0, "icp": 0, "urgency": 1, "freshness": 0})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()["custom"])
        self.assertEqual(response.json()["rescored"], 1)
        await self.db.refresh(urgent)
        self.assertEqual(urgent.fit_total, 100, "only urgency counts now")
        self.assertGreater(urgent.fit_total, before)

    async def test_resetting_restores_the_platform_weighting(self):
        lead = await self.scored_lead(100, 0, 0, 0)
        await self.client.put("/workspace/scoring", json={"intent": 1, "icp": 0, "urgency": 0, "freshness": 0})
        body = (await self.client.delete("/workspace/scoring")).json()
        self.assertFalse(body["custom"])
        await self.db.refresh(lead)
        self.assertEqual(lead.fit_total, 35)

    async def test_a_weighting_of_nothing_is_refused(self):
        response = await self.client.put("/workspace/scoring",
                                         json={"intent": 0, "icp": 0, "urgency": 0, "freshness": 0})
        self.assertEqual(response.status_code, 400)


class SegmentCampaignTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown
    lead = fixtures.DatabaseTests.lead

    async def test_a_campaign_enrols_what_a_saved_segment_matches(self):
        strong, weak = await self.lead(), await self.lead()
        strong.fit_total, weak.fit_total = 90, 20
        segment = LeadSegment(tenant_id=self.tenant.id, name="Strong", filters={"minFit": 80})
        self.db.add(segment)
        await self.db.commit()
        response = await self.client.post(f"/campaigns/{self.campaign.id}/leads", json={"segmentId": segment.id})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["added"], 1, "only the lead the segment matches")

    async def test_another_workspaces_segment_is_not_found(self):
        response = await self.client.post(f"/campaigns/{self.campaign.id}/leads", json={"segmentId": "seg_nope"})
        self.assertEqual(response.status_code, 404)

    async def test_nothing_chosen_is_refused(self):
        response = await self.client.post(f"/campaigns/{self.campaign.id}/leads", json={})
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
