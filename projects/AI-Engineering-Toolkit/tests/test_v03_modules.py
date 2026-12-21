"""V0.3 module additions: authorization, scoped call guard, time budget, lifecycle
stages, runtime survey, hash-chained log and manifests. Real subprocess checks of
the new CLI commands live in verification/l2_real_entry.py (L2 evidence)."""

from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from modules.audit import (EventLog, build_manifest, compare_manifests, verify_chain,
                           verify_manifest)
from modules.authorization import evaluate_authorization, record_digest
from modules.budget import Budget, evaluate_time_spec, time_status
from modules.call_guard import CallGuard, ScopePolicy, assess_call
from modules.environment import runtime_survey
from modules.lifecycle import Lifecycle


REPO = Path(__file__).resolve().parents[1]


def _authorization(root, **overrides):
    record = {
        "task_id": "T1", "taskbook_digest": "a" * 64, "authorization_ref": "AUTH-1",
        "effective_at": 1000, "deadline": 2000, "allowed_stages": ["K0", "K1"],
        "allowed_operations": ["read", "preflight"], "allowed_roots": [str(root)],
        "protected_objects": [str(root / "old")], "budget_limit": 1,
        "authorization_state": "ACTIVE",
    }
    record.update(overrides)
    record["authorization_digest"] = record_digest(record)
    return record


def _anchor(record, **overrides):
    anchor = {"authorization_digest": record["authorization_digest"], "task_id": "T1",
              "authorization_ref": "AUTH-1", "approval_sha256": "b" * 64,
              "approval_text_sha256": "b" * 64}
    anchor.update(overrides)
    return anchor


class AuthorizationTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.record = _authorization(self.root)
        self.anchor = _anchor(self.record)

    def test_fix01_concrete_operation(self):
        for now, path, expected in [(1999,"old/child","DENIED"), (2000,"out","DENIED"),
                                    (1999,"out","ALLOWED")]:
            actual = evaluate_authorization(self.record, self.anchor, now=now, stage="K0",
                                            operation="read", target=str(self.root / path))
            self.assertEqual(actual["status"], expected)
        self.assertEqual(evaluate_authorization(self.record, self.anchor, now=1500)["status"], "UNVERIFIED")

    def test_allowed_with_anchor_and_scope(self):
        result = evaluate_authorization(self.record, self.anchor, now=1500, stage="K0",
                                        operation="read", target=str(self.root / "out" / "a.txt"))
        self.assertEqual(result["status"], "ALLOWED")
        self.assertEqual(result["reasons"], [])
        self.assertTrue(result["anchor_checked"])

    def test_missing_anchor_is_unverified_never_allowed(self):
        result = evaluate_authorization(self.record, None, now=1500)
        self.assertEqual(result["status"], "UNVERIFIED")
        self.assertEqual(result["reasons"], ["anchor_unverified", "operation_context_missing"])

    def test_time_window_and_state(self):
        self.assertIn("not_effective", evaluate_authorization(self.record, self.anchor, now=999)["reasons"])
        self.assertIn("expired", evaluate_authorization(self.record, self.anchor, now=2001)["reasons"])
        revoked = _authorization(self.root, authorization_state="REVOKED")
        self.assertIn("state_not_active:REVOKED",
                      evaluate_authorization(revoked, self.anchor, now=1500)["reasons"])

    def test_revocation_and_tampering_are_denied(self):
        marker = {"authorization_digest": self.record["authorization_digest"], "reason": "withdrawn"}
        result = evaluate_authorization(self.record, self.anchor, now=1500, revocation=marker)
        self.assertEqual(result["status"], "DENIED")
        self.assertIn("revoked:withdrawn", result["reasons"])
        tampered = dict(self.record, budget_limit=999)
        result = evaluate_authorization(tampered, self.anchor, now=1500)
        self.assertIn("record_digest_mismatch", result["reasons"])
        self.assertIn("anchor_mismatch", result["reasons"])
        result = evaluate_authorization(self.record, _anchor(self.record, authorization_digest="c" * 64), now=1500)
        self.assertIn("anchor_mismatch", result["reasons"])

    def test_fix02_protected_ancestors(self):
        sealed = self.root / "old"
        sealed.mkdir()
        child = sealed / "sample"
        child.write_bytes(b"unchanged")
        for op in ("read", "list", "inspect", "delete", "move", "recursive_overwrite",
                   "read_then_delete", "unknown", None):
            record = _authorization(self.root, allowed_operations=[op or "read"])
            def check(path):
                return evaluate_authorization(record, _anchor(record), now=1500,
                                              stage="K0", operation=op, target=str(path))
            with self.subTest(operation=op):
                for path in (sealed, child):
                    self.assertIn("protected_object", check(path)["reasons"])
                result = check(self.root)
                if op in ("read", "list", "inspect"):
                    self.assertEqual(result["status"], "ALLOWED")
                else:
                    self.assertEqual(result["status"], "DENIED")
                    self.assertIn("protected_ancestor", result["reasons"])
                if op:
                    self.assertEqual(check(self.root / "old2")["status"], "ALLOWED")
        self.assertEqual(child.read_bytes(), b"unchanged")

    def test_fix02_tool_ancestor(self):
        from modules.call_guard import ScopePolicy, assess_call
        policy = ScopePolicy(allowed_tools=("fs.*",), allowed_paths=(str(self.root),),
                             denied_paths=(str(self.root / "old"),), allow_destructive=True)
        for directive in ({"recursive": True}, {"args": {"action": "move"}}):
            decision = assess_call("fs.list", {"path": str(self.root), **directive}, policy)
            self.assertEqual(decision["reasons"], ["protected_ancestor"])
        for tool, op, expected in [("fs.list","list","ALLOW"), ("fs.move","read","DENY"),
                                   ("fs.read","delete","DENY"), ("fs.custom","unknown","DENY")]:
            result = assess_call(tool, {"operation":op,"path":str(self.root)}, policy)
            self.assertEqual(result["decision"],expected)
            if expected == "DENY":
                self.assertIn("protected_ancestor", result["reasons"])

    def test_scope_and_protected_objects(self):
        self.assertIn("stage_out_of_scope",
                      evaluate_authorization(self.record, self.anchor, now=1500, stage="K7")["reasons"])
        self.assertIn("operation_out_of_scope",
                      evaluate_authorization(self.record, self.anchor, now=1500, operation="delete")["reasons"])
        outside = self.root.parent / "elsewhere.txt"
        self.assertIn("target_outside_allowed_roots", evaluate_authorization(
            self.record, self.anchor, now=1500, target=str(outside))["reasons"])
        self.assertIn("protected_object", evaluate_authorization(
            self.record, self.anchor, now=1500, target=str(self.root / "old"))["reasons"])

    def test_missing_and_invalid_fields(self):
        record = _authorization(self.root)
        del record["budget_limit"]
        result = evaluate_authorization(record, self.anchor, now=1500)
        self.assertEqual(result["status"], "DENIED")
        self.assertIn("field_missing:budget_limit", result["reasons"])
        empty = _authorization(self.root, allowed_operations=[])
        self.assertIn("config_empty:allowed_operations",
                      evaluate_authorization(empty, self.anchor, now=1500)["reasons"])


class ScopeGuardTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.policy = ScopePolicy(allowed_tools=("read", "write_file"), allowed_paths=(str(self.root),),
                                  denied_paths=(str(self.root / "sealed"),))

    def test_allow_and_path_denials(self):
        self.assertEqual(assess_call("read", {"path": str(self.root / "a.txt")}, self.policy)["decision"], "ALLOW")
        outside = self.root.parent / "outside.txt"
        self.assertEqual(assess_call("read", {"path": str(outside)}, self.policy)["reasons"], ["path_outside_scope"])
        self.assertEqual(assess_call("read", {"path": str(self.root / "sealed" / "x")}, self.policy)["reasons"],
                         ["path_denied"])
        self.assertEqual(assess_call("shell", {}, self.policy)["reasons"], ["tool_out_of_scope"])

    def test_unknown_when_boundary_not_declared(self):
        open_policy = ScopePolicy(allowed_paths=(str(self.root),))
        result = assess_call("read", {}, open_policy)
        self.assertEqual(result["decision"], "UNKNOWN")
        self.assertIn("tool_scope_unverified", result["reasons"])
        result = assess_call("read", {"path": str(self.root / "a.txt")}, ScopePolicy(allowed_tools=("read",)))
        self.assertEqual(result["decision"], "UNKNOWN")
        self.assertIn("path_scope_unverified", result["reasons"])

    def test_destructive_tool_requires_explicit_permission(self):
        listed = ScopePolicy(allowed_tools=("delete_file",), allowed_paths=(str(self.root),))
        result = assess_call("delete_file", {"path": str(self.root / "a.txt")}, listed)
        self.assertEqual(result["decision"], "DENY")
        self.assertIn("risky_call_not_authorized", result["reasons"])
        allowed = ScopePolicy(allowed_tools=("delete_file",), allowed_paths=(str(self.root),),
                              allow_destructive=True)
        self.assertEqual(assess_call("delete_file", {"path": str(self.root / "a.txt")}, allowed)["decision"],
                         "ALLOW")

    def test_guard_blocks_before_invoking_and_reports_scope(self):
        calls = []
        guard = CallGuard("T", scope=self.policy)
        denied = guard.run("read", {"path": str(self.root.parent / "elsewhere")}, lambda: calls.append(1))
        self.assertFalse(denied["ok"])
        self.assertFalse(denied["executed"])
        self.assertTrue(denied["reason"].startswith("scope_deny:"))
        self.assertEqual(calls, [])
        allowed = guard.run("read", {"path": str(self.root / "a.txt")}, lambda: "content")
        self.assertTrue(allowed["ok"])
        self.assertEqual(allowed["value"], "content")


class TimeBudgetTests(unittest.TestCase):
    def test_time_status_states(self):
        self.assertEqual(time_status(duration=60, closing_seconds=10, elapsed=10)["state"], "WITHIN")
        self.assertEqual(time_status(duration=60, closing_seconds=10, elapsed=55)["state"], "CLOSING")
        self.assertEqual(time_status(duration=60, closing_seconds=10, elapsed=60)["state"], "EXHAUSTED")
        self.assertEqual(time_status(duration=60, closing_seconds=10, elapsed=5, deadline_epoch=1000,
                                     now_epoch=1001)["state"], "DEADLINE_PASSED")
        self.assertEqual(time_status(duration=60, deadline_epoch=1000)["state"], "UNKNOWN")
        self.assertEqual(time_status(duration=60, closing_seconds=10, elapsed=55)["remaining_seconds"], 5)

    def test_budget_reports_deadline_and_stop(self):
        now = [0.0]
        wall = [1000.0]
        budget = Budget("T", limits={"tokens": 10}, duration=100, closing_seconds=10,
                        clock=lambda: now[0], wall_clock=lambda: wall[0], deadline_epoch=5000)
        self.assertEqual(budget.time_report()["state"], "WITHIN")
        self.assertFalse(budget.should_stop())
        now[0] = 95
        self.assertEqual(budget.time_report()["state"], "CLOSING")
        now[0] = 100
        self.assertEqual(budget.time_report()["state"], "EXHAUSTED")
        self.assertTrue(budget.should_stop())
        now[0] = 0
        wall[0] = 5001
        self.assertEqual(budget.time_report()["state"], "DEADLINE_PASSED")
        self.assertEqual(budget.snapshot()["deadline_epoch"], 5000)

    def test_time_spec_document(self):
        report = evaluate_time_spec({"task_id": "T", "duration_seconds": 60, "closing_seconds": 10,
                                     "elapsed_seconds": 55}, now_epoch=0)
        self.assertEqual(report["state"], "CLOSING")
        self.assertTrue(report["can_continue"])
        expired = evaluate_time_spec({"task_id": "T", "deadline_epoch": 100}, now_epoch=101)
        self.assertEqual(expired["state"], "DEADLINE_PASSED")
        self.assertFalse(expired["can_continue"])
        with self.assertRaises(ValueError):
            evaluate_time_spec({"task_id": "T", "duration_seconds": 60, "closing_seconds": 70})
        with self.assertRaises(ValueError):
            evaluate_time_spec({"duration_seconds": 60})


class LifecycleStageTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "checkpoint.json"

    def test_authorization_gate_and_stage_axes(self):
        life = Lifecycle.create(self.path, "task", "1", {"work": True})
        self.assertTrue(life.transition("PENDING_AUTHORIZATION")["ok"])
        self.assertEqual(life.status_summary()["work_complete"], False)
        self.assertTrue(life.authorize(reason="J01")["ok"])
        self.assertTrue(life.record("work", "PASS", evidence=["E1"])["ok"])
        self.assertTrue(life.transition("COMPLETED")["ok"])
        summary = life.status_summary()
        self.assertTrue(summary["work_complete"])
        self.assertFalse(summary["acceptance_passed"])
        self.assertFalse(summary["effective"])
        self.assertTrue(life.freeze()["ok"])
        self.assertEqual(life.accept(reason="")["reason"], "transition_reason_required")
        self.assertTrue(life.accept(reason="independent acceptance RV-01")["ok"])
        self.assertTrue(life.make_effective(reason="principal approval")["ok"])
        self.assertTrue(life.transition("CLOSED", reason="archived")["ok"])
        reloaded = Lifecycle.load(self.path, "task", "1")
        summary = reloaded.status_summary()
        self.assertTrue(summary["acceptance_passed"])
        self.assertTrue(summary["effective"])
        self.assertEqual(reloaded.handoff()["status_summary"]["state"], "CLOSED")

    def test_invalid_stage_moves_are_refused(self):
        life = Lifecycle.create(self.path, "task", "1", {"work": True})
        self.assertEqual(life.accept(reason="x")["reason"], "not_frozen")
        self.assertEqual(life.make_effective(reason="x")["reason"], "not_accepted")
        self.assertTrue(life.transition("RUNNING")["ok"])
        self.assertTrue(life.transition("FAILED", reason="fixture")["ok"])
        self.assertTrue(life.transition("CLOSED", reason="archived")["ok"])
        self.assertTrue(life.status_summary()["work_complete"] is False)


class RuntimeSurveyTests(unittest.TestCase):
    def test_survey_passes_and_reports_anomalies(self):
        ok = runtime_survey(python_min=(3, 0))
        self.assertEqual(ok["status"], "PASS")
        self.assertTrue(ok["write_access"]["writable"])
        self.assertIn("system", ok["os"])
        old = runtime_survey(python_min=(99, 0))
        self.assertEqual(old["status"], "WARN")
        self.assertIn("python_below_minimum", old["anomalies"])
        missing = runtime_survey(probe_tools=["definitely-not-a-real-tool-aet"])
        self.assertIn("tool_missing:definitely-not-a-real-tool-aet", missing["anomalies"])
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        blocker = Path(directory.name) / "file"
        blocker.write_text("x", encoding="utf-8")
        unwritable = runtime_survey(write_probe_dir=blocker / "sub")
        self.assertFalse(unwritable["write_access"]["writable"])
        self.assertIn("probe_dir_not_writable", unwritable["anomalies"])


class AuditChainAndManifestTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def test_chained_log_detects_local_tampering(self):
        log_path = self.root / "audit.jsonl"
        log = EventLog(log_path, chained=True)
        log.emit("T", "start", "PASS", n=1)
        log.emit("T", "done", "PASS", n=2)
        self.assertEqual(verify_chain(log_path)["status"], "PASS")
        reopened = EventLog(log_path, chained=True)
        third = reopened.emit("T", "after", "PASS")
        self.assertEqual(third["seq"], 2)
        self.assertEqual(verify_chain(log_path)["count"], 3)
        lines = log_path.read_text(encoding="utf-8").splitlines()
        first = json.loads(lines[0])
        first["status"] = "FAIL"
        lines[0] = json.dumps(first, ensure_ascii=False)
        log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        verdict = verify_chain(log_path)
        self.assertEqual(verdict["status"], "FAIL")
        self.assertIn("entry_hash_mismatch", verdict["reason"])
        with self.assertRaises(ValueError):
            EventLog(log_path, chained=True)
        self.assertEqual(verify_chain([])["status"], "UNVERIFIED")

    def test_manifest_protects_baseline(self):
        (self.root / "keep.txt").write_text("original", encoding="utf-8")
        (self.root / "sub").mkdir()
        (self.root / "sub" / "b.txt").write_text("b", encoding="utf-8")
        manifest = build_manifest(self.root)
        self.assertEqual(manifest["file_count"], 2)
        self.assertEqual(verify_manifest(manifest)["status"], "PASS")
        (self.root / "keep.txt").write_text("changed", encoding="utf-8")
        verdict = verify_manifest(manifest)
        self.assertEqual(verdict["status"], "FAIL")
        self.assertEqual(verdict["changed"], ["keep.txt"])
        (self.root / "extra.txt").write_text("x", encoding="utf-8")
        after = build_manifest(self.root)
        diff = compare_manifests(manifest, after)
        self.assertEqual(diff["added"], ["extra.txt"])
        self.assertEqual(diff["changed"], ["keep.txt"])
        self.assertEqual(verify_manifest(manifest, detect_extra=True)["extra"], ["extra.txt"])


class NewCliTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def _run(self, *args):
        return subprocess.run([sys.executable, "-B", "-m", "modules", *args], cwd=REPO,
                              capture_output=True, encoding="utf-8", timeout=20)

    def test_authorization_cli_exit_codes(self):
        record = _authorization(self.root)
        path = self.root / "record.json"
        path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
        unverified = self._run("authorization", str(path), "--now", "1500")
        self.assertEqual(unverified.returncode, 3, unverified.stderr)
        self.assertEqual(json.loads(unverified.stdout)["status"], "UNVERIFIED")
        anchor_path = self.root / "anchor.json"
        anchor_path.write_text(json.dumps(_anchor(record)), encoding="utf-8")
        allowed = self._run("authorization", str(path), "--anchor", str(anchor_path), "--now", "1500",
                            "--operation", "read", "--stage", "K0", "--target", str(self.root / "out"))
        self.assertEqual(allowed.returncode, 0, allowed.stdout + allowed.stderr)
        expired = self._run("authorization", str(path), "--anchor", str(anchor_path), "--now", "3000")
        self.assertEqual(expired.returncode, 1)
        self.assertEqual(json.loads(expired.stdout)["status"], "DENIED")

    def test_environment_and_budget_cli(self):
        env = self._run("environment", "--python-min", "3.0")
        self.assertEqual(env.returncode, 0, env.stderr)
        self.assertEqual(json.loads(env.stdout)["status"], "PASS")
        spec = self.root / "budget.json"
        spec.write_text(json.dumps({"task_id": "T", "duration_seconds": 60, "closing_seconds": 10,
                                    "elapsed_seconds": 55}), encoding="utf-8")
        within = self._run("budget", str(spec), "--now-epoch", "0")
        self.assertEqual(within.returncode, 0, within.stderr)
        self.assertEqual(json.loads(within.stdout)["state"], "CLOSING")
        spec.write_text(json.dumps({"task_id": "T", "duration_seconds": 60, "closing_seconds": 10,
                                    "elapsed_seconds": 61}), encoding="utf-8")
        exhausted = self._run("budget", str(spec), "--now-epoch", "0")
        self.assertEqual(exhausted.returncode, 1)
        self.assertEqual(json.loads(exhausted.stdout)["state"], "EXHAUSTED")





