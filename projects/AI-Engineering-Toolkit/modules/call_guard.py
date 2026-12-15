"""Opt-in tool call admission. Observation of an old log never executes a call."""

from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass, field
from hashlib import sha256
import json
from math import isfinite
from threading import RLock
from time import monotonic


def fingerprint(tool, arguments, *, target="", revision=""):
    if not isinstance(tool, str) or not tool.strip():
        raise ValueError("tool must be a non-empty string")
    payload = json.dumps([tool, arguments, target, revision], ensure_ascii=False,
                         sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(payload.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Policy:
    consecutive: int = 4
    window_limit: int = 8
    window_seconds: float = 60
    repeated_errors: int = 3
    retries: int = 2
    backoff_seconds: float = 1
    cooldown_seconds: float = 30
    poll_interval: float = 1

    def __post_init__(self):
        counts = (self.consecutive, self.window_limit, self.repeated_errors, self.retries)
        times = (self.window_seconds, self.backoff_seconds, self.cooldown_seconds, self.poll_interval)
        if (any(type(value) is not int or value < 1 for value in counts)
                or any(not isfinite(value) or value <= 0 for value in times)):
            raise ValueError("guard thresholds must be positive")


@dataclass
class _Call:
    recent: deque = field(default_factory=deque)
    last: float = float("-inf")
    until: float = 0
    retry_at: float = 0
    error: str = ""
    category: str = ""
    repeats: int = 0
    retry_count: int = 0
    invalid_retries: int = 0
    in_flight: bool = False
    execution_status: str = "NOT_STARTED"
    success_protected: bool = False


class CallGuard:
    def __init__(self, task_id, policy=None, *, clock=monotonic, classify=None, emit=None,
                 poll_tools=(), retry_safe_tools=()):
        self.task_id = task_id
        self.policy = policy or Policy()
        self.clock = clock
        if classify is None:
            from .environment import classify_error
            classify = classify_error
        self.classify = classify
        self.emit = emit
        self.poll_tools = frozenset(poll_tools)
        self.retry_safe_tools = frozenset(retry_safe_tools)
        self._calls = {}
        self._previous = None
        self._consecutive = 0
        self._stopped = False
        self._lock = RLock()

    def _event(self, action, status, **details):
        if self.emit is None:
            return "UNVERIFIED"
        try:
            self.emit(self.task_id, action, status, **details)
        except Exception:
            return "FAIL"
        return "PASS"

    def stop(self):
        with self._lock:
            self._stopped = True
            self._event("manual_stop", "BLOCKED")

    def _blocked(self, key, call, reason, now):
        result = {"ok": False, "executed": False, "reason": reason, "fingerprint": key,
                  "retry_after": max(0, call.until - now, call.retry_at - now),
                  "invalid_retries": call.invalid_retries,
                  "previous_execution_status": call.execution_status}
        result["audit_status"] = self._event("tool_denied", "BLOCKED", **result)
        return result

    def _admit(self, tool, key, call, now, poll, retry_reason):
        if self._stopped or call.in_flight:
            return self._blocked(key, call, "manual_stop" if self._stopped else "in_flight", now)
        if call.success_protected:
            return self._blocked(key, call, "previous_execution_audit_failed", now)
        if call.category in {"deterministic", "unknown"}:
            call.invalid_retries += 1
            return self._blocked(key, call, "deterministic_error" if call.category == "deterministic"
                                 else "unclassified_error", now)
        if now < call.until:
            return self._blocked(key, call, "circuit_open", now)
        if call.category == "transient":
            if tool not in self.retry_safe_tools:
                call.invalid_retries += 1
                return self._blocked(key, call, "retry_unsafe_outcome", now)
            if not retry_reason or call.retry_count >= self.policy.retries:
                call.invalid_retries += 1
                return self._blocked(key, call, "retry_basis_required" if not retry_reason
                                     else "retry_limit", now)
            if now < call.retry_at:
                return self._blocked(key, call, "backoff", now)
        if call.until:
            call.recent.clear()
            if self._previous == key:
                self._consecutive = 0
            call.until = 0
            self._event("circuit_probe", "UNVERIFIED", fingerprint=key)
        if poll:
            if tool not in self.poll_tools:
                return self._blocked(key, call, "poll_not_configured", now)
            if now - call.last < self.policy.poll_interval:
                return self._blocked(key, call, "poll_too_soon", now)
        else:
            while call.recent and call.recent[0] <= now - self.policy.window_seconds:
                call.recent.popleft()
            streak = self._consecutive if self._previous == key else 0
            if streak >= self.policy.consecutive or len(call.recent) >= self.policy.window_limit:
                call.until = now + self.policy.cooldown_seconds
                return self._blocked(key, call, "repetition_limit", now)
            self._previous, self._consecutive = key, streak + 1
            call.recent.append(now)
            if self._consecutive == self.policy.consecutive or len(call.recent) == self.policy.window_limit:
                self._event("repetition_warning", "UNVERIFIED", fingerprint=key)
        if call.category == "transient":
            call.retry_count += 1
        call.last = now
        return None

    def run(self, tool, arguments, invoke, *, target="", revision="", poll=False, retry_reason=""):
        """Invoke a zero-argument callable once if admitted. It must raise on tool failure."""
        key = fingerprint(tool, arguments, target=target, revision=revision)
        admitted = False
        try:
            with self._lock:
                call = self._calls.setdefault(key, _Call())
                denied = self._admit(tool, key, call, self.clock(), poll, retry_reason)
                if denied is not None:
                    return denied
                admitted = True
                # Until a result or classification arrives, an interruption leaves an unknown outcome.
                call.category = "unknown"
                call.execution_status = "UNKNOWN"
                call.in_flight = True
            value = invoke()
        except Exception as error:
            if not admitted:
                raise
            with self._lock:
                try:
                    classified = self.classify(error)
                    category = classified.get("category") if isinstance(classified, Mapping) else classified
                except Exception:
                    category = "unknown"
                if category not in ("deterministic", "transient"):
                    category = "unknown"
                # Retain a digest, never the raw error or credentials in event details.
                signature = sha256(str(error).encode("utf-8", errors="replace")).hexdigest()
                call.repeats = call.repeats + 1 if call.error == signature else 1
                call.category, call.error = category, signature
                now = self.clock()
                call.retry_at = now + self.policy.backoff_seconds * (2 ** min(call.retry_count, 20))
                if call.repeats >= self.policy.repeated_errors:
                    call.until = now + self.policy.cooldown_seconds
                result = {"ok": False, "executed": True, "reason": category,
                          "fingerprint": key, "same_error_count": call.repeats,
                          "execution_status": call.execution_status}
                result["audit_status"] = self._event("tool_failed", "FAIL", **result)
                return result
        else:
            with self._lock:
                call.error = call.category = ""
                call.retry_count = call.repeats = 0
                call.retry_at = 0
                call.execution_status = "SUCCEEDED"
                # Protect the successful effect before giving the audit callback control.
                call.success_protected = True
                audit_status = self._event("tool_finished", "PASS", fingerprint=key,
                                           execution_status=call.execution_status)
                call.success_protected = audit_status == "FAIL"
                return {"ok": True, "executed": True, "fingerprint": key, "value": value,
                        "execution_status": call.execution_status, "audit_status": audit_status}
        finally:
            if admitted:
                with self._lock:
                    call.in_flight = False


def inspect_log(records):
    """Count repeated fingerprints in already-recorded invocations without interception."""
    counts = {}
    for record in records:
        key = record["fingerprint"]
        counts[key] = counts.get(key, 0) + 1
    return {key: count for key, count in counts.items() if count > 1}
