"""Persistent, single-owner task lifecycle with atomic whole-checkpoint replacement."""

from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
from hmac import compare_digest
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
import os


TRANSITIONS = {
    "NEW": {"PENDING_AUTHORIZATION", "RUNNING", "BLOCKED", "INTERRUPTED"},
    "PENDING_AUTHORIZATION": {"RUNNING", "BLOCKED", "CLOSED"},
    "RUNNING": {"PAUSED", "INTERRUPTED", "CLOSING", "BLOCKED", "COMPLETED", "FAILED"},
    "PAUSED": {"RUNNING", "INTERRUPTED", "CLOSING"},
    "INTERRUPTED": {"RUNNING", "CLOSING"},
    "CLOSING": {"COMPLETED", "BLOCKED", "FAILED", "PAUSED", "INTERRUPTED"},
    "BLOCKED": {"RUNNING", "CLOSING"},
    "COMPLETED": {"FROZEN", "CLOSED"},
    "FROZEN": {"ACCEPTED", "RUNNING", "CLOSED"},
    "ACCEPTED": {"EFFECTIVE", "CLOSED"},
    "EFFECTIVE": {"CLOSED"},
    "FAILED": {"CLOSED"},
    "CLOSED": set(),
}
WORK_STATES = {"PASS", "FAIL", "BLOCKED", "SKIP", "UNVERIFIED"}
# What each state does and does not claim. Construction finished (COMPLETED) is
# not acceptance (ACCEPTED) and neither is formal effect (EFFECTIVE).
STAGE_MEANING = {
    "NEW": "已创建，未申请授权",
    "PENDING_AUTHORIZATION": "等待正式授权，不得施工",
    "RUNNING": "执行中",
    "PAUSED": "暂停",
    "INTERRUPTED": "中断待恢复",
    "CLOSING": "收尾，仅允许收尾动作",
    "BLOCKED": "阻断，等待处理",
    "COMPLETED": "施工完成（施工方自检状态，不等于验收通过）",
    "FROZEN": "候选冻结，等待独立验收",
    "ACCEPTED": "独立验收通过（不等于正式生效）",
    "EFFECTIVE": "正式生效",
    "FAILED": "失败，不再继续",
    "CLOSED": "关闭归档",
}
_REASON_REQUIRED = {"BLOCKED", "INTERRUPTED", "FAILED", "PAUSED", "CLOSING", "ACCEPTED", "EFFECTIVE", "CLOSED"}


class CheckpointError(ValueError):
    """Unreadable, corrupt, or mismatched checkpoint."""


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))


def _timestamp():
    return datetime.now(timezone.utc).isoformat()


def _digest(state):
    return sha256(_json(state).encode("utf-8")).hexdigest()


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _valid_item(item):
    return (isinstance(item, dict) and item.get("status") in WORK_STATES
            and isinstance(item.get("evidence"), list) and all(map(_text, item["evidence"]))
            and (item["status"] != "PASS" or bool(item["evidence"]))
            and type(item.get("required")) is bool and isinstance(item.get("reason"), str))


def _valid_acceptance_event(entry, items):
    if (not isinstance(entry, dict) or not _text(entry.get("item_id"))
            or entry["item_id"] not in items or not _text(entry.get("time"))):
        return False
    if entry.get("action") == "record":
        return _valid_item(entry.get("result"))
    return (entry.get("action") == "reopen" and _text(entry.get("actor")) and _text(entry.get("reason"))
            and entry.get("previous_task_state") in TRANSITIONS and _valid_item(entry.get("previous"))
            and entry["previous"]["status"] == "PASS" and isinstance(entry.get("evidence"), list)
            and bool(entry["evidence"]) and all(map(_text, entry["evidence"])))


def _validate(data):
    states = {
        "schema_version": str, "task_id": str, "task_version": str, "state": str,
        "items": dict, "modified_files": list, "next_steps": list, "risks": list,
        "budget": dict, "stages": list, "updated_at": str,
    }
    if (not isinstance(data, dict) or any(not isinstance(data.get(key), kind) for key, kind in states.items())
            or data["schema_version"] != "1.0" or data["state"] not in TRANSITIONS
            or not all(_text(data[key]) for key in ("task_id", "task_version", "updated_at"))):
        raise CheckpointError("checkpoint_state_invalid")
    if not all(map(_valid_item, data["items"].values())):
        raise CheckpointError("checkpoint_item_invalid")
    history = data.get("acceptance_history", [])
    if not isinstance(history, list) or not all(_valid_acceptance_event(entry, data["items"]) for entry in history):
        raise CheckpointError("checkpoint_acceptance_history_invalid")
    if (data["state"] == "COMPLETED" and (
            not data["items"] or any(item["required"] and item["status"] != "PASS"
                                     for item in data["items"].values()))):
        raise CheckpointError("checkpoint_acceptance_incomplete")


