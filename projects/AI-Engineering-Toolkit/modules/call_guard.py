"""Opt-in tool call admission. Observation of an old log never executes a call.

``CallGuard`` is an in-process policy gate around Python callables: it records,
rate-limits and may refuse a call before invoking it. It is **not** an operating
system sandbox and cannot stop code that does not go through this object.
``ScopePolicy`` / ``assess_call`` add a three-valued pre-call boundary check
(ALLOW / DENY / UNKNOWN) over tool names and path-like arguments.
"""

from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass, field
from hashlib import sha256
import json
from math import isfinite
import os
from threading import RLock
from time import monotonic

from .authorization import READ_ONLY_OPERATIONS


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


@dataclass(frozen=True)
class ScopePolicy:
    """Boundary for one task: which tools and which path roots a call may touch.

    An empty allow-list never means "allow everything"; it means the boundary is
    UNKNOWN and calls fail closed. Tool entries may be exact names or ``prefix*``.
    """
    allowed_tools: tuple = ()
    denied_tools: tuple = ()
    allowed_paths: tuple = ()
    denied_paths: tuple = ()
    allow_destructive: bool = False

    def __post_init__(self):
        for name in ("allowed_tools", "denied_tools", "allowed_paths", "denied_paths"):
            value = getattr(self, name)
            if not isinstance(value, (list, tuple)) or any(not isinstance(item, str) or not item.strip() for item in value):
                raise ValueError(f"{name} must be a sequence of non-empty strings")


_ASSESS_DECISIONS = ("ALLOW", "DENY", "UNKNOWN")
_PATH_KEYS = frozenset({"path", "paths", "target", "targets", "file", "files", "source", "src",
                        "destination", "dest", "directory", "dir", "root", "output", "inputs"})
_RISKY_WORDS = ("delete", "remove", "rmdir", "unlink", "truncate", "format", "overwrite",
                "move", "rename", "purge", "drop", "exec", "shell", "registry", "chmod", "chown")


def _tool_match(tool, pattern):
    return tool.startswith(pattern[:-1]) if pattern.endswith("*") else tool == pattern


def _norm_path(value):
    return os.path.normcase(os.path.realpath(value))


def _inside(path, root):
    try:
        return os.path.commonpath([_norm_path(path), _norm_path(root)]) == _norm_path(root)
    except (ValueError, TypeError):
        return False


def _collect_paths(value, key=None):
    if isinstance(value, Mapping):
        for child_key in sorted(value, key=str):
            yield from _collect_paths(value[child_key], str(child_key))
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _collect_paths(item, key)
    elif isinstance(value, str) and key is not None and key.lower() in _PATH_KEYS and value.strip():
        yield value


def _observation_only(value):
    """Reject nested mutating or recursive directives on a protected ancestor."""
    if isinstance(value, Mapping):
        for key, child in value.items():
            key = str(key).lower()
            if key in {"operation", "method", "action"}:
                if not isinstance(child, str) or child not in READ_ONLY_OPERATIONS:
                    return False
            if key in {"command", "recursive", "recurse", "overwrite", "delete"} and child:
                return False
            if not _observation_only(child):
                return False
    elif isinstance(value, (list, tuple)):
        return all(_observation_only(item) for item in value)
    return True


