"""V0.3 L0 checker tests: real workspace consistency and minimal negative root."""

from pathlib import Path
import sys
import unittest
from tempfile import TemporaryDirectory

REPO = Path(__file__).resolve().parents[1]


class CheckerTests(unittest.TestCase):
    def test_real_workspace_has_no_fail(self):
        from verification.check_toolkit import run_checks
        report = run_checks(REPO)
        failures = [(code, message) for level, code, message in report.items if level == "FAIL"]
        self.assertEqual(failures, [])
        counts = report.summary()
        self.assertGreaterEqual(counts["OK"], 10)

    def test_empty_root_reports_failures_not_crash(self):
        from verification.check_toolkit import run_checks
        with TemporaryDirectory() as name:
            report = run_checks(Path(name))
        codes = {code for level, code, _ in report.items if level == "FAIL"}
        self.assertIn("C01", codes)
        self.assertIn("C02", codes)
        self.assertIn("C05", codes)

    def test_frontmatter_and_relative_link_resolution(self):
        from verification.check_toolkit import _frontmatter, _resolve_links
        meta = _frontmatter("---\nname: x\nversion: 0.3.0\nstatus: draft\n---\nbody\n")
        self.assertEqual(meta, {"name": "x", "version": "0.3.0", "status": "draft"})
        with TemporaryDirectory() as name:
            base = Path(name)
            (base / "sub").mkdir()
            (base / "target.md").write_text("x", encoding="utf-8")
            doc = base / "sub" / "doc.md"
            text = "[ok](../target.md) [bad](../absent.md) [web](https://example.invalid) [anchor](#x)"
            self.assertEqual(_resolve_links(doc, text), ["../absent.md"])

    def test_script_entrypoint_runs_as_subprocess(self):
        import subprocess
        run = subprocess.run([sys.executable, "-B", "verification/check_toolkit.py"], cwd=REPO,
                             capture_output=True, encoding="utf-8", timeout=30)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("SUMMARY: PASS=", run.stdout)
        self.assertIn("FAIL=0", run.stdout)


if __name__ == "__main__":
    unittest.main()


class CandidateCheckerTests(unittest.TestCase):
    """Inject bad content at the read boundary only; do not change a frozen specimen."""
    def test_FT19_break_v2_standard(self):
        from unittest.mock import patch
        from verification import check_toolkit as mod
        read = mod._read
        for token in ("ownership", "simulation_only", "risk_change", "AC02"):
            def bad(path):
                s = read(path)
                if path.name.endswith("规范 V2.0.md"):
                    return s.replace(token, "MISSING")
                return s
            with patch.object(mod, "_read", side_effect=bad):
                result = mod.run_checks(REPO)
            self.assertIn("C08", [code for level,code,_ in result.items if level=="FAIL"])

    def test_FT17_templates_and_schema(self):
        from verification import check_toolkit as mod
        from unittest.mock import patch
        result = mod.run_checks(REPO)
        self.assertIn("C09", [c for l,c,_ in result.items if l == "OK"])
        read = mod._read
        def bad(path):
            data = read(path)
            return data.replace("TB-01","TB-99") if path.name=="01-general.json" else data
        with patch.object(mod, "_read", side_effect=bad):
            result = mod.run_checks(REPO)
        self.assertIn("C09", [c for l,c,_ in result.items if l=="FAIL"])

    def test_FT18_candidate_version(self):
        from verification.check_toolkit import candidate_version_ok
        source = '__version__ = "0.4.1rc1"'
        state = "V0.41 0.4.1rc1 禁止正式调用 有效版 V0.3.2"
        self.assertTrue(candidate_version_ok(source,state))
        self.assertFalse(candidate_version_ok(source.replace("1rc1","0rc1"),state))
        self.assertFalse(candidate_version_ok(source,state.replace("V0.3.2","V0.4")))
