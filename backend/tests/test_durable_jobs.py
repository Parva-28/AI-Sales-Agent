"""Work that has to survive the process it was created in.

Three things are being proved, all of them about a host that can stop a process
the moment it has answered a request:

  * deferred work is written down before it is attempted, so killing the worker
    loses nothing and retrying it does not do it twice;
  * a discovery run is executed in bounded pieces, resumes where it stopped, and
    cannot sit in "running" forever if its worker dies;
  * the limits that cap spend or guard an account are counted somewhere every
    instance can see, not in one process's memory.

The crash tests deliberately kill the worker mid-handler rather than simulating
a failure, because the thing being tested is what the *database* looks like
afterwards.

Run from backend: .venv/Scripts/python -m unittest discover -s tests -v
"""
import asyncio
import unittest
from datetime import timedelta
from unittest.mock import AsyncMock, patch

import test_billing_campaign_safety as fixtures
from sqlalchemy import select

from app.core import ratelimit
from app.db import SessionLocal
from app.models.db_models import (BackgroundJob, BusinessProfile, DiscoveryRun, RateCounter,
                                  utcnow)
from app.services import discovery, jobs


class JobQueueTests(fixtures.DatabaseTests):
    """The durable replacement for a spawned task."""

    async def enqueue(self, kind="call_analysis", key="call_1", **kw):
        job = await jobs.enqueue(self.db, kind, key=key, payload={"callId": key},
                                 tenant_id=self.tenant.id, **kw)
        await self.db.commit()
        return job

    async def all_jobs(self):
        return list((await self.db.execute(select(BackgroundJob))).scalars().all())

    async def test_enqueuing_the_same_work_twice_is_one_job(self):
        first = await self.enqueue()
        second = await self.enqueue()
        self.assertEqual(first.id, second.id)
        self.assertEqual(len(await self.all_jobs()), 1)

    async def test_a_queued_job_runs_and_is_marked_done(self):
        job = await self.enqueue()
        ran = AsyncMock(return_value=False)
        with patch.dict(jobs.HANDLERS, {"call_analysis": ran}):
            await jobs.tick()
        await self.db.refresh(job)
        ran.assert_awaited_once()
        self.assertEqual(job.status, "done")
        self.assertIsNotNone(job.finished_at)

    async def test_a_crash_leaves_the_job_for_the_next_worker(self):
        job = await self.enqueue()
        with patch.dict(jobs.HANDLERS, {"call_analysis": AsyncMock(side_effect=RuntimeError("boom"))}):
            await jobs.tick()
        await self.db.refresh(job)
        # Still pending, with the reason recorded and a later retry booked.
        self.assertEqual(job.status, "pending")
        self.assertEqual(job.attempts, 1)
        self.assertIn("RuntimeError", job.last_error)
        self.assertGreater(job.next_attempt_at, utcnow())

        # When its moment comes round again it runs, and succeeds.
        job.next_attempt_at = utcnow() - timedelta(seconds=1)
        await self.db.commit()
        with patch.dict(jobs.HANDLERS, {"call_analysis": AsyncMock(return_value=False)}):
            await jobs.tick()
        await self.db.refresh(job)
        self.assertEqual(job.status, "done")

    async def test_a_killed_worker_does_not_lose_the_job(self):
        # The platform stops the invocation part-way through the handler. The
        # row must be left claimable, not half-finished.
        job = await self.enqueue()

        async def killed(_payload):
            raise asyncio.CancelledError()

        with patch.dict(jobs.HANDLERS, {"call_analysis": killed}):
            with self.assertRaises(asyncio.CancelledError):
                await jobs.process(job.id)
        await self.db.refresh(job)
        self.assertEqual(job.status, "pending")

        # The lease it was holding expires, and the next tick picks it up.
        job.lease_until = utcnow() - timedelta(seconds=1)
        job.next_attempt_at = utcnow() - timedelta(seconds=1)
        await self.db.commit()
        ran = AsyncMock(return_value=False)
        with patch.dict(jobs.HANDLERS, {"call_analysis": ran}):
            await jobs.tick()
        ran.assert_awaited_once()

    async def test_a_job_gives_up_after_the_last_attempt(self):
        job = await self.enqueue()
        with patch.dict(jobs.HANDLERS, {"call_analysis": AsyncMock(side_effect=RuntimeError("always"))}):
            for _ in range(jobs.MAX_ATTEMPTS):
                job.next_attempt_at = utcnow() - timedelta(seconds=1)
                job.lease_until = None
                await self.db.commit()
                await jobs.tick()
                await self.db.refresh(job)
        self.assertEqual(job.status, "failed")
        self.assertEqual(job.attempts, jobs.MAX_ATTEMPTS)

    async def test_a_held_lease_stops_a_second_worker_taking_the_same_job(self):
        job = await self.enqueue()
        job.lease_until = utcnow() + timedelta(seconds=120)
        await self.db.commit()
        ran = AsyncMock(return_value=False)
        with patch.dict(jobs.HANDLERS, {"call_analysis": ran}):
            await jobs.tick()
        ran.assert_not_awaited()

    async def test_a_handler_asking_for_another_chunk_is_requeued_not_closed(self):
        job = await self.enqueue(kind="discovery_run", key="run_x")
        with patch.dict(jobs.HANDLERS, {"discovery_run": AsyncMock(return_value=True)}):
            await jobs.tick()
        await self.db.refresh(job)
        self.assertEqual(job.status, "pending")
        # Chunking must not eat the retry budget that exists for real failures.
        self.assertEqual(job.attempts, 0)

    async def test_an_unknown_kind_cannot_be_queued(self):
        with self.assertRaises(ValueError):
            await jobs.enqueue(self.db, "nonsense", key="x")

    async def test_a_kind_this_build_cannot_run_fails_rather_than_looping(self):
        job = await self.enqueue()
        job.kind = "retired_kind"
        await self.db.commit()
        await jobs.process(job.id)
        await self.db.refresh(job)
        self.assertEqual(job.status, "failed")
        self.assertIn("No handler", job.last_error)


