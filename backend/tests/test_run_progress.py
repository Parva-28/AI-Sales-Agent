"""The discovery progress ring shows how much of a run's work is really done."""
import unittest

import test_billing_campaign_safety  # noqa: F401  (must load before any app module)

from app.core.serializers import run_out, run_progress
from app.models.db_models import DiscoveryRun


def run(**kw) -> DiscoveryRun:
    return DiscoveryRun(**{"status": "running", "phase": "fetching", "sources": ["a", "b", "c", "d"],
                           "cursor": {}, "staged": {}, **kw})


class RunProgressTests(unittest.TestCase):
    def test_it_climbs_through_the_phases_and_only_ends_at_100_when_done(self):
        steps = [
            run(),
            run(cursor={"sourcesDone": ["a", "b"]}),
            run(phase="qualifying", cursor={"qualifyIndex": 0}, staged={"posts": [{}] * 40}),
            run(phase="qualifying", cursor={"qualifyIndex": 20}, staged={"posts": [{}] * 40}),
            run(phase="qualifying", cursor={"qualifyIndex": 40}, staged={"posts": [{}] * 40}),
            run(phase="finalising"),
            run(status="completed"),
        ]
        values = [run_progress(r) for r in steps]
        self.assertEqual(values, sorted(values), "progress never goes backwards")
        self.assertEqual(values[0], 0)
        self.assertEqual(values[1], 15)
        self.assertEqual(values[3], 62)
        self.assertTrue(all(v < 100 for v in values[:-1]), "not 100 while the run is still working")
        self.assertEqual(values[-1], 100)

    def test_a_run_with_nothing_to_grade_does_not_divide_by_zero(self):
        self.assertEqual(run_progress(run(phase="qualifying", staged={"posts": []})), 30)

    def test_the_api_carries_progress_and_phase(self):
        body = run_out(run(cursor={"sourcesDone": ["a"]}))
        self.assertEqual((body["phase"], body["progress"]), ("fetching", 8))
        self.assertIsNone(run_out(run(status="failed"))["phase"])
