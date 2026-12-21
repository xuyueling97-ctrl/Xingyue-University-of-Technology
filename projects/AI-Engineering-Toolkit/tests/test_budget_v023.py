from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import unittest

from modules.budget import Budget


class BudgetAuditTests(unittest.TestCase):
    def test_failed_acquire_rolls_back_before_contending_caller_gets_the_slot(self):
        starting = Barrier(2, timeout=5)
        failed = []

        def writer(_task, action, _status, **details):
            if action == "lease_acquired" and details["agent"] == "first":
                failed.append(details["lease_id"])
                starting.wait()
                raise OSError("synthetic audit outage")

        budget = Budget("T", limits={"tokens": 7}, agent_limits={"second": {"tokens": 7}}, emit=writer)

        def contender():
            starting.wait()
            return budget.acquire("second", {"tokens": 7})

        with ThreadPoolExecutor(max_workers=2) as workers:
            a = workers.submit(budget.acquire, "first", {"tokens": 7})
            b = workers.submit(contender)
            with self.assertRaisesRegex(OSError, "synthetic audit outage"):
                a.result(timeout=5)
            lease = b.result(timeout=5)
        self.assertTrue(lease.ok)
        self.assertNotEqual(lease.lease_id, failed[0])
        self.assertFalse(budget.settle(failed[0], {"tokens": 7})["ok"])
        self.assertTrue(budget.settle(lease.lease_id, {"tokens": 5})["ok"])
        self.assertEqual(budget.snapshot()["active_slots"], 0)
        self.assertEqual(budget.snapshot()["totals"]["tokens"], "5")

    def test_failed_acquire_also_rolls_back_on_interrupt(self):
        def writer(*_args, **_details):
            raise KeyboardInterrupt()

        budget = Budget("T", limits={}, emit=writer)
        with self.assertRaises(KeyboardInterrupt):
            budget.acquire("agent", {})
        self.assertEqual(budget.snapshot()["active_slots"], 0)
        budget.emit = None
        with budget.lease("agent", {}) as lease:
            self.assertTrue(lease.ok)
        self.assertEqual(budget.snapshot()["active_slots"], 0)

    def test_settlement_reports_audit_failure_without_double_charging(self):
        def writer(_task, action, _status, **_details):
            if action == "lease_released":
                raise OSError("synthetic settlement audit outage")

        budget = Budget("T", limits={"tokens": 7}, emit=writer)
        lease = budget.acquire("agent", {"tokens": 7})
        self.assertEqual(budget.settle(lease.lease_id, {"tokens": 6}),
                         {"ok": True, "reason": "released", "audit_status": "FAIL"})
        self.assertFalse(budget.settle(lease.lease_id, {"tokens": 6})["ok"])
        self.assertEqual(budget.snapshot()["totals"]["tokens"], "6")
        self.assertTrue(budget.acquire("agent", {"tokens": 1}).ok)
