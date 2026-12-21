from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from modules.environment import (
    check_path, classify_error, decode_text, provider_risk_template, register_provider_risk,
    validate_model_params, verify_process_identity,
)


class EnvironmentTests(unittest.TestCase):
    def test_path_objects_with_chinese_and_spaces_are_reused(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "中文 文件.txt"
            path.write_text("合成内容", encoding="utf-8")
            discovered = next(Path(directory).iterdir())
            result = check_path(discovered, must_exist=True, expected="file")
            self.assertTrue(result["ok"], result)
            self.assertIs(result["usable_path"], discovered)
            self.assertEqual(discovered.read_text(encoding="utf-8"), "合成内容")
            self.assertEqual(check_path(path.with_name("missing"), must_exist=True)["code"], "not_found")
            self.assertEqual(check_path(path.parent, expected="file")["code"], "wrong_type")
            self.assertFalse(check_path(path.with_name("中�文.txt"))["ok"])

    def test_windows_special_paths_and_streams_are_rejected(self):
        for item in (r"C:\example\CON.txt", r"\\.\PhysicalDrive0", r"C:relative.txt",
                     r"C:\example\file.txt:stream", r"C:\example\folder.\leaf.txt"):
            with self.subTest(path=item):
                self.assertFalse(check_path(item)["ok"])

    def test_declared_encoding_round_trip_invalid_bytes_and_replacement_marker(self):
        valid = "中文 和空格".encode()
        self.assertEqual(decode_text(valid)["text"], "中文 和空格")
        self.assertFalse(decode_text(b"\xff\xfe")["ok"])
        self.assertFalse(decode_text("�".encode())["ok"])
        self.assertFalse(decode_text(valid, encoding="codec-does-not-exist")["ok"])

    def test_model_caps_use_exact_route_and_require_evidence(self):
        profile = {"fixture-gateway|fixture-model|/chat": {"max_tokens": 65536, "evidence_id": "sample-1"},
                   "fixture-gateway|fixture-model|/responses": {"max_tokens": 100_000, "evidence_id": "sample-2"},
                   "other|fixture-model|/chat": {"max_tokens": 4}}

        def check(value, provider="fixture-gateway", endpoint="/chat", **other):
            return validate_model_params({"max_tokens": value, **other}, provider=provider,
                                         model="fixture-model", endpoint=endpoint, param_profile=profile)

        self.assertTrue(check(65536)["ok"])
        self.assertEqual(check(65537)["status"], "INVALID")
        self.assertTrue(check(65537, endpoint="/responses")["ok"])
        self.assertEqual(check(1, endpoint="/unknown")["status"], "UNKNOWN")
        self.assertEqual(check(1, provider="other")["status"], "UNKNOWN")
        self.assertFalse(check(1, provider="other")["ok"])
        self.assertEqual(check(True)["status"], "INVALID")
        self.assertEqual(check(3, temperature=0)["status"], "UNKNOWN")

    def test_deterministic_and_transient_errors_keep_stable_categories(self):
        self.assertEqual(classify_error("max_tokens must be at most 65536")["category"], "deterministic")
        self.assertEqual(classify_error(FileNotFoundError("fixture"))["category"], "deterministic")
        self.assertEqual(classify_error("HTTP 400")["category"], "deterministic")
        self.assertEqual(classify_error("HTTP 429")["category"], "transient")
        unavailable = classify_error("HTTP 503: service unavailable")
        self.assertEqual((unavailable["category"], unavailable["status_code"]), ("transient", 503))
        self.assertEqual(classify_error("unspecified problem")["category"], "unknown")

    def test_provider_unknown_cost_and_evidence_gate(self):
        blank = provider_risk_template("fixture", "/chat")
        self.assertEqual(blank["cost_attribution"], "UNKNOWN")
        assessed = register_provider_risk({
            **blank, "model_identity": "PASS", "protocol_compatibility": "PASS",
            "evidence": {"protocol_compatibility": "fixture-test"},
        })
        self.assertEqual(assessed["model_identity"], "UNKNOWN")
        self.assertEqual(assessed["protocol_compatibility"], "PASS")

    def test_mock_pid_reuse_and_invalid_identity_inputs(self):
        pid = 10
        ticks = 134_000_000_000_000_001
        path = r"C:\假程序 path\fixture.exe"

        def snapshot(**fields):
            return {"ok": True, "pid": pid, "exe_path": path, "create_time_100ns": ticks, **fields}

        self.assertTrue(verify_process_identity(pid, ticks, path, query=lambda _: snapshot())["matched"])
        self.assertFalse(verify_process_identity(pid, ticks + 1, path, query=lambda _: snapshot())["matched"])
        self.assertFalse(verify_process_identity(pid, ticks, "other.exe", query=lambda _: snapshot())["matched"])
        self.assertFalse(verify_process_identity(pid, ticks, query=lambda _: snapshot(pid=99))["matched"])
        self.assertFalse(verify_process_identity(pid, ticks, query=lambda _: {"ok": True})["matched"])
        for invalid in (float("nan"), float("inf"), 0, -1):
            self.assertFalse(verify_process_identity(pid, invalid, query=lambda _: snapshot())["matched"])