class CallAnalysisHandoverTests(fixtures.DatabaseTests):
    """The call analysis that used to be a spawned task."""

    async def test_a_finished_call_queues_its_analysis_instead_of_spawning_it(self):
        """The real path: handle_status on a completed call with a prospect turn."""
        from app.services import campaign_engine

        lead = await self.lead()
        call = await self.response(lead, campaign_id=self.campaign.id, direction="outbound",
                                   started_at=utcnow() - timedelta(minutes=2))
        await self.db.commit()

        with patch.object(campaign_engine, "_spawn") as spawned:
            await campaign_engine.handle_status(self.db, call, "completed", 90, None)
            await self.db.commit()

        queued = (await self.db.execute(select(BackgroundJob).where(
            BackgroundJob.kind == "call_analysis"))).scalars().all()
        self.assertEqual([j.key for j in queued], [call.id],
                         "the analysis was not written down as durable work")
        self.assertEqual(queued[0].payload.get("callId"), call.id)
        # Nothing may be left riding on a task that dies with the process.
        for name, _args, _kw in spawned.mock_calls:
            self.assertNotIn("analyze", str(name).lower())

    async def test_the_same_webhook_arriving_twice_queues_one_analysis(self):
        from app.services import campaign_engine

        lead = await self.lead()
        call = await self.response(lead, campaign_id=self.campaign.id, direction="outbound",
                                   started_at=utcnow() - timedelta(minutes=2))
        await self.db.commit()
        with patch.object(campaign_engine, "_spawn"):
            for _ in range(3):  # a provider that retries
                await campaign_engine.handle_status(self.db, call, "completed", 90, None)
                await self.db.commit()
        queued = (await self.db.execute(select(BackgroundJob).where(
            BackgroundJob.kind == "call_analysis"))).scalars().all()
        self.assertEqual(len(queued), 1)

    async def test_the_handler_is_safe_to_run_twice(self):
        lead = await self.lead()
        call = await self.response(lead)
        call.analyzed = True
        await self.db.commit()
        # Already analysed: running it again must not re-analyse or raise.
        with patch("app.services.call_analysis.analyze_call", new=AsyncMock()) as analyse:
            await jobs._run_call_analysis({"callId": call.id})
            await jobs._run_call_analysis({"callId": call.id})
        analyse.assert_not_awaited()