def assess_call(tool, arguments, policy):
    """Classify a proposed call as ALLOW, DENY or UNKNOWN before execution.

    Advisory realpath check: subsequent link changes and races are the
    concern of M01 path resolution, and nothing here enforces OS permissions.
    """
    if not isinstance(policy, ScopePolicy):
        raise ValueError("scope policy must be a ScopePolicy")
    if not isinstance(tool, str) or not tool.strip():
        return {"decision": "DENY", "reasons": ["invalid_tool"]}
    reasons, unknown = [], []
    tool = tool.strip()
    if any(_tool_match(tool, pattern) for pattern in policy.denied_tools):
        return {"decision": "DENY", "reasons": ["tool_denied"]}
    if not policy.allowed_tools:
        unknown.append("tool_scope_unverified")
    elif not any(_tool_match(tool, pattern) for pattern in policy.allowed_tools):
        return {"decision": "DENY", "reasons": ["tool_out_of_scope"]}

    operation = " ".join(str(arguments.get(k, "")) for k in ("operation", "action", "command", "method")) if isinstance(arguments, Mapping) else ""
    risky = any(word in (tool + " " + operation).lower() for word in _RISKY_WORDS)
    if isinstance(arguments, Mapping):
        command = arguments.get("command")
        risky = risky or bool(command) or operation.strip().lower() in {"rm", "del", "erase", "kill", "shutdown"}
    paths = sorted(set(_collect_paths(arguments)))
    for path in paths:
        if any(_inside(path, root) for root in policy.denied_paths):
            return {"decision": "DENY", "reasons": ["path_denied"], "paths": paths}
        if any(_inside(root, path) for root in policy.denied_paths):
            # Never let a read-looking argument override a destructive tool.
            if (tool.removeprefix("fs.") not in READ_ONLY_OPERATIONS or risky
                    or not _observation_only(arguments)):
                return {"decision": "DENY", "reasons": ["protected_ancestor"], "paths": paths}
        if policy.allowed_paths and not any(_inside(path, root) for root in policy.allowed_paths):
            return {"decision": "DENY", "reasons": ["path_outside_scope"], "paths": paths}
    if paths and not policy.allowed_paths:
        unknown.append("path_scope_unverified")
    if risky and not policy.allow_destructive:
        if not paths:
            unknown.append("risky_call_without_path")
        elif not policy.allowed_paths:
            unknown.append("risky_call_path_unverified")
        else:
            reasons.append("risky_call_not_authorized")
    if reasons:
        return {"decision": "DENY", "reasons": reasons, "paths": paths}
    if unknown:
        return {"decision": "UNKNOWN", "reasons": unknown, "paths": paths}
    return {"decision": "ALLOW", "reasons": ["within_declared_scope"], "paths": paths}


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
                 poll_tools=(), retry_safe_tools=(), scope=None):
        self.task_id = task_id
        self.policy = policy or Policy()
        self.clock = clock
        if scope is not None and not isinstance(scope, ScopePolicy):
            raise ValueError("scope must be a ScopePolicy")
        self.scope = scope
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
                if self.scope is not None:
                    assessment = assess_call(tool, {"args": arguments, "target": target}, self.scope)
                    if assessment["decision"] != "ALLOW":
                        outcome = self._blocked(key, call, "scope_" + assessment["decision"].lower()
                                                + ":" + assessment["reasons"][0], self.clock())
                        outcome["scope"] = assessment
                        return outcome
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


def guarded_file_call(task_id, action, path, data, before, guard, *, expected=None, check_clock=None):
    """Only local fixed effects. The caller must still isolate concurrent directory writers."""
    import os
    import hashlib
    from .environment import verify_open_file
    if check_clock is None or (action == "modify" and expected is None):
        raise ValueError("missing_effect_context")

    def write_once():
        guard()
        mode = {"create":"x+b", "modify":"r+b"}[action]
        check_clock()
        with path.open(mode) as out:
            identity = verify_open_file(out, path, expected)
            if action == "modify":
                if hashlib.sha256(out.read()).hexdigest() != before:
                    raise ValueError("stale_target")
                out.seek(0)
            verify_open_file(out, path, identity)
            check_clock()
            if out.write(data) != len(data):
                raise OSError("short_write")
            out.truncate()
            out.flush()
            os.fsync(out.fileno())
            verify_open_file(out, path, identity)
            out.seek(0)
            return hashlib.sha256(out.read()).hexdigest()

    outcome = CallGuard(task_id).run(action, {"bytes":len(data), "before":before},
                                     write_once, target=str(path))
    if not outcome["ok"]:
        raise RuntimeError("operation_unconfirmed")
    return outcome["value"]
