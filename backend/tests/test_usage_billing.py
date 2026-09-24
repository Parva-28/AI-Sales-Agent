"""Usage-based pricing: a plan's allowance, and usage beyond it priced per unit.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
"""
import unittest

import test_billing_campaign_safety as fixtures

from app.core.activity import record_usage
from app.routers.billing import PLANS, USAGE_RATES


class UsageEstimateTests(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = fixtures.DatabaseTests.asyncSetUp
    asyncTearDown = fixtures.DatabaseTests.asyncTearDown

    async def estimate(self):
        return (await self.client.get("/billing/estimate")).json()

    async def test_usage_within_the_allowance_costs_only_the_plan(self):
        record_usage(self.db, self.tenant.id, "voice_seconds", 600)  # 10 minutes
        await self.db.commit()
        body = await self.estimate()
        voice = next(line for line in body["lines"] if line["unit"] == "voiceMinutes")
        self.assertEqual((voice["used"], voice["overage"], voice["amount"]), (10.0, 0, 0))
        self.assertEqual(body["total"], PLANS[self.tenant.plan]["priceMonthly"])

    async def test_usage_beyond_the_allowance_is_priced_per_unit(self):
        included = PLANS[self.tenant.plan]["leads"]
        record_usage(self.db, self.tenant.id, "lead_created", included + 40)
        await self.db.commit()
        contacts = next(line for line in (await self.estimate())["lines"] if line["unit"] == "contacts")
        self.assertEqual(contacts["overage"], 40)
        self.assertAlmostEqual(contacts["amount"], round(40 * USAGE_RATES["contacts"], 2))

    async def test_it_says_whether_anything_can_actually_be_charged(self):
        self.assertIn("paymentConnected", await self.estimate())


if __name__ == "__main__":
    unittest.main()