def _read(path):
    try:
        envelope = json.loads(path.read_text(encoding="utf-8"))
        state, checksum = envelope["checkpoint"], envelope["sha256"]
        if not isinstance(checksum, str) or not compare_digest(checksum, _digest(state)):
            raise CheckpointError("checkpoint_integrity_failed")
        _validate(state)
        return state
    except CheckpointError:
        raise
    except (OSError, ValueError, TypeError, KeyError) as error:
        raise CheckpointError("checkpoint_unreadable") from error


class Lifecycle:
    def __init__(self, path, state, *, emit=None, saved=None, authorize_reopen=None):
        self.path = Path(path)
        if not self.path.is_absolute():
            raise ValueError("checkpoint requires an absolute path")
        if authorize_reopen is not None and not callable(authorize_reopen):
            raise ValueError("authorize_reopen must be callable")
        self._state, self._saved, self.emit = state, saved, emit
        self._authorize_reopen = authorize_reopen

    @property
    def state(self):
        return self._state["state"]

    @classmethod
    def create(cls, path, task_id, version, items, *, emit=None, authorize_reopen=None):
        """items maps each work ID to its required-for-acceptance flag."""
        if not items or any(not _text(key) or type(required) is not bool for key, required in items.items()):
            raise ValueError("explicit work items and required flags are needed")
        data = {
            "schema_version": "1.0", "task_id": task_id, "task_version": version,
            "state": "NEW", "items": {key: {"status": "UNVERIFIED", "required": required,
                                              "evidence": [], "reason": ""}
                                      for key, required in items.items()},
            "modified_files": [], "next_steps": [], "risks": [], "budget": {},
            "stages": [], "updated_at": _timestamp(),
        }
        life = cls(path, data, emit=emit, authorize_reopen=authorize_reopen)
        life._save(data)
        return life

    @classmethod
    def load(cls, path, task_id, version, *, emit=None, authorize_reopen=None):
        path = Path(path)
        if not path.is_absolute():
            raise ValueError("checkpoint requires an absolute path")
        state = _read(path)
        if state["task_id"] != task_id or state["task_version"] != version:
            raise CheckpointError("checkpoint_identity_mismatch")
        return cls(path, state, emit=emit, saved=_digest(state), authorize_reopen=authorize_reopen)

    def _save(self, updated):
        updated["updated_at"] = _timestamp()
        _validate(updated)
        digest = _digest(updated)
        payload = _json({"checkpoint": updated, "sha256": digest})
        if self._saved is None:
            if self.path.exists():
                raise CheckpointError("checkpoint_already_exists")
        else:
            self._require_current_checkpoint()
        temp = None
        try:
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent,
                                    prefix=".checkpoint-", delete=False) as stream:
                temp = Path(stream.name)
                stream.write(payload + "\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp, self.path)
        except OSError as error:
            raise CheckpointError("checkpoint_write_failed") from error
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)
        self._state, self._saved = updated, digest

    def _require_current_checkpoint(self):
        if _digest(_read(self.path)) != self._saved:
            raise CheckpointError("checkpoint_stale_writer")

    def _event(self, action, status, **details):
        if self.emit:
            self.emit(self._state["task_id"], action, status, **details)

    def _saved_result(self, result, *args, **details):
        try:
            self._event(*args, **details)
        except Exception:
            result["audit_status"] = "FAIL"
        return result

    def transition(self, target, *, reason=""):
        if not isinstance(target, str) or not isinstance(reason, str):
            return {"ok": False, "reason": "invalid_transition_input"}
        if target == self.state:
            if target == "COMPLETED":
                self._require_current_checkpoint()
            return {"ok": True, "reason": "already_in_state"}
        if target not in TRANSITIONS[self.state]:
            return {"ok": False, "reason": "illegal_transition"}
        if target == "COMPLETED" and any(item["required"] and item["status"] != "PASS"
                                         for item in self._state["items"].values()):
            return {"ok": False, "reason": "acceptance_incomplete"}
        if target in _REASON_REQUIRED and not _text(reason):
            return {"ok": False, "reason": "transition_reason_required"}
        updated = deepcopy(self._state)
        updated["state"] = target
        updated["stages"].append({"state": target, "reason": reason, "time": _timestamp()})
        self._save(updated)
        status = {"COMPLETED": "PASS", "FAILED": "FAIL", "BLOCKED": "BLOCKED"}.get(target, "UNVERIFIED")
        return self._saved_result({"ok": True, "reason": "transitioned"}, "lifecycle_transition", status, state=target, reason=reason)

    def resume(self):
        if self.state not in {"RUNNING", "PAUSED", "INTERRUPTED", "BLOCKED"}:
            return {"ok": False, "reason": "not_resumable"}
        return self.transition("RUNNING", reason="checkpoint_resume")

    def authorize(self, *, reason="authorization_recorded"):
        """Move a pending task into RUNNING; the record of who approved stays outside."""
        if self.state not in {"NEW", "PENDING_AUTHORIZATION"}:
            return {"ok": False, "reason": "not_awaiting_authorization"}
        return self.transition("RUNNING", reason=reason)

    def freeze(self, *, reason="candidate_frozen"):
        """Freeze a COMPLETED candidate for independent acceptance."""
        if self.state != "COMPLETED":
            return {"ok": False, "reason": "not_completed"}
        return self.transition("FROZEN", reason=reason)

    def accept(self, *, reason):
        """Record independent acceptance. The caller must hold that authority."""
        if self.state != "FROZEN":
            return {"ok": False, "reason": "not_frozen"}
        return self.transition("ACCEPTED", reason=reason)

    def make_effective(self, *, reason):
        """Record formal effect after acceptance; a separate decision from acceptance."""
        if self.state != "ACCEPTED":
            return {"ok": False, "reason": "not_accepted"}
        return self.transition("EFFECTIVE", reason=reason)

    def status_summary(self):
        """Report the axes separately so none is inferred from another."""
        state = self.state
        current = self._state["stages"][-2]["state"] if state == "CLOSED" else state
        seen = {current}
        return {
            "state": state, "meaning": STAGE_MEANING.get(state, ""),
            "work_complete": current in {"COMPLETED", "FROZEN", "ACCEPTED", "EFFECTIVE"},
            "candidate_frozen": bool(seen & {"FROZEN", "ACCEPTED", "EFFECTIVE"}),
            "acceptance_passed": bool(seen & {"ACCEPTED", "EFFECTIVE"}),
            "effective": "EFFECTIVE" in seen,
        }

    def record(self, item_id, status, *, evidence=(), reason=""):
        if self.state not in {"RUNNING", "CLOSING"}:
            return {"ok": False, "reason": "work_recording_closed"}
        if item_id not in self._state["items"] or status not in WORK_STATES or not isinstance(reason, str):
            return {"ok": False, "reason": "invalid_work_item"}
        if isinstance(evidence, str):
            return {"ok": False, "reason": "invalid_evidence"}
        evidence = list(evidence)
        if not all(map(_text, evidence)) or (status == "PASS" and not evidence):
            return {"ok": False, "reason": "valid_evidence_required"}
        if status in {"BLOCKED", "SKIP", "FAIL"} and not _text(reason):
            return {"ok": False, "reason": "work_reason_required"}
        old = self._state["items"][item_id]
        current = {**old, "status": status, "evidence": evidence, "reason": reason}
        if current == old:
            return {"ok": True, "reason": "already_recorded"}
        if old["status"] == "PASS":
            return {"ok": False, "reason": "accepted_item_is_frozen"}
        updated = deepcopy(self._state)
        updated["items"][item_id] = current
        history = updated.get("acceptance_history", [])
        if any(event["item_id"] == item_id for event in history):
            history.append({"action": "record", "item_id": item_id, "result": current, "time": _timestamp()})
        self._save(updated)
        return self._saved_result({"ok": True, "reason": "recorded"}, "acceptance_record", status, item_id=item_id, evidence=evidence, reason=reason)

    def reopen(self, item_id, *, actor, reason, evidence):
        """Atomically revoke a PASS when the host-provided authority approves the request."""
        if not all(map(_text, (item_id, actor, reason))) or not isinstance(evidence, (list, tuple)):
            return {"ok": False, "reason": "invalid_reopen_request"}
        if not evidence or not all(map(_text, evidence)):
            return {"ok": False, "reason": "valid_evidence_required"}
        item = self._state["items"].get(item_id)
        if item is None or item["status"] != "PASS" or self.state in {"NEW", "FAILED"}:
            return {"ok": False, "reason": "accepted_item_not_reopenable"}
        evidence = tuple(evidence)
        actor_context = {"task_id": self._state["task_id"], "task_version": self._state["task_version"],
                         "item_id": item_id, "actor": actor, "reason": reason, "evidence": evidence}
        previous_digest = self._saved
        try:
            approved = self._authorize_reopen is not None and self._authorize_reopen(**actor_context) is True
        except Exception:
            return {"ok": False, "reason": "reopen_authorization_unverified"}
        if not approved:
            return {"ok": False, "reason": "reopen_unauthorized"}
        if self._saved != previous_digest:
            raise CheckpointError("checkpoint_stale_writer")

        updated = deepcopy(self._state)
        time = _timestamp()
        updated.setdefault("acceptance_history", []).append({
            "action": "reopen", "item_id": item_id, "previous": deepcopy(item), "previous_task_state": self.state,
            "actor": actor, "reason": reason, "evidence": list(evidence), "time": time,
        })
        updated["items"][item_id] = {**item, "status": "UNVERIFIED", "evidence": [], "reason": reason}
        if self.state in {"COMPLETED", "FROZEN", "ACCEPTED", "EFFECTIVE", "CLOSED"}:
            updated["state"] = "RUNNING"
            updated["stages"].append({"state": "RUNNING", "reason": "acceptance_reopened", "time": time})
        self._save(updated)
        result = {"ok": True, "reason": "acceptance_reopened"}
        try:
            self._event("acceptance_reopened", "UNVERIFIED", item_id=item_id, actor=actor,
                        reason=reason, evidence=list(evidence), time=time, state=self.state)
        except Exception:
            # The checkpoint already contains the authoritative revocation and its evidence.
            result["audit_status"] = "FAIL"
        return result

    def checkpoint(self, *, modified_files=None, next_steps=None, risks=None, budget=None,
                   phase=None):
        updated = deepcopy(self._state)
        for name, value in (("modified_files", modified_files), ("next_steps", next_steps),
                            ("risks", risks), ("budget", budget)):
            if value is not None:
                updated[name] = deepcopy(value)
        if phase is not None:
            if not _text(phase):
                raise ValueError("phase must be a non-empty name")
            updated["stages"].append({
                "phase": phase, "time": _timestamp(), "state": self.state,
                "acceptance": {key: item["status"] for key, item in updated["items"].items()},
            })
        self._save(updated)
        return self._saved_result({"ok": True}, "checkpoint_saved", "PASS", state=self.state, phase=phase)

    def handoff(self):
        data = deepcopy(self._state)
        data["completed"] = [key for key, item in data["items"].items() if item["status"] == "PASS"]
        data["pending"] = [key for key, item in data["items"].items() if item["status"] != "PASS"]
        data["blocked"] = [key for key, item in data["items"].items() if item["status"] == "BLOCKED"]
        data["status_summary"] = self.status_summary()
        return data

    def render_handoff(self):
        data = self.handoff()
        lines = [f"# {data['task_id']} / {data['task_version']}", f"状态 {self.state}", ""]
        acceptance = []
        for entry in data.get("acceptance_history", []):
            if entry["action"] == "reopen":
                info = f"撤销 PASS {entry['actor']} {entry['reason']} {' / '.join(entry['evidence'])}"
            else:
                result = entry["result"]
                info = f"复验 {result['status']} {result['reason']} {' / '.join(result['evidence'])}"
            acceptance.append(f"{entry['item_id']} {entry['time']} {info}".strip())
        for title, entries in (
            ("已验收", data["completed"]), ("待验收", data["pending"]),
            ("工作事项与证据", [f"{key} {item['status']} {item['reason']} {' / '.join(item['evidence'])}".strip()
                             for key, item in data["items"].items()]),
            ("验收变更历史", acceptance),
            ("已修改文件", data["modified_files"]), ("风险与阻塞", data["risks"]),
            ("后续操作", data["next_steps"]), ("预算", [_json(data["budget"])]),
        ):
            lines.extend([f"## {title}", "", *[f"- {entry}" for entry in entries or ["无"]], ""])
        return "\n".join(lines)


