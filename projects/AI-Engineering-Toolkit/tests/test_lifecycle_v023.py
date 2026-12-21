from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

from modules.lifecycle import CheckpointError, Lifecycle


class AcceptanceReopenTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "checkpoint.json"
        life = Lifecycle.create(self.path, "task", "1", {"A": True, "B": True})
        life.transition("RUNNING")
        for item in ("A", "B"):
            life.record(item, "PASS", evidence=["original:" + item], reason="validated")
        life.transition("COMPLETED")

    @staticmethod
    def authorize(**request):
        return (request["actor"], request["task_id"], request["task_version"], request["item_id"]) == (
            "reviewer", "task", "1", "A")

    def test_default_deny_and_wrong_actor_preserve_original_checkpoint(self):
        original = self.path.read_bytes()
        default = Lifecycle.load(self.path, "task", "1")
        with_policy = Lifecycle.load(self.path, "task", "1", authorize_reopen=self.authorize)
        for life, actor in [(default, "reviewer"), (with_policy, "executor")]:
            self.assertFalse(life.reopen("A", actor=actor, reason="regression", evidence=["E2"])["ok"])
            self.assertEqual(life.state, "COMPLETED")
        self.assertEqual(self.path.read_bytes(), original)
        self.assertFalse(with_policy.reopen("A", actor="reviewer", reason="regression", evidence=[])["ok"])

    def test_reopen_revalidates_and_preserves_history_across_load(self):
        life = Lifecycle.load(self.path, "task", "1", authorize_reopen=self.authorize)
        self.assertTrue(life.reopen("A", actor="reviewer", reason="regression", evidence=["E2"])["ok"])
        reread = Lifecycle.load(self.path, "task", "1")
        self.assertEqual(reread.state, "RUNNING")
        handoff = reread.handoff()
        self.assertEqual(handoff["pending"], ["A"])
        self.assertEqual(handoff["completed"], ["B"])
        entry = handoff["acceptance_history"][0]
        self.assertEqual(entry["previous"]["status"], "PASS")
        self.assertEqual(entry["previous"]["evidence"], ["original:A"])
        self.assertEqual(entry["actor"], "reviewer")
        self.assertEqual(entry["reason"], "regression")
        self.assertEqual(entry["evidence"], ["E2"])
        self.assertTrue(entry["time"])
        self.assertEqual(reread.transition("COMPLETED")["reason"], "acceptance_incomplete")
        self.assertTrue(reread.record("A", "FAIL", reason="regression confirmed", evidence=["E3"])["ok"])
        self.assertEqual(reread.transition("COMPLETED")["reason"], "acceptance_incomplete")
        self.assertTrue(reread.record("A", "PASS", evidence=["E4"])["ok"])
        self.assertTrue(reread.transition("COMPLETED")["ok"])
        self.assertTrue(reread.transition("COMPLETED")["ok"])
        reloaded = Lifecycle.load(self.path, "task", "1")
        history = reloaded.handoff()["acceptance_history"]
        self.assertEqual(history[0], entry)
        self.assertEqual([event["result"]["status"] for event in history[1:]], ["FAIL", "PASS"])
        self.assertEqual([event["result"]["evidence"] for event in history[1:]], [["E3"], ["E4"]])
        self.assertIn("复验 FAIL regression confirmed E3", reloaded.render_handoff())

    def test_failed_reopen_write_and_stale_writer_preserve_atomic_history(self):
        life = Lifecycle.load(self.path, "task", "1", authorize_reopen=self.authorize)
        stale = Lifecycle.load(self.path, "task", "1", authorize_reopen=self.authorize)
        original = self.path.read_bytes()
        with patch("modules.lifecycle.os.replace", side_effect=OSError("simulated write failure")):
            with self.assertRaisesRegex(CheckpointError, "write_failed"):
                life.reopen("A", actor="reviewer", reason="regression", evidence=["E2"])
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(life.state, "COMPLETED")
        self.assertTrue(life.reopen("A", actor="reviewer", reason="regression", evidence=["E2"])["ok"])
        with self.assertRaisesRegex(CheckpointError, "stale"):
            stale.transition("COMPLETED")
        with self.assertRaisesRegex(CheckpointError, "stale"):
            stale.reopen("A", actor="reviewer", reason="other regression", evidence=["E3"])
        self.assertEqual(len(Lifecycle.load(self.path, "task", "1").handoff()["acceptance_history"]), 1)
