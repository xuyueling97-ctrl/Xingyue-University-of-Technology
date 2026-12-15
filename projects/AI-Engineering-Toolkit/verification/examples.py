"""Offline examples. No client, agent, subprocess, network or live PID is used."""
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from modules.audit import EventLog, register_evidence, verify_evidence, summarize
from modules.budget import Budget
from modules.call_guard import CallGuard, Policy
from modules.environment import verify_process_identity, decode_text
from modules.lifecycle import Lifecycle
from modules.preflight import preflight


class Examples(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.sample = self.root / "example.txt"
        self.sample.write_text("sample", encoding="utf8")

    def test_external_tool_discovery(self):
        calls = []
        guard = CallGuard("discovery")
        def inspect():
            calls.append(1)
            return decode_text(self.sample.read_bytes())
        first = guard.run("inspect", {}, inspect)
        self.assertTrue(first["ok"])
        self.assertTrue(first["value"]["ok"])
        for _ in range(3):
            self.assertTrue(guard.run("inspect", {}, inspect)["executed"])
        self.assertFalse(guard.run("inspect", {}, inspect)["executed"])
        self.assertEqual(len(calls), 4)

    def test_local_app_lifecycle(self):
        ticks = 134000000000000001
        snapshot = lambda _: dict(ok=True, pid=12, create_time_100ns=ticks, exe_path="demo.exe")
        budget = Budget("identity", limits={"tokens": 2})
        with budget.lease("owner", {"tokens": 1}) as lease:
            self.assertTrue(lease.ok)
            self.assertFalse(verify_process_identity(12, ticks+1, query=snapshot)["matched"])
            budget.settle(lease.lease_id, {"tokens": 1})

    def test_multi_agent_development(self):
        budget = Budget("dispatch", limits={"tokens": 2})
        guard = CallGuard("dispatch", policy=Policy(consecutive=1))
        with budget.lease("worker", {"tokens": 1}) as lease:
            self.assertTrue(lease.ok)
            self.assertEqual(guard.run("fixture", {}, lambda: 7)["value"], 7)
            self.assertFalse(guard.run("fixture", {}, lambda: 8)["executed"])
            budget.settle(lease.lease_id, {"tokens": 1})

    def test_project_handoff(self):
        task = dict(task_id="T", objective="read", baseline="1",
                    inputs=[{"path": "example.txt"}], outputs=["result.txt"],
                    permissions={}, constraints=[], dependencies=[], budget={},
                    acceptance=["compare"], recovery=["reload"])
        self.assertTrue(preflight({"schema_version":"1.0", "tasks":[task]}, root=self.root)["ok"])
        path = self.root / "state.json"
        life = Lifecycle.create(path, "T", "1", {"read": True})
        life.transition("RUNNING")
        life.checkpoint(phase="fixture")
        self.assertEqual(Lifecycle.load(path, "T", "1").handoff(), life.handoff())

    def test_release_readiness(self):
        record = register_evidence("E", self.sample, source_grade="synthetic", source="example")
        self.assertEqual(verify_evidence(record)["status"], "PASS")
        self.sample.write_text("changed", encoding="utf8")
        self.assertNotEqual(verify_evidence(record)["status"], "PASS")

    def test_safe_data_management(self):
        copy = self.root / "copy.txt"
        copy.write_bytes(self.sample.read_bytes())
        evidence = register_evidence("E", self.sample, source_grade="synthetic", source="example")
        copy.write_text("changed", encoding="utf8")
        self.assertEqual(verify_evidence(evidence)["status"], "PASS")

    def test_software_acceptance(self):
        log = EventLog(self.root / "events.jsonl")
        log.emit("sample", "manual step", "SKIP")
        counts = summarize(log.events)["counts"]
        self.assertEqual((counts["SKIP"], counts["PASS"]), (1, 0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