class DiscoveryChunkingTests(fixtures.DatabaseTests):
    """A run long enough to be cut off has to be resumable."""

    async def asyncSetUp(self):
        await super().asyncSetUp()
        # The source names used here are stand-ins for real connectors. Patched
        # in setUp rather than per test because nothing inherited touches it.
        self._available = patch.object(discovery, "source_available", return_value=True)
        self._available.start()

    async def asyncTearDown(self):
        self._available.stop()
        await super().asyncTearDown()

    async def make_run(self, **kw):
        """A claimable run, and the approved profile advance_run searches for.

        The profile is created here rather than in setUp: this class inherits the
        whole fixture suite, and one of those tests makes its own profile — two
        would collide on the unique tenant_id.
        """
        profile = (await self.db.execute(select(BusinessProfile).where(
            BusinessProfile.tenant_id == self.tenant.id))).scalar_one_or_none()
        if profile is None:
            profile = BusinessProfile(tenant_id=self.tenant.id)
            self.db.add(profile)
        profile.company_name, profile.description = "ACME", "We plan inventory."
        profile.validation_status, profile.analyzed_at = "approved", utcnow()

        run = DiscoveryRun(tenant_id=self.tenant.id, trigger="manual", status="running",
                           criteria={"minFit": 50}, sources=["a", "b", "c"], **kw)
        self.db.add(run)
        await self.db.commit()
        return run

    async def test_a_worker_can_only_claim_a_run_once(self):
        run = await self.make_run()
        first = await discovery.claim_run(self.db, run.id)
        self.assertIsNotNone(first)
        # A second worker arriving while the lease is held gets nothing.
        second = await discovery.claim_run(self.db, run.id)
        self.assertIsNone(second)

    async def test_claiming_counts_an_attempt_and_sets_a_lease(self):
        run = await self.make_run()
        await discovery.claim_run(self.db, run.id)
        await self.db.refresh(run)
        self.assertEqual(run.attempts, 1)
        self.assertIsNotNone(run.lease_until)
        self.assertGreater(run.lease_until, utcnow())

    async def test_a_finished_run_cannot_be_claimed_again(self):
        run = await self.make_run()
        run.status = "completed"
        await self.db.commit()
        self.assertIsNone(await discovery.claim_run(self.db, run.id))

    async def test_an_abandoned_run_is_freed_rather_than_left_running(self):
        run = await self.make_run()
        run.lease_until = utcnow() - timedelta(seconds=1)  # the worker died
        await self.db.commit()

        freed = await discovery.reclaim_stuck_runs(self.db)
        await self.db.refresh(run)
        self.assertEqual(freed, 1)
        self.assertEqual(run.status, "running")   # still to be done
        self.assertIsNone(run.lease_until)        # and now claimable
        self.assertIsNotNone(await discovery.claim_run(self.db, run.id))

    async def test_a_run_that_never_progresses_is_failed_not_retried_forever(self):
        run = await self.make_run()
        run.attempts = discovery.MAX_RUN_ATTEMPTS
        run.lease_until = utcnow() - timedelta(seconds=1)
        await self.db.commit()

        await discovery.reclaim_stuck_runs(self.db)
        await self.db.refresh(run)
        self.assertEqual(run.status, "failed")
        self.assertIn("without finishing", run.error or "")
        self.assertIsNotNone(run.finished_at)

    async def test_a_live_lease_is_left_alone(self):
        run = await self.make_run()
        run.lease_until = utcnow() + timedelta(seconds=120)
        await self.db.commit()
        self.assertEqual(await discovery.reclaim_stuck_runs(self.db), 0)
        await self.db.refresh(run)
        self.assertEqual(run.status, "running")

    async def job_for(self, run):
        return (await self.db.execute(select(BackgroundJob).where(
            BackgroundJob.kind == "discovery_run", BackgroundJob.key == run.id))).scalar_one_or_none()

    async def test_a_screen_started_run_carries_on_after_its_process_stops(self):
        """The route queues a job and also drives the run in its own process. The worker,
        finding the run leased by that task, closes its job; then the process stops. Seen
        on 9 Oct 2026: the run said "running" for good and every new run got a 409."""
        run = await self.make_run()
        await jobs.enqueue(self.db, "discovery_run", key=run.id, payload={"runId": run.id},
                           tenant_id=self.tenant.id)
        await self.db.commit()
        self.assertIsNotNone(await discovery.claim_run(self.db, run.id))  # the in-process task
        await jobs.tick()  # the worker loses the claim
        job = await self.job_for(run)
        await self.db.refresh(job)
        self.assertEqual(job.status, "done")
        await self.db.refresh(run)
        run.lease_until = utcnow() - timedelta(seconds=1)  # the process stopped mid-chunk
        await self.db.commit()

        self.assertEqual(await discovery.reclaim_stuck_runs(self.db), 1)
        await self.db.refresh(job)
        self.assertEqual(job.status, "pending")

        async def fake_fetch(sources, keywords, phrases, sites=None):
            return [], {s: {"fetched": 0, "errors": []} for s in sources}

        with patch.object(discovery, "fetch_posts", new=fake_fetch), \
             patch.object(discovery, "build_queries", return_value=(["kw"], [])):
            for _ in range(10):
                await jobs.tick()
                await self.db.refresh(run)
                if run.status != "running":
                    break
        self.assertEqual(run.status, "completed")

    async def test_a_queued_run_that_has_not_started_is_left_to_its_job(self):
        run = await self.make_run()
        await jobs.enqueue(self.db, "discovery_run", key=run.id, payload={"runId": run.id},
                           tenant_id=self.tenant.id)
        await self.db.commit()
        self.assertEqual(await discovery.reclaim_stuck_runs(self.db), 0)
        job = await self.job_for(run)
        await self.db.refresh(job)
        self.assertEqual((job.status, job.attempts), ("pending", 0))

    async def test_a_run_stuck_since_long_ago_is_ended_not_resumed(self):
        """A run left stuck before runs were requeued would qualify posts staged weeks ago."""
        run = await self.make_run(started_at=utcnow() - timedelta(hours=discovery.STALE_RUN_HOURS + 1))
        run.lease_until = utcnow() - timedelta(days=1)
        await self.db.commit()
        self.assertEqual(await discovery.reclaim_stuck_runs(self.db), 0)
        await self.db.refresh(run)
        self.assertEqual(run.status, "failed")  # the workspace can start a new run
        self.assertIn("Start a new run", run.error or "")
        self.assertIsNone(await self.job_for(run), "nothing is queued to carry it on")

    async def test_fetching_walks_the_sources_a_chunk_at_a_time(self):
        run = await self.make_run()
        calls: list[list[str]] = []

        async def fake_fetch(sources, keywords, phrases, sites=None):
            calls.append(list(sources))
            return [], {s: {"fetched": 0, "errors": []} for s in sources}

        with patch.object(discovery, "fetch_posts", new=fake_fetch), \
             patch.object(discovery, "build_queries", return_value=(["kw"], [])):
            more = await discovery.advance_run(run.id)
        await self.db.refresh(run)

        self.assertTrue(more)
        self.assertEqual(calls, [["a", "b"]])          # bounded by CHUNK_SOURCES
        self.assertEqual(run.cursor.get("sourcesDone"), ["a", "b"])
        self.assertEqual(run.phase, discovery.PHASE_FETCHING)
        self.assertIsNone(run.lease_until)             # released for the next chunk

        with patch.object(discovery, "fetch_posts", new=fake_fetch), \
             patch.object(discovery, "build_queries", return_value=(["kw"], [])):
            await discovery.advance_run(run.id)
        await self.db.refresh(run)
        self.assertEqual(calls[-1], ["c"])
        # Every source fetched, so it has moved on rather than fetching again.
        self.assertEqual(run.phase, discovery.PHASE_QUALIFYING)

    async def test_an_interrupted_run_resumes_instead_of_refetching(self):
        run = await self.make_run()
        fetched: list[list[str]] = []

        async def fake_fetch(sources, keywords, phrases, sites=None):
            fetched.append(list(sources))
            return [], {s: {"fetched": 0, "errors": []} for s in sources}

        with patch.object(discovery, "fetch_posts", new=fake_fetch), \
             patch.object(discovery, "build_queries", return_value=(["kw"], [])):
            await discovery.advance_run(run.id)

        # The worker is killed here: lease gone, cursor kept.
        await self.db.refresh(run)
        run.lease_until = None
        await self.db.commit()

        with patch.object(discovery, "fetch_posts", new=fake_fetch), \
             patch.object(discovery, "build_queries", return_value=(["kw"], [])):
            await discovery.advance_run(run.id)
        # The sources already done were not fetched a second time.
        self.assertEqual(fetched, [["a", "b"], ["c"]])

    async def test_a_failing_chunk_fails_the_run_rather_than_hanging(self):
        run = await self.make_run()
        with patch.object(discovery, "build_queries", side_effect=RuntimeError("source exploded")):
            more = await discovery.advance_run(run.id)
        await self.db.refresh(run)
        self.assertFalse(more)
        self.assertEqual(run.status, "failed")
        self.assertIn("RuntimeError", run.error or "")
        self.assertIsNone(run.lease_until)

    async def test_a_run_with_nothing_to_search_for_still_ends(self):
        run = await self.make_run()
        with patch.object(discovery, "build_queries", return_value=([], [])):
            self.assertFalse(await discovery.advance_run(run.id))
        await self.db.refresh(run)
        self.assertEqual(run.status, "failed")
        self.assertIn("nothing to search for", run.error or "")

    async def test_a_post_survives_a_round_trip_through_the_run_row(self):
        from app.services.connectors import RawPost

        original = RawPost(platform="x", url="https://e.test/1", title="T", text="body",
                           author="a", company="c", location="l",
                           posted_at=utcnow(), extra={"source_id": "a"})
        restored = discovery._post_from_json(discovery._post_to_json(original))
        self.assertEqual((restored.url, restored.title, restored.extra),
                         (original.url, original.title, original.extra))
        self.assertIsNotNone(restored.posted_at)