def require_step(previous, plan, root):
    """A single linear candidate lifecycle. No acceptance or activation capability."""
    from hashlib import sha256
    from .environment import exact_path
    stages = ("prepare", "build", "verify", "freeze")
    index = len(previous)
    if index >= len(stages) or plan["stage"] != stages[index]:
        raise ValueError("illegal_transition")
    evidence = plan["evidence"]
    if not isinstance(evidence, dict) or not evidence:
        raise ValueError("evidence_missing")
    for relative, expected in evidence.items():
        path = exact_path(root, relative)
        if sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("evidence_changed")
    for i, result in enumerate(previous):
        if result["stage"] != stages[i] or evidence.get(result["target"]) != result["after"]:
            raise ValueError("prior_result_not_attested")


def recovery_disposition(intent, observed, *, independently_confirmed=False):
    """Classify only. No replay, settlement, removal or retry is performed here."""
    blocked = dict(automatic_retry=False, action="STOP_UNKNOWN", independent_release=True)
    if independently_confirmed is not True or not isinstance(intent, dict):
        return blocked
    expected, before = intent.get("expected"), intent.get("before")
    if not isinstance(expected,str) or len(expected) != 64 or expected == before or "before" not in intent:
        return blocked
    if observed == expected:
        return dict(blocked, action="AWAIT_AUTHORIZED_SETTLEMENT")
    if observed == before:
        return dict(blocked, action="REQUIRE_NEW_ADMISSION")
    return blocked