class Fix01Tests(unittest.TestCase):
    def test_deadline_lease(self):
        from modules.budget import Budget, evaluate_time_spec
        for now in (1, 99, 100, 101):
            b = Budget("t", limits={"tokens": 2}, deadline_epoch=100, wall_clock=lambda: now)
            self.assertEqual(b.acquire("a", {"tokens": 1}).ok, now < 100)
            self.assertEqual(b.should_stop(), now >= 100)
        with self.assertRaises(ValueError):
            evaluate_time_spec({"task_id": "t", "deadline_epoch": None})

    def test_scope_fix01(self):
        from modules.call_guard import ScopePolicy, assess_call, CallGuard
        p = ScopePolicy(allowed_tools=("fs.*",), denied_tools=("fs.secret*",), allowed_paths=(str(Path.cwd()),))
        for tool, op, expected in [("fs.read","read","ALLOW"), ("fs.secret2","read","DENY"),
                                   ("fs.write","delete","DENY"), ("other","read","DENY")]:
            self.assertEqual(assess_call(tool, {"operation":op, "path":"."}, p)["decision"],expected)
        r = CallGuard("t", scope=p).run("fs.read", {}, lambda: self.fail("escaped"), target="..")
        self.assertEqual(r["scope"]["decision"], "DENY")

    def test_reaccept(self):
        from modules.lifecycle import Lifecycle
        with TemporaryDirectory() as d:
            for n in range(4):
                path = Path(d) / str(n)
                life = Lifecycle.create(path, "t", "1", {"x":True}, authorize_reopen=lambda **kw: True)
                life.transition("PENDING_AUTHORIZATION")
                life.authorize()
                for cycle, step in enumerate((n, 3)):
                    self.assertTrue(life.record("x","PASS",evidence=["file"])["ok"])
                    self.assertTrue(life.transition("COMPLETED")["ok"])
                    if step >= 1: self.assertTrue(life.freeze()["ok"])
                    if step >= 2: self.assertTrue(life.accept(reason="review")["ok"])
                    if step >= 3: self.assertTrue(life.make_effective(reason="approval")["ok"])
                    if cycle: break
                    self.assertTrue(life.reopen("x",actor="owner",reason="change",evidence=["diff"])["ok"])
                    self.assertFalse(any(v for k,v in life.status_summary().items() if isinstance(v,bool)))
                    life = Lifecycle.load(path,"t","1")
                self.assertTrue(life.status_summary()["effective"])

    def test_audit_threads(self):
        from concurrent.futures import ThreadPoolExecutor
        from modules.audit import EventLog, verify_chain, redact
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        log = EventLog(Path(directory.name) / "log", chained=True)
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda i: log.emit("t","test","PASS",i=i), range(500)))
        self.assertEqual(len(log.events),500)
        self.assertEqual(verify_chain(log.events)["status"],"PASS")
        self.assertNotIn("sensitive-value",str(redact({"password":["sensitive-value"]})))

    def test_extra_and_probe(self):
        from modules.audit import build_manifest, verify_manifest
        from modules.environment import runtime_survey, classify_error
        with TemporaryDirectory() as d:
            missing = Path(d)/"new"
            runtime_survey(write_probe_dir=missing)
            self.assertFalse(missing.exists())
            (Path(d)/"file").write_bytes(b"x")
            m = build_manifest(d)
            missing.touch()
            self.assertEqual(verify_manifest(m)["status"],"PASS")
            self.assertEqual(verify_manifest(m,detect_extra=True)["status"],"FAIL")
            m["files"]["file"]["bytes"] = 9
            self.assertEqual(verify_manifest(m)["status"],"FAIL")
        self.assertEqual(classify_error("timeout",status_code=408)["category"],"transient")

    def test_audit_failure_after_save(self):
        from modules.lifecycle import Lifecycle
        from modules.audit import verify_chain, EventLog
        def broken(*args, **kwargs):
            raise OSError("audit unavailable")
        with TemporaryDirectory() as d:
            path = Path(d)/"checkpoint"
            life = Lifecycle.create(path, "t", "1", {"x":True})
            life.authorize()
            life.emit = broken
            result = life.record("x", "PASS", evidence=["file"])
            self.assertEqual(result["audit_status"], "FAIL")
            self.assertTrue(Lifecycle.load(path, "t", "1").transition("COMPLETED")["ok"])
            log = EventLog(Path(d)/"events", chained=True)
            with self.assertRaises(TypeError):
                log.emit("t","test","PASS",bad=object())
            log.emit("t","test","PASS")
            self.assertEqual(verify_chain(log.events)["status"], "PASS")
            self.assertEqual(verify_chain(None)["status"], "FAIL")

    @unittest.skipUnless((REPO / "历史版本/AET_V0.321.zip").is_file(),
                         "historical archive AET_V0.321.zip not included in public edition")
    def test_expired_preflight_clock(self):
        from modules.preflight import preflight
        root = Path(__file__).resolve().parents[1]
        from zipfile import ZipFile
        with ZipFile(root / "历史版本/AET_V0.321.zip") as archive:
            doc = json.loads(archive.read(root.name + "/Taskbook-Templates/examples/t1-general.json"))
        doc["authorization"] = {"status":"APPROVED", "expires_at":1}
        self.assertEqual(preflight(doc,root=root)["tasks"]["T1-01"]["authorization"]["status"],"BLOCKED")
        doc.pop("authorization")
        doc["tasks"][0]["budget"]["absolute_deadline_epoch"] = 10
        self.assertEqual(preflight(doc,root=root,now_epoch=10)["tasks"]["T1-01"]["runtime_admission"]["status"],"BLOCKED")


if __name__ == "__main__":
    unittest.main()
