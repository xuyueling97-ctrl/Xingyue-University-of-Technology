from datetime import datetime
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from modules.audit import EventLog, compare_samples, redact, register_evidence, summarize, verify_evidence


class AuditTests(unittest.TestCase):
    def test_structured_and_raw_synthetic_redaction(self):
        value = {
            "Authorization": "Bearer EXAMPLE-A",
            "nested": [{"OPENAI_API_KEY": "fixture-A"}, {"password": "fixture-B"}],
            "raw": ('Authorization: Basic ZmFrZTpmYWtl\naccess_token="example token"\n'
                    'apiKey: fixture-C cookie: fixture-S\n'
                    'file C:\\Users\\Example Person\\work\\log.txt actor: Sample Operator\n'
                    'Cookie: one=fixture-D; two=fixture-E\n'),
            "user_id": "fixture-id",
            "url": "https://fixture-user:fixture-pass@example.invalid/fixture",
        }
        cleaned = json.dumps(redact(value, identities=["Sample Operator"]))
        for secret in ("EXAMPLE-A", "fixture-A", "fixture-B", "fixture-C", "Example Person",
                       "fixture-S", "ZmFrZTpmYWtl", "example token", "Sample Operator",
                       "fixture-id", "fixture-D", "fixture-E", "fixture-user", "fixture-pass"):
            self.assertNotIn(secret, cleaned)
        self.assertIn("log.txt", cleaned)
        self.assertEqual(value["Authorization"], "Bearer EXAMPLE-A")

    def test_jsonl_and_status_summary(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            log = EventLog(path)
            event = log.emit("任务", "check", "PASS", api_key="synthetic")
            log.emit("任务", "other", "UNVERIFIED")
            with self.assertRaisesRegex(ValueError, "status"):
                log.emit("任务", "check", "INVALID")
            self.assertIsNotNone(datetime.fromisoformat(event["time"]).utcoffset())
            lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(lines, log.events)
            self.assertEqual(summarize(lines)["counts"],
                             {"PASS": 1, "FAIL": 0, "BLOCKED": 0, "SKIP": 0, "UNVERIFIED": 1})

    def test_sha256_change_missing_and_provenance(self):
        with TemporaryDirectory() as directory:
            file = Path(directory) / "样本.txt"
            missing = register_evidence("missing", file, source_grade="synthetic", source="test")
            self.assertEqual(missing["status"], "BLOCKED")
            self.assertEqual(verify_evidence(missing)["status"], "UNVERIFIED")
            file.write_bytes(b"raw bytes")
            raw = register_evidence("raw", file, source_grade="synthetic", source="test")
            with self.assertRaisesRegex(ValueError, "parent"):
                register_evidence("derived", file, source_grade="derived", source="fixture")
            summary = register_evidence("derived", file, source_grade="derived", source="test",
                                        derived_from=["raw"])
            self.assertEqual(summary["derived_from"], [raw["evidence_id"]])
            self.assertEqual(verify_evidence(raw)["status"], "PASS")
            file.write_bytes(b"changed")
            self.assertEqual(verify_evidence(raw)["status"], "FAIL")
            file.unlink()
            self.assertEqual(verify_evidence(raw)["status"], "BLOCKED")

    def test_case_j_synthetic_triplets_and_unknown(self):
        result = compare_samples([5700, 5759.76, 5800], [5900, 6000, 5984.01], unit="MiB")
        self.assertEqual((result["before_median"], result["after_median"], result["delta"]),
                         (5759.76, 5984.01, 224.25))
        self.assertEqual(compare_samples([1, None, 3], [2], unit="MiB")["status"], "UNVERIFIED")
        self.assertEqual(compare_samples([], [2], unit="MiB")["status"], "UNVERIFIED")
        self.assertEqual(compare_samples(None, [2], unit="MiB")["status"], "UNVERIFIED")
        self.assertEqual(compare_samples([float("inf")], [2], unit="MiB")["status"], "FAIL")

    def test_case_j_reported_values_recalculate(self):
        result = compare_samples([5786.03, 5759.76, 5625.50], [5898.82, 6016.09, 5984.01], unit="MiB")
        self.assertEqual((result["before_median"], result["after_median"], result["delta"]),
                         (5759.76, 5984.01, 224.25))
