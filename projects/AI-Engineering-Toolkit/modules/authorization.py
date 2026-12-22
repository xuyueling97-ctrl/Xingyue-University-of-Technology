"""Read-only verification of task authorization records.

Adapted for AET V0.3 from the XUT-INFRA-P0-R1-AET-01 candidate ``aet/authz.py``
(record digest, independent anchor comparison, validity window, stage/operation
scope).  Deliberate differences from the source:

* verification only - importing a "trust root" and writing approval state is the
  job of the executive authority, not of a library call;
* no machine-bound state directory, identity or absolute historical path;
* paths resolve against the current working directory at check time;
* every negative outcome is a reason code, so callers can report UNKNOWN
  separately from DENIED.

This module cannot prove that an anchor came from an independent channel; an
absent anchor therefore yields UNVERIFIED, never ALLOWED.
"""

from collections.abc import Mapping
from hashlib import sha256
import hmac
import json
import os
import re

REQUIRED_FIELDS = (
    "task_id", "taskbook_digest", "authorization_ref", "effective_at", "deadline",
    "allowed_stages", "allowed_operations", "allowed_roots", "protected_objects",
    "budget_limit", "authorization_state",
)
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
STATUSES = ("ALLOWED", "DENIED", "UNVERIFIED")


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def _digest(value):
    return sha256(_canonical(value)).hexdigest()


def record_digest(record):
    """Digest of the record body, excluding ``authorization_digest`` itself."""
    if not isinstance(record, Mapping):
        raise ValueError("authorization record must be a mapping")
    body = {key: value for key, value in record.items() if key != "authorization_digest"}
    return _digest(body)


def _is_number(value):
    return type(value) in (int, float) and value == value and value not in (float("inf"), float("-inf"))


def _norm(path):
    return os.path.normcase(os.path.realpath(path))


def _within(target, root):
    try:
        return os.path.commonpath([_norm(target), _norm(root)]) == _norm(root)
    except ValueError:
        return False


# Exact host operation IDs. These describe non-recursive observations only.
READ_ONLY_OPERATIONS = frozenset({"read", "list", "stat", "inspect", "preflight", "list_dir", "list_directory"})


def approval_digest(text):
    """V0.42: SHA-256 digest of an approval text, for anchor binding."""
    return sha256(text.encode("utf-8")).hexdigest()


def approval_hmac(key, text):
    """V0.42: HMAC-SHA256 binding of approval text to a host-held key."""
    if isinstance(key, str):
        key = key.encode("utf-8")
    if not isinstance(key, (bytes, bytearray)) or not key:
        raise ValueError("approval_key must be a non-empty str or bytes")
    return hmac.new(bytes(key), text.encode("utf-8"), sha256).hexdigest()


