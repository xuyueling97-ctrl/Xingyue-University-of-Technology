from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from modules.preflight import preflight


def task(task_id, *, dependencies=(), inputs=(), constraints=(), **fields):
    return {
        "task_id": task_id, "objective": "fixture", "baseline": "1.0",
        "inputs": list(inputs), "outputs": ["answer.txt"], "permissions": {},
        "constraints": list(constraints), "dependencies": list(dependencies), "budget": {},
        "acceptance": ["compare resulting text"], "recovery": ["read the local checkpoint"], **fields,
    }


def check(root, *tasks, **kwargs):
    return preflight({"schema_version": "1.0", "tasks": list(tasks)}, root=root, **kwargs)


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)

    def test_input_facts_and_eligible_vs_ready(self):
        (self.root / "任务 说明.md").write_text("示例", encoding="utf-8")
        first = task("A", inputs=[{"path": "任务 说明.md"}], preconditions=["verified"])
        second = task("B", dependencies=["A"], inputs=[{"path": "optional", "required": False}])
        self.assertEqual(check(self.root, first, second)["eligible"], [])
        report = check(self.root, first, second, facts={"verified": True})
        self.assertTrue(report["ok"])
        self.assertEqual(report["eligible"], ["A", "B"])
        self.assertEqual(report["ready"], ["A"])

    def test_cycles_self_loop_and_transitive_blockers_are_local(self):
        graph = [task("A", dependencies=["B"]), task("B", dependencies=["A"]),
                 task("C", dependencies=["B"]), task("D", dependencies=["D"]), task("E")]
        result = check(self.root, *graph)
        self.assertFalse(result["ok"])
        for member in ("A", "B", "D"):
            self.assertIn("dependency_cycle", result["tasks"][member]["reasons"])
        self.assertEqual(result["tasks"]["C"]["reasons"], ["dependency_blocked:B"])
        self.assertEqual(result["ready"], ["E"])

    def test_positive_opposing_bounds_exclusion_and_distinct_scope(self):
        def rule(scope, operator, value):
            return {"scope": scope, "key": "concurrency", "operator": operator, "value": value}

        local = rule("local.model", "<=", 1)
        cloud = rule("cloud.agent", ">=", 3)
        allowed = task("allowed", constraints=[local, cloud])
        conflicting = task("forbidden", constraints=[local, rule("local.model", ">", 1)])
        singleton_excluded = task("excluded", constraints=[
            local, rule("local.model", ">=", 1), rule("local.model", "!=", 1),
        ])
        result = check(self.root, allowed, conflicting, singleton_excluded)
        self.assertEqual(result["ready"], ["allowed"])
        for label in ("forbidden", "excluded"):
            self.assertEqual(result["tasks"][label]["reasons"], ["constraint_conflict:local.model:concurrency"])

    def test_malformed_fields_do_not_remove_independent_work(self):
        report = check(self.root, task("broken", inputs=[{}]), task("independent"), task("duplicate"),
                       task("duplicate"), task("consumer", dependencies=["duplicate"]),
                       task("unknown", dependencies=["absent"]))
        self.assertEqual(report["eligible"], ["independent"])
        self.assertIn("invalid_input", report["tasks"]["broken"]["reasons"])
        self.assertIn("duplicate_task_id", report["tasks"]["duplicate"]["reasons"])
        self.assertIn("dependency_blocked:duplicate", report["tasks"]["consumer"]["reasons"])
        self.assertIn("unknown_dependency:absent", report["tasks"]["unknown"]["reasons"])
