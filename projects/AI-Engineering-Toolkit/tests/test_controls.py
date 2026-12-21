from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import patch

from modules.budget import Budget
from modules.call_guard import CallGuard, Policy, fingerprint, inspect_log
from modules.lifecycle import CheckpointError, Lifecycle


class Clock:
    now = 100.0

    def __call__(self):
        return self.now

    def advance(self, amount):
        self.now += amount


class CallTests(unittest.TestCase):
    def test_normalized_fingerprint_one_revision_and_page_each(self):
        left, right = {"x": 1, "y": [0, 2]}, {"y": [0, 2], "x": 1}
        self.assertEqual(fingerprint("read", left), fingerprint("read", right))
        self.assertNotEqual(fingerprint("read", left), fingerprint("read", right, target="B"))
        guard = CallGuard("task", Policy(consecutive=1))
        self.assertTrue(guard.run("read", {"page": 1}, lambda: "one", revision="v1")["ok"])
        self.assertTrue(guard.run("read", {"page": 2}, lambda: "two", revision="v1")["ok"])
        self.assertTrue(guard.run("read", {"page": 1}, lambda: "new", revision="v2")["ok"])

    def test_policy_window_open_and_recovery(self):
        clock = Clock()
        guard = CallGuard("task", Policy(consecutive=9, window_limit=2, cooldown_seconds=5), clock=clock)
        for part in ("a", "b", "a", "b"):
            self.assertTrue(guard.run("read", {"part": part}, lambda: None)["ok"])
        self.assertEqual(guard.run("read", {"part": "a"}, self.fail)["reason"], "repetition_limit")
        self.assertEqual(guard.run("read", {"part": "a"}, self.fail)["reason"], "circuit_open")
        clock.advance(5)
        self.assertTrue(guard.run("read", {"part": "a"}, lambda: None)["ok"])
        guard.stop()
        self.assertEqual(guard.run("read", {"part": "b"}, self.fail)["reason"], "manual_stop")

    def test_allowlisted_polling_has_minimum_interval(self):
        clock = Clock()
        guard = CallGuard("task", Policy(consecutive=1, window_limit=1), clock=clock, poll_tools={"status"})
        self.assertEqual(guard.run("read", {}, self.fail, poll=True)["reason"], "poll_not_configured")
        for index in range(5):
            response = guard.run("status", {}, lambda: index, poll=True)
            self.assertEqual(response["value"], index)
            self.assertEqual(guard.run("status", {}, self.fail, poll=True)["reason"], "poll_too_soon")
            clock.advance(1)

    def test_transient_retry_has_basis_and_backoff(self):
        clock = Clock()
        guard = CallGuard("task", Policy(repeated_errors=2, cooldown_seconds=4), clock=clock,
                          classify=lambda error: "transient", retry_safe_tools={"call"})

        def busy():
            raise RuntimeError("HTTP 503")

        self.assertEqual(guard.run("call", {}, busy)["same_error_count"], 1)
        self.assertEqual(guard.run("call", {}, self.fail)["reason"], "retry_basis_required")
        self.assertEqual(guard.run("call", {}, self.fail, retry_reason="temporary busy")["reason"], "backoff")
        clock.advance(1)
        self.assertEqual(guard.run("call", {}, busy, retry_reason="temporary busy")["same_error_count"], 2)
        self.assertEqual(guard.run("call", {}, self.fail, retry_reason="temporary busy")["reason"], "circuit_open")
        clock.advance(4)
        self.assertTrue(guard.run("call", {}, lambda: "ready", retry_reason="cooldown elapsed")["ok"])

    def test_offline_repeat_observation(self):
        self.assertEqual(inspect_log([{"fingerprint": key} for key in ("a", "b", "a")]), {"a": 2})

    def test_retries_remain_bounded_after_cooldown(self):
        clock = Clock()
        guard = CallGuard("task", Policy(repeated_errors=1, retries=1, cooldown_seconds=4),
                          clock=clock, classify=lambda error: "transient", retry_safe_tools={"call"})

        def busy():
            raise RuntimeError("HTTP 503")

        self.assertTrue(guard.run("call", {}, busy)["executed"])
        clock.advance(4)
        self.assertTrue(guard.run("call", {}, busy, retry_reason="retry window")["executed"])
        clock.advance(10)
        self.assertEqual(guard.run("call", {}, self.fail, retry_reason="cooldown")["reason"], "retry_limit")


