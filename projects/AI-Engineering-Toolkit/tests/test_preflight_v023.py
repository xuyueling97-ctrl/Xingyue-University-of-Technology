from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import json
import os
import stat
import subprocess
import sys
import unittest

from test_preflight import check, task


class PathBoundaryTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.parent = Path(directory.name)
        self.root = self.parent / "workspace"
        self.root.mkdir()
        self.internal = self.root / "任务 说明.txt"
        self.external = self.parent / "outside.txt"
        for path in (self.internal, self.external):
            path.write_text("synthetic", encoding="utf-8")

    def test_parent_absolute_optional_and_document_self_grant(self):
        tasks = [
            task("internal", inputs=[{"path": self.internal.name}]),
            task("parent", inputs=[{"path": "../outside.txt"}]),
            task("absolute", inputs=[{"path": str(self.external)}],
                 permissions={"allow": [str(self.external)]}),
            task("optional", inputs=[{"path": "../outside.txt", "required": False}]),
            task("optional_missing", inputs=[{"path": "missing/nested.txt", "required": False}]),
        ]
        # A denied target must never reach the content-reading entry point.
        original = Path.open

        def open_only_internal(path, *args, **kwargs):
            self.assertNotEqual(path, self.external.resolve())
            return original(path, *args, **kwargs)

        with patch.object(Path, "open", open_only_internal):
            report = check(self.root, *tasks)
        self.assertEqual(report["eligible"], ["internal", "optional_missing"])
        for name in ("parent", "absolute", "optional"):
            self.assertIn("input_outside_root:", report["tasks"][name]["reasons"][0])
            self.assertEqual(report["tasks"][name]["runtime_admission"]["status"], "BLOCKED")

    def test_grant_is_task_scoped_exact_and_applies_to_real_name(self):
        other = self.parent / "other.txt"
        other.write_text("synthetic", encoding="utf-8")
        granted = task("granted", inputs=[{"path": "../outside.txt"}])
        denied = task("denied", inputs=[{"path": "../outside.txt"}])
        sibling = task("sibling", inputs=[{"path": "../other.txt"}])
        result = check(self.root, granted, denied, sibling,
                       external_inputs={"granted": [self.external], "sibling": [self.external]})
        self.assertEqual(result["eligible"], ["granted"])
        with self.assertRaisesRegex(ValueError, "absolute"):
            check(self.root, granted, external_inputs={"granted": ["../outside.txt"]})

    def test_resolving_a_link_checks_scope_before_probing_its_target(self):
        link, original = self.root / "link.txt", Path.lstat
        info = SimpleNamespace(st_mode=stat.S_IFLNK, st_file_attributes=0)

        def lstat(path, *args, **kwargs):
            self.assertNotEqual(path, self.external.resolve(), "unauthorized target was probed")
            return info if path == link else original(path, *args, **kwargs)

        external = task("external", inputs=[{"path": link.name}])
        with patch.object(Path, "readlink", return_value=Path("../outside.txt")), patch.object(Path, "lstat", lstat):
            result = check(self.root, external)
        self.assertEqual(result["tasks"]["external"]["reasons"], [f"input_outside_root:{link.name}"])

        def link_lstat(path, *args, **kwargs):
            return info if path == link else original(path, *args, **kwargs)

        with patch.object(Path, "lstat", link_lstat):
            with patch.object(Path, "readlink", return_value=Path(self.internal.name)):
                self.assertEqual(check(self.root, external)["eligible"], ["external"])
            with patch.object(Path, "readlink", return_value=Path("../outside.txt")):
                self.assertEqual(check(self.root, external, external_inputs={
                    "external": [self.external],
                })["eligible"], ["external"])
            with patch.object(Path, "readlink", return_value=Path("absent.txt")):
                optional = task("optional", inputs=[{"path": link.name, "required": False}])
                self.assertEqual(check(self.root, optional)["tasks"]["optional"]["reasons"],
                                 [f"input_unavailable:{link.name}"])

    @unittest.skipUnless(os.name == "nt", "Windows namespace and reparse tags")
    def test_unapproved_unc_and_unsupported_reparse_fail_closed(self):
        unsupported = self.root / "unsupported"
        info = SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT,
                               st_reparse_tag=0xFFFFFFFF)
        original = Path.lstat
        unc = r"\\synthetic.invalid\share\sample.txt"

        def lstat(path, *args, **kwargs):
            self.assertFalse(path.drive.startswith("\\"), "unapproved network path was probed")
            return info if path == unsupported else original(path, *args, **kwargs)

        with patch.object(Path, "lstat", lstat):
            result = check(self.root, task("unc", inputs=[{"path": unc}]),
                           task("tag", inputs=[{"path": "unsupported/data.txt"}]))
        self.assertEqual(result["tasks"]["unc"]["reasons"], [f"input_outside_root:{unc}"])
        self.assertEqual(result["tasks"]["tag"]["reasons"], ["input_unavailable:unsupported/data.txt"])

    def test_symlinks_resolve_and_dangling_optional_fails_closed(self):
        links = [(self.root / "external.txt", self.external),
                 (self.root / "internal.txt", self.internal),
                 (self.root / "dangling.txt", self.parent / "missing.txt")]
        for link, target in links:
            try:
                link.symlink_to(target)
            except (OSError, NotImplementedError) as error:
                code = getattr(error, "winerror", None) or getattr(error, "errno", None)
                self.skipTest(f"native file symlink unavailable: {type(error).__name__}, code {code}")
        external = task("external", inputs=[{"path": "external.txt"}])
        internal = task("internal", inputs=[{"path": "internal.txt"}])
        dangling = task("dangling", inputs=[{"path": "dangling.txt", "required": False}])
        result = check(self.root, external, internal, dangling)
        self.assertEqual(result["eligible"], ["internal"])
        self.assertEqual(check(self.root, external, external_inputs={
            "external": [self.external],
        })["eligible"], ["external"])

    @unittest.skipUnless(os.name == "nt", "Windows directory junction")
    def test_junction_cannot_bypass_boundary_including_missing_optional_child(self):
        outside = self.parent / "external dir"
        outside.mkdir()
        sample = outside / "data.txt"
        sample.write_text("synthetic", encoding="utf-8")
        link = self.root / "junction"
        creation = subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(outside)],
                                  capture_output=True)
        if creation.returncode != 0:
            self.skipTest(f"native junction unavailable: exit {creation.returncode}, {creation.stderr!r}")
        self.addCleanup(link.rmdir)
        fixture = task("external", inputs=[{"path": "junction/data.txt"}])
        optional = task("optional", inputs=[{"path": "junction/missing.txt", "required": False}])
        self.assertEqual(check(self.root, fixture, optional)["eligible"], [])
        self.assertEqual(check(self.root, fixture, external_inputs={
            "external": [sample],
        })["eligible"], ["external"])

    def test_cli_requires_out_of_band_grant(self):
        book = self.root / "taskbook.json"
        book.write_text(json.dumps({"schema_version": "1.0", "tasks": [
            task("T1", inputs=[{"path": str(self.external)}]),
        ]}), encoding="utf-8")
        command = [sys.executable, "-B", "-m", "modules", "preflight", str(book),
                   "--root", str(self.root)]
        denied = subprocess.run(command, capture_output=True)
        granted = subprocess.run([*command, "--external-input", "T1", str(self.external)],
                                 capture_output=True)
        self.assertEqual(denied.returncode, 1, denied.stderr)
        self.assertEqual(granted.returncode, 1, granted.stderr)
        self.assertEqual(json.loads(granted.stdout)["tasks"]["T1"]["runtime_admission"]["status"], "BLOCKED")


class PreflightLayerTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def test_structural_success_does_not_imply_compliance_or_admission(self):
        report = check(self.root, task("A", task_level="T3"), task("B", dependencies=["A"]))
        self.assertTrue(report["ok"])
        result = report["tasks"]["A"]
        self.assertEqual(result["structure"]["status"], "PASS")
        self.assertEqual(result["compliance"]["status"], "BLOCKED")
        self.assertEqual(result["compliance"]["reasons"], ["permissions_empty", "budget_empty"])
        self.assertEqual(result["runtime_admission"]["status"], "BLOCKED")
        self.assertIn("dependency_blocked:A", report["tasks"]["B"]["runtime_admission"]["reasons"])

    def test_declared_level_rules_do_not_grant_execution(self):
        declarations = {"permissions": {"owner": "synthetic", "allow": ["read"], "deny": ["write"]},
                        "budget": {"duration_minutes": 5, "closing_minutes": 1, "tokens": "UNKNOWN"}}
        result = check(self.root, task("A", task_level="T3", **declarations),
                       task("B", **declarations),
                       task("C", task_level="T4", permissions={"allow": ["read"]}, budget={"tokens": "UNKNOWN"}),
                       task("D", task_level="T4", permissions=declarations["permissions"],
                            budget={"duration_minutes": 5, "closing_minutes": 6}),
                       task("E", task_level="T4", **declarations),
                       task("F", task_level="T4", independence="independent reviewer checks evidence",
                            **declarations))
        items = result["tasks"]
        self.assertEqual(items["A"]["compliance"]["status"], "PASS")
        self.assertEqual(items["A"]["runtime_admission"]["status"], "UNKNOWN")
        self.assertEqual(items["B"]["compliance"]["status"], "UNVERIFIED")
        self.assertEqual(items["C"]["compliance"]["status"], "UNVERIFIED")
        self.assertEqual(items["D"]["compliance"]["status"], "BLOCKED")
        self.assertEqual(items["E"]["compliance"]["reasons"], ["independent_acceptance_plan_unverified"])
        self.assertEqual(items["F"]["compliance"]["status"], "PASS")
        self.assertEqual(items["F"]["runtime_admission"]["status"], "UNKNOWN")

    def test_runtime_input_failure_does_not_change_valid_structure(self):
        result = check(self.root,
                       task("A", inputs=[{"path": "missing.txt"}], preconditions=["verified"]),
                       task("B", dependencies=["A"]))
        self.assertFalse(result["ok"])
        self.assertEqual(result["tasks"]["A"]["structure"]["status"], "PASS")
        self.assertEqual(result["tasks"]["B"]["structure"]["status"], "PASS")
        self.assertEqual(result["tasks"]["A"]["runtime_admission"]["status"], "BLOCKED")
        self.assertEqual(result["tasks"]["B"]["runtime_admission"]["status"], "BLOCKED")
