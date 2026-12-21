"""Capability registry: consistency, sync, search and CLI behaviour."""

import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from registry.query import (DOC_PATH, ROOT, load_index, render_markdown, search, validate)


class RegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = load_index()

    def test_fix01_boundary(self):
        for key, value in [("location","../"),("module","modules.lifecycle:STAGE_MEANING"),
                           ("tests",["tests/test_registry.py::test_absent"]),("id",[])]:
            doc = copy.deepcopy(self.entries)
            doc["entries"][0][key] = value
            self.assertTrue(validate(doc))

    def test_entries_are_consistent(self):
        self.assertEqual(validate(self.entries), [])
        self.assertGreaterEqual(len(self.entries["entries"]), 20)

    def test_markdown_view_is_in_sync(self):
        self.assertTrue(DOC_PATH.is_file())
        self.assertEqual(DOC_PATH.read_text(encoding="utf-8"), render_markdown(self.entries))

    def test_search_matches_module_and_boundaries(self):
        hits = {entry["id"] for entry in search(self.entries, ["authorization"])}
        self.assertIn("MOD-M07", hits)
        policy_hits = {entry["id"] for entry in search(self.entries, ["操作系统沙箱"])}
        self.assertIn("MOD-M02", policy_hits)

    def test_validate_detects_duplicate_missing_and_bad_location(self):
        broken = copy.deepcopy(self.entries)
        broken["entries"].append(dict(broken["entries"][0]))
        broken["entries"][1]["location"] = "modules/does-not-exist.py"
        issues = validate(broken)
        self.assertTrue(any(issue.startswith("duplicate_id:") for issue in issues))
        self.assertTrue(any(issue.startswith("location_missing:") for issue in issues))

    def test_cli_list_search_show_verify(self):
        def run(*args):
            return subprocess.run([sys.executable, "-B", "-X", "utf8", "-m", "registry", *args], cwd=ROOT,
                                  capture_output=True, encoding="utf-8", timeout=20)

        listing = run("list", "--type", "skill")
        self.assertEqual(listing.returncode, 0, listing.stderr)
        self.assertEqual(len(listing.stdout.strip().splitlines()), 7)
        shown = run("show", "SKILL-01")
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.assertEqual(json.loads(shown.stdout)["location"], "skills/external-tool-discovery/SKILL.md")
        missing = run("show", "NOPE")
        self.assertEqual(missing.returncode, 1)
        verify = run("verify")
        self.assertEqual(verify.returncode, 0, verify.stdout)
        self.assertIn("FAIL=0", verify.stdout)


if __name__ == "__main__":
    unittest.main()