def evaluate_authorization(record, anchor=None, *, now, stage=None, operation=None,
                           target=None, revocation=None, approval_key=None,
                           strict_approval=False):
    """Evaluate one authorization record at ``now`` (epoch seconds).

    Returns ``{"status", "reasons", "record_digest", "anchor_checked"}``.
    ``status`` is DENIED if any blocking reason exists, otherwise UNVERIFIED if
    the independent anchor or action context is missing, otherwise ALLOWED.

    V0.42 (DEF-01 fix): optional approval-text / HMAC binding. When ``approval_key``
    is supplied, the anchor must carry a matching ``approval_hmac`` over its
    ``approval_text``; when the anchor carries ``approval_text``, its digest must
    match the declared approval digests. ``strict_approval=True`` refuses to
    reach ALLOWED without a verifiable binding. All new parameters are opt-in so
    V0.41 callers keep their previous behaviour.
    """
    denied, unverified = [], []
    if not isinstance(record, Mapping):
        return {"status": "DENIED", "reasons": ["no_authorization_record"],
                "record_digest": None, "anchor_checked": False}
    if not _is_number(now):
        raise ValueError("now must be a finite epoch timestamp")
    for field in REQUIRED_FIELDS:
        if field not in record:
            denied.append(f"field_missing:{field}")
    if denied:
        return {"status": "DENIED", "reasons": denied, "record_digest": None, "anchor_checked": False}

    for field in ("task_id", "authorization_ref"):
        if not isinstance(record[field], str) or not record[field].strip():
            denied.append(f"field_invalid:{field}")
    if not isinstance(record["taskbook_digest"], str) or not _HEX64.fullmatch(record["taskbook_digest"]):
        denied.append("field_invalid:taskbook_digest")
    for field in ("allowed_stages", "allowed_operations", "allowed_roots"):
        value = record[field]
        if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
            denied.append(f"field_invalid:{field}")
        elif not value:
            denied.append(f"config_empty:{field}")
    if not isinstance(record["protected_objects"], list) or not all(
            isinstance(item, str) and item.strip() for item in record["protected_objects"]):
        denied.append("field_invalid:protected_objects")
    if not _is_number(record["budget_limit"]) or record["budget_limit"] <= 0:
        denied.append("field_invalid:budget_limit")
    if not isinstance(record["authorization_state"], str):
        denied.append("field_invalid:authorization_state")

    computed = record_digest(record)
    declared = record.get("authorization_digest")
    if not isinstance(declared, str) or not _HEX64.fullmatch(declared):
        denied.append("record_digest_missing")
    elif declared != computed:
        denied.append("record_digest_mismatch")

    anchor_checked = False
    if anchor is None:
        unverified.append("anchor_unverified")
    elif not isinstance(anchor, Mapping):
        denied.append("anchor_invalid")
    else:
        anchor_checked = True
        if not isinstance(anchor.get("authorization_digest"), str) or not _HEX64.fullmatch(
                anchor["authorization_digest"]):
            denied.append("anchor_invalid")
        elif anchor["authorization_digest"] != computed:
            denied.append("anchor_mismatch")
        if anchor.get("task_id") != record["task_id"]:
            denied.append("anchor_task_mismatch")
        if anchor.get("authorization_ref") != record["authorization_ref"]:
            denied.append("anchor_ref_mismatch")
        approval, approval_text = anchor.get("approval_sha256"), anchor.get("approval_text_sha256")
        if not (
                isinstance(approval, str) and approval == approval_text and _HEX64.fullmatch(approval)):
            denied.append("anchor_invalid")

        # V0.42 DEF-01 fix: bind approval digests to the real approval text and,
        # when a host-held key is supplied, to an HMAC. All checks are opt-in to
        # preserve V0.41 compatibility (no approval_text/key => old behaviour).
        raw_approval = anchor.get("approval_text")
        binding_verified = False
        if isinstance(raw_approval, str) and raw_approval:
            if approval_digest(raw_approval) != approval:
                denied.append("approval_text_mismatch")
            elif approval_key is not None:
                declared_hmac = anchor.get("approval_hmac")
                if not isinstance(declared_hmac, str) or not _HEX64.fullmatch(declared_hmac):
                    denied.append("approval_hmac_missing")
                elif not hmac.compare_digest(declared_hmac, approval_hmac(approval_key, raw_approval)):
                    denied.append("approval_hmac_mismatch")
                else:
                    binding_verified = True
            else:
                binding_verified = True
        elif approval_key is not None or strict_approval:
            denied.append("approval_text_missing")
        if strict_approval and not binding_verified:
            denied.append("approval_binding_unverified")

    if revocation is not None:
        if not isinstance(revocation, Mapping):
            denied.append("revocation_invalid")
        elif revocation.get("authorization_digest") == computed:
            denied.append("revoked:" + str(revocation.get("reason", "")))

    if record["authorization_state"] != "ACTIVE":
        denied.append("state_not_active:" + str(record["authorization_state"]))
    effective, deadline = record["effective_at"], record["deadline"]
    if not (_is_number(effective) and _is_number(deadline)) or deadline <= effective:
        denied.append("time_invalid")
    elif now < effective:
        denied.append("not_effective")
    elif now >= deadline:
        denied.append("expired")

    if stage is None or operation is None or target is None:
        unverified.append("operation_context_missing")
    if stage is not None:
        allowed = record["allowed_stages"]
        if not isinstance(allowed, list) or stage not in allowed:
            denied.append("stage_out_of_scope")
    if operation is not None:
        allowed = record["allowed_operations"]
        if not isinstance(allowed, list) or operation not in allowed:
            denied.append("operation_out_of_scope")
    if target is not None:
        if not isinstance(target, str) or not target.strip():
            denied.append("target_invalid")
        else:
            roots = record["allowed_roots"] if isinstance(record["allowed_roots"], list) else []
            if not any(isinstance(root, str) and root.strip() and _within(target, root) for root in roots):
                denied.append("target_outside_allowed_roots")
            protected = record["protected_objects"] if isinstance(record["protected_objects"], list) else []
            for item in protected:
                if not isinstance(item, str) or not item.strip():
                    continue  # invalid records already denied above
                if _within(target, item):
                    denied.append("protected_object")
                    break
                if _within(item, target) and (not isinstance(operation, str)
                                              or operation not in READ_ONLY_OPERATIONS):
                    denied.append("protected_ancestor")
                    break

    status = "DENIED" if denied else "UNVERIFIED" if unverified else "ALLOWED"
    return {"status": status, "reasons": [*denied, *unverified],
            "record_digest": computed, "anchor_checked": anchor_checked}


def bind_action(record, anchor, *, task, digest, stage, operation, target, now, revoked):
    """M07 does not select a target. The host supplies the actual resolved action."""
    if not isinstance(revoked, list) or record["authorization_ref"] in revoked:
        raise ValueError("revocation_unknown_or_revoked")
    if record["task_id"] != task or record["taskbook_digest"] != digest:
        raise ValueError("task_binding_mismatch")
    if not all(os.path.isabs(p) for p in record["allowed_roots"] + record["protected_objects"]):
        raise ValueError("relative_policy")
    from pathlib import Path
    if operation not in ("create", "modify") or not Path(target).is_absolute():
        raise ValueError("unsupported_effect")
    if not any(Path(item).as_posix() == Path(target).as_posix()
               and item.replace(chr(92), "/") == Path(target).as_posix()
               for item in record["allowed_roots"]):
        raise ValueError("exact_target_required")
    if not isinstance(revoked, list) or not all(isinstance(x, str) for x in revoked):
        raise ValueError("revocation_list_invalid")
    decision = evaluate_authorization(record, anchor, now=now, stage=stage,
                                      operation=operation, target=str(target))
    if decision["status"] != "ALLOWED" or not decision["anchor_checked"]:
        raise ValueError("M07:" + ",".join(decision["reasons"]))
    return decision["record_digest"]
