import unittest

from modules.call_guard import CallGuard


class CallAuditTests(unittest.TestCase):
    def test_success_during_audit_failure_cannot_be_reexecuted(self):
        calls = []

        def writer(_task, action, _status, **_details):
            if action == "tool_finished":
                raise OSError("synthetic audit outage")

        def operation():
            calls.append(1)
            return 42

        guard = CallGuard("T", emit=writer)
        result = guard.run("operation", {}, operation)
        self.assertTrue(result["ok"])
        self.assertEqual(result["value"], 42)
        self.assertEqual(result["execution_status"], "SUCCEEDED")
        self.assertEqual(result["audit_status"], "FAIL")
        guard.emit = None  # Even if audit becomes available, this request stays protected.
        repeat = guard.run("operation", {}, operation)
        self.assertFalse(repeat["executed"])
        self.assertEqual(repeat["reason"], "previous_execution_audit_failed")
        self.assertEqual(repeat["previous_execution_status"], "SUCCEEDED")
        self.assertTrue(guard.run("operation", {}, operation, revision="different")["ok"])
        self.assertEqual(calls, [1, 1])

    def test_transient_error_with_unknown_effect_requires_safe_tool_configuration(self):
        calls = []

        def operation():
            calls.append(1)
            raise TimeoutError("synthetic unknown response after operation")

        guard = CallGuard("T", classify=lambda _: "transient")
        result = guard.run("operation", {}, operation)
        self.assertEqual(result["execution_status"], "UNKNOWN")
        repeat = guard.run("operation", {}, operation, retry_reason="transport timeout")
        self.assertFalse(repeat["executed"])
        self.assertEqual(repeat["reason"], "retry_unsafe_outcome")
        self.assertEqual(calls, [1])

    def test_unexpected_classifier_and_invocation_interrupt_are_fail_closed(self):
        def classify(_error):
            raise RuntimeError("synthetic classifier failure")

        def operation():
            raise TimeoutError("uncertain")

        guard = CallGuard("T", classify=classify, retry_safe_tools={"operation"})
        first = guard.run("operation", {}, operation)
        self.assertEqual(first["execution_status"], "UNKNOWN")
        self.assertEqual(guard.run("operation", {}, self.fail, retry_reason="timeout")["reason"],
                         "unclassified_error")

        def interrupted():
            raise KeyboardInterrupt()

        with self.assertRaises(KeyboardInterrupt):
            guard.run("interrupted", {}, interrupted)
        self.assertEqual(guard.run("interrupted", {}, self.fail)["previous_execution_status"], "UNKNOWN")

    def test_audit_interrupt_after_success_keeps_protection(self):
        def writer(_task, action, _status, **_details):
            if action == "tool_finished":
                raise KeyboardInterrupt()

        guard = CallGuard("T", emit=writer)
        with self.assertRaises(KeyboardInterrupt):
            guard.run("operation", {}, lambda: 42)
        self.assertEqual(guard.run("operation", {}, self.fail)["reason"],
                         "previous_execution_audit_failed")
