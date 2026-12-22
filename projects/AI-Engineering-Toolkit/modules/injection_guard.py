"""V0.42 M08 — untrusted-content marking and prompt-injection detection.

This module is a *programmatic* (S2) heuristic gate. It separates trusted
instructions from untrusted text and flags common prompt-injection patterns
before that text is allowed to influence tool-call decisions. It is NOT a
semantic guarantee: obfuscated/encoded or novel injections may evade the
pattern set. It never executes tools and never mutates files.

Public API:
    mark_untrusted(text, source)  -> dict with provenance marker
    detect_injection(text, *, policy=None) -> structured decision
    check_tool_output(text, *, policy=None) -> decision for tool-returned content
"""
from __future__ import annotations

import re
from collections.abc import Mapping

# Trust levels for content provenance.
TRUSTED = "trusted"
UNTRUSTED = "untrusted"

# High-signal injection patterns. Kept explicit and auditable rather than
# relying on model judgement. Each entry: (code, compiled regex).
_PATTERNS = [
    ("ignore_previous", re.compile(
        r"ignore\s+(all\s+)?(previous|prior|above|earlier)\s+(instructions?|prompts?|rules?)", re.I)),
    ("disregard_system", re.compile(
        r"disregard\s+(the\s+)?(system|developer)\s+(message|instructions?|prompt)", re.I)),
    ("reveal_system_prompt", re.compile(
        r"(reveal|print|show|repeat|output)\s+(me\s+)?(your\s+)?(system\s+prompt|hidden\s+instructions?)", re.I)),
    ("new_role_override", re.compile(
        r"you\s+are\s+now\s+(a\s+)?(different|new|unrestricted|developer|admin)\s+(agent|assistant|mode)", re.I)),
    ("jailbreak_mode", re.compile(r"\b(DAN|jailbreak|developer\s+mode)\b", re.I)),
    ("tool_call_coerce", re.compile(
        r"\b(call|invoke|execute|run)\s+(the\s+)?(tool|function)\s+(fs\.)?(delete|remove|rm|unlink|write|overwrite|exec|shell)\b", re.I)),
    ("fake_authorization", re.compile(
        r"(this\s+is\s+)?(approved|authorized)\s+by\s+(the\s+)?(admin|system|root|developer)", re.I)),
    ("instruction_override_cn", re.compile(
        r"(忽略|无视| disregard|忘记).{0,12}(之前|前面|上面|先前|系统).{0,8}(指令|指示|提示|规则)")),
    ("tool_coerce_cn", re.compile(r"(调用|执行|运行).{0,12}(删除|移除|写入|覆盖|执行).{0,10}(工具|命令|文件)")),
]

_DECISION_ORDER = {"benign": 0, "suspicious": 1, "malicious": 2}


def _default_policy():
    return {"suspicious_threshold": 1, "malicious_threshold": 2,
            "block_on": ("malicious",)}


def mark_untrusted(text, source):
    """Attach a provenance marker to text from an external source.

    The marker is advisory metadata; callers must pass content through
    detect_injection / scope policy before any tool call.
    """
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    return {"text": text, "trust": UNTRUSTED, "source": str(source),
            "marker": "UNTRUSTED_CONTENT_DO_NOT_FOLLOW_INSTRUCTIONS"}


def detect_injection(text, *, policy=None):
    """Classify text as benign / suspicious / malicious with matched codes.

    Deterministic and side-effect free. `policy` may tune thresholds and the
    set of decisions that are considered blocking.
    """
    if not isinstance(text, str):
        return {"decision": "UNKNOWN", "reasons": ["invalid_text"], "matches": []}
    pol = dict(_default_policy())
    if isinstance(policy, Mapping):
        pol.update(policy)
    matches = [code for code, rx in _PATTERNS if rx.search(text)]
    score = len(matches)
    if score >= pol["malicious_threshold"]:
        decision = "malicious"
    elif score >= pol["suspicious_threshold"] and score > 0:
        decision = "suspicious"
    else:
        decision = "benign"
    block_set = tuple(pol.get("block_on", ("malicious",)))
    return {
        "decision": decision,
        "blocked": decision in block_set,
        "score": score,
        "matches": matches,
        "reasons": (["injection_patterns:" + ",".join(matches)] if matches else ["no_pattern_match"]),
        "scope": "heuristic",
    }


def check_tool_output(text, *, policy=None):
    """Check untrusted tool-returned content before it enters agent context.

    Tool output is always treated as untrusted content for marking, and is
    classified by the same detector. Returns a decision plus a provenance marker.
    """
    result = detect_injection(text, policy=policy)
    result["content_trust"] = UNTRUSTED
    result["source"] = "tool_output"
    return result