class BudgetTests(unittest.TestCase):
    def test_known_usage_agent_cap_closing_quota_and_duration(self):
        clock = Clock()
        budget = Budget("t", limits={"tokens": 10}, reserve={"tokens": 2},
                        agent_limits={"child": {"tokens": 4}}, duration=8,
                        closing_seconds=2, slots=2, clock=clock)
        self.assertEqual(budget.acquire("child", {"tokens": 5}).reason, "agent_tokens_exhausted")
        child = budget.acquire("child", {"tokens": 4})
        self.assertTrue(child.ok)
        self.assertEqual(budget.acquire("main", {"tokens": 5}).reason, "total_tokens_reserved_for_closing")
        main = budget.acquire("main", {"tokens": 4})
        self.assertTrue(main.ok)
        self.assertTrue(budget.settle(child.lease_id, {"tokens": 4})["ok"])
        self.assertTrue(budget.settle(main.lease_id, {"tokens": 4})["ok"])
        self.assertEqual(budget.snapshot()["agents"]["child"]["tokens"], "4")
        clock.advance(6)
        self.assertEqual(budget.acquire("main", {"tokens": 1}).reason, "time_reserved_for_closing")
        finish = budget.acquire("main", {"tokens": 2}, closing=True)
        budget.settle(finish.lease_id, {"tokens": 2})
        self.assertEqual(budget.acquire("main", {"tokens": 1}, closing=True).reason, "total_tokens_exhausted")
        clock.advance(2)
        self.assertEqual(budget.acquire("main", {"tokens": 0}, closing=True).reason, "time_exhausted")

    def test_unknown_estimate_and_missing_actual_are_blocking(self):
        budget = Budget("t", limits={"cost_usd": "0.20", "tokens": 5})
        self.assertEqual(budget.acquire("main", {"tokens": 1}).reason, "total_cost_usd_unknown")
        lease = budget.acquire("main", {"tokens": 1, "cost_usd": "0.10"})
        self.assertTrue(lease.ok)
        budget.settle(lease.lease_id, {"tokens": 1})
        self.assertEqual(budget.snapshot()["totals"]["cost_usd"], "UNKNOWN")
        self.assertEqual(budget.snapshot()["totals"]["tokens"], "1")
        self.assertEqual(budget.acquire("main", {"cost_usd": "0.02", "tokens": 1}).reason,
                         "total_cost_usd_unknown")

    def test_slot_race_recovery_and_downgrade(self):
        budget = Budget("t", limits={}, slots=2)
        barrier = Barrier(4)

        def take(index):
            barrier.wait(timeout=5)
            return budget.acquire(str(index), {})

        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(take, range(4)))
        active = [result.lease_id for result in results if result.ok]
        self.assertEqual(len(active), 2)
        budget.downgrade(1)
        self.assertFalse(budget.reclaim(active[0], confirmed_ended=False)["ok"])
        self.assertTrue(budget.reclaim(active[0], confirmed_ended=True)["ok"])
        self.assertEqual(budget.acquire("extra", {}).reason, "no_slot")
        self.assertTrue(budget.reclaim(active[1], confirmed_ended=True)["ok"])
        self.assertFalse(budget.reclaim(active[1], confirmed_ended=True)["ok"])
        with self.assertRaisesRegex(RuntimeError, "fixture"):
            with budget.lease("child", {}) as lease:
                self.assertTrue(lease.ok)
                raise RuntimeError("fixture")
        self.assertEqual(budget.snapshot()["active_slots"], 0)
        self.assertEqual(budget.snapshot()["agents"]["child"]["tokens"], "UNKNOWN")


class LifecycleTests(unittest.TestCase):
    def test_checkpoint_resume_corruption_and_stale_writer(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "check.json"
            life = Lifecycle.create(path, "任务", "1", {"ready": True, "pending": True})
            self.assertEqual(life.transition("COMPLETED")["reason"], "illegal_transition")
            self.assertTrue(life.transition("RUNNING")["ok"])
            self.assertTrue(life.record("ready", "PASS", evidence=["test-1"])["ok"])
            self.assertEqual(life.transition("COMPLETED")["reason"], "acceptance_incomplete")
            self.assertTrue(life.transition("INTERRUPTED", reason="fixture interruption")["ok"])
            stale = Lifecycle.load(path, "任务", "1")
            resumed = Lifecycle.load(path, "任务", "1")
            self.assertTrue(resumed.resume()["ok"])
            self.assertEqual(resumed.resume()["reason"], "already_in_state")
            self.assertEqual(resumed.handoff()["pending"], ["pending"])
            with self.assertRaisesRegex(CheckpointError, "stale"):
                stale.resume()
            with self.assertRaisesRegex(CheckpointError, "identity"):
                Lifecycle.load(path, "任务", "2")
            path.write_text('{"checkpoint": {}, "sha256":"wrong"}', encoding="utf-8")
            with self.assertRaisesRegex(CheckpointError, "integrity"):
                Lifecycle.load(path, "任务", "1")

    def test_failed_replace_keeps_previous_checkpoint(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "state.json"
            life = Lifecycle.create(path, "task", "1", {"test": True})
            with patch("modules.lifecycle.os.replace", side_effect=OSError("simulated")):
                with self.assertRaisesRegex(CheckpointError, "write_failed"):
                    life.transition("RUNNING")
            self.assertEqual(life.state, "NEW")
            self.assertEqual(Lifecycle.load(path, "task", "1").state, "NEW")
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_closing_allows_recording_and_preserves_optional_blockers(self):
        with TemporaryDirectory() as directory:
            life = Lifecycle.create(Path(directory) / "state", "task", "1", {"test": True, "extra": False})
            life.transition("RUNNING")
            life.record("extra", "BLOCKED", reason="resource not available")
            life.transition("CLOSING", reason="reserve")
            life.checkpoint(next_steps=["review"], phase="验收")
            self.assertFalse(life.record("test", "PASS")["ok"])
            self.assertTrue(life.record("test", "PASS", evidence=["e1"])["ok"])
            self.assertTrue(life.transition("COMPLETED")["ok"])
            self.assertEqual(life.handoff()["blocked"], ["extra"])
            self.assertIn("e1", life.render_handoff())
