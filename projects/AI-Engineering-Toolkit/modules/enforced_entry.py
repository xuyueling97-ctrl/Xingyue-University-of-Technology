"""V0.42 M09 — single enforced file-write entry point (S2+ demonstration).

EnforcedExecutor routes every file write through one gate that must pass a
ScopePolicy check (and optionally an authorization decision) before the write
callable is invoked. This closes the "optional call site" gap of V0.41 by
making the guarded path the *only* supported write path for callers that adopt
this executor.

HONEST LIMITATION: this is still an in-process cooperative gate. It is NOT an
operating-system sandbox. Code that bypasses this executor and writes directly
via open()/os calls is NOT stopped by AET. OS-level enforcement (S3) requires
host filesystem permissions / isolation and is out of AET's scope. This module
demonstrates S2+ (single enforced entry) and must not be advertised as S3.
"""
from __future__ import annotations

import hashlib
from collections.abc import Mapping

from .call_guard import assess_call, ScopePolicy


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class EnforcedExecutor:
    """Single controlled entry for file effects, gated by a ScopePolicy.

    `write(target, data, operation="create")` returns a structured decision.
    The actual filesystem effect is delegated to `invoke` supplied by the host,
    so this module itself performs no I/O and stays side-effect free except for
    the host callback.
    """

    def __init__(self, policy, *, authorization_decision=None, emit=None):
        if not isinstance(policy, ScopePolicy):
            raise ValueError("policy must be a ScopePolicy")
        self.policy = policy
        self.authorization_decision = authorization_decision  # optional M07 result
        self.emit = emit
        self.events = []

    def _event(self, action, decision, **details):
        rec = {"action": action, "decision": decision, **details}
        self.events.append(rec)
        if self.emit is not None:
            self.emit(rec)

    def assess(self, target, operation="create", data=b""):
        """Run the mandatory scope gate; return the assessment dict."""
        args = {"path": str(target), "operation": operation, "bytes": len(data)}
        result = assess_call("fs.write", args, self.policy)
        result["target"] = str(target)
        result["operation"] = operation
        return result

    def write(self, target, data, *, operation="create", invoke):
        """Gate then (only if ALLOW) invoke the host write callback.

        `invoke` is a zero-argument callable performing the real write; it is
        called at most once and only when every gate returns ALLOW / ALLOWED.
        """
        if isinstance(data, str):
            data = data.encode("utf-8")
        before = _sha(data)
        assessment = self.assess(target, operation, data)
        if assessment["decision"] != "ALLOW":
            self._event("write", "BLOCKED", reason="scope_" + assessment["decision"],
                        reasons=assessment["reasons"], target=str(target))
            return {"executed": False, "blocked": True, "reason": "scope_gate",
                    "scope": assessment, "sha256": before}
        if self.authorization_decision is not None:
            authz = self.authorization_decision
            status = authz.get("status") if isinstance(authz, Mapping) else str(authz)
            if status != "ALLOWED":
                self._event("write", "BLOCKED", reason="authorization_" + str(status))
                return {"executed": False, "blocked": True, "reason": "authorization_gate",
                        "authorization_status": status, "sha256": before}
        value = invoke()
        self._event("write", "COMMITTED", target=str(target), sha256=before)
        return {"executed": True, "blocked": False, "reason": "allowed",
                "sha256": before, "value": value}

    @staticmethod
    def declaration():
        return {
            "layer": "S2+",
            "is_os_sandbox": False,
            "bypass_note": "Direct open()/os writes outside this executor are NOT stopped.",
            "requirement": "Host must route all writes through this executor and set OS permissions.",
        }