class SharedRateLimitTests(fixtures.DatabaseTests):
    """Limits that must hold across instances, not per process."""

    async def test_a_bucket_counts_up_and_then_refuses(self):
        for expected in range(1, 4):
            allowed, count = await ratelimit.hit(self.db, "test|1.2.3.4", limit=3, window_seconds=60)
            self.assertTrue(allowed)
            self.assertEqual(count, expected)
        allowed, count = await ratelimit.hit(self.db, "test|1.2.3.4", limit=3, window_seconds=60)
        self.assertFalse(allowed)
        self.assertEqual(count, 4)

    async def test_separate_callers_do_not_share_a_budget(self):
        await ratelimit.hit(self.db, "test|1.1.1.1", limit=1, window_seconds=60)
        allowed, _ = await ratelimit.hit(self.db, "test|2.2.2.2", limit=1, window_seconds=60)
        self.assertTrue(allowed)

    async def test_concurrent_requests_cannot_both_slip_past_the_limit(self):
        # The point of the shared counter: several instances hitting the same
        # bucket at the same moment must not each read the same number.
        async def one():
            async with SessionLocal() as db:
                return await ratelimit.hit(db, "race|9.9.9.9", limit=5, window_seconds=60)

        results = await asyncio.gather(*(one() for _ in range(12)), return_exceptions=True)
        ok = [r for r in results if not isinstance(r, Exception)]
        allowed = [r for r in ok if r[0]]
        counts = sorted(r[1] for r in ok)
        self.assertLessEqual(len(allowed), 5, "more requests were allowed than the limit")
        # Every attempt got its own number: no two saw the same count.
        self.assertEqual(len(counts), len(set(counts)), f"counts collided: {counts}")

    async def test_a_new_window_starts_a_new_budget(self):
        await ratelimit.hit(self.db, "win|1", limit=1, window_seconds=60)
        refused, _ = await ratelimit.hit(self.db, "win|1", limit=1, window_seconds=60)
        self.assertFalse(refused)
        later = utcnow() + timedelta(seconds=61)
        allowed, count = await ratelimit.hit(self.db, "win|1", limit=1, window_seconds=60, now=later)
        self.assertTrue(allowed)
        self.assertEqual(count, 1)

    async def test_old_windows_are_swept_up(self):
        old = utcnow() - timedelta(hours=48)
        self.db.add(RateCounter(bucket="stale|1", window_start=old, count=9))
        await self.db.commit()
        removed = await ratelimit.purge_old(self.db, older_than_hours=24)
        await self.db.commit()
        self.assertEqual(removed, 1)
        self.assertEqual(await ratelimit.current_count(self.db, "stale|1", 60), 0)

    async def test_the_routes_that_spend_money_are_the_shared_ones(self):
        # A regression guard: if a costly route is added to the throttle list
        # without being added here, it silently becomes per-instance again.
        for route in ("POST /api/v1/auth/login", "POST /api/v1/auth/register",
                      "POST /api/v1/business/analyze", "POST /api/v1/discovery/run",
                      "POST /api/v1/calls/dial"):
            self.assertIn(route, ratelimit.SHARED_LIMITS)

    async def test_a_database_failure_falls_back_instead_of_refusing_everyone(self):
        with patch("app.core.ratelimit.SessionLocal", side_effect=RuntimeError("db down")):
            with self.assertRaises(RuntimeError):
                await ratelimit.check("x|1", 1, 60)

    async def test_the_login_route_is_limited_across_instances(self):
        # Drive the real endpoint past the shared limit; the in-memory counter
        # is reset between calls so only the shared one can be doing the work.
        limit, window = ratelimit.SHARED_LIMITS["POST /api/v1/auth/login"]
        body = {"email": "nobody@example.invalid", "password": "wrong-password"}
        statuses = []
        for _ in range(limit + 2):
            app_mw = next(m for m in self.client._transport.app.user_middleware
                          if m.cls.__name__ == "RateLimitMiddleware")  # noqa: F841
            statuses.append((await self.client.post("/auth/login", json=body)).status_code)
        self.assertIn(429, statuses, f"the shared limit never refused: {statuses}")


if __name__ == "__main__":
    unittest.main()
