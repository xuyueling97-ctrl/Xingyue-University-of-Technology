"""Candidate local file host. Only the dedicated A6 verification root is enabled."""
import hashlib
import json
import os
import time
from pathlib import Path

from .authorization import bind_action
from .environment import exact_path, file_identity
from .preflight import bound_preflight, validate_v2
from .call_guard import guarded_file_call
from .budget import Window
from .lifecycle import require_step, recovery_disposition
from .audit import OperationJournal

SANDBOX = Path(__file__).resolve().parents[1] / "_test_workspace/R2-AET-01/test_cases"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def admit(raw, policy, request, now):
    """The external host pins policy bytes. Requests cannot choose policy or clock."""
    root = Path(policy["root"])
    require(policy["mode"] == "candidate-test" and root.parent == SANDBOX
            and root.name.startswith("case-") and root.resolve() == root, "candidate_isolated")
    require(root.name not in ("case-main","case-fault","case-negative"), "historical_case")
    doc = json.loads(raw)
    task = validate_v2(doc, root=root)
    require(doc["simulation_only"] is False, "simulation_only")
    require(policy.get("approved_level") == task["task_level"], "risk_not_pinned")
    require(policy.get("original_level") == task.get("original_level",task["task_level"]), "risk_baseline")
    if policy["original_level"] > task["task_level"]:
        require(policy.get("principal_approval") == task["risk_change"]["approval_ref"]
                and policy.get("risk_change") == task["risk_change"], "downgrade_not_bound")
    require(policy.get("resources_verified") is True, "resources_unverified")
    for key in task.get("required_resources", []):
        value = policy.get("resources", {}).get(key)
        require(type(value) in (int,float) and 0 <= value < float("inf"), "unknown_resource")
    for key in ("tokens","cost_usd"):
        require(task["budget"].get(key,0) != "UNKNOWN", "unknown_budget")
    task_id = task["task_id"]
    require(set(request) == {"operation", "target", "text", "step"}, "request_shape")
    require(type(request["step"]) is int and request["step"] >= 0, "step")
    plan = policy["steps"][request["step"]]
    action, target = request["operation"], request["target"]
    data = request["text"].encode("utf8")
    require(len(data) <= 1048576 and digest(data) == plan["sha256"], "payload")
    require(target == plan["target"] and action == plan["operation"] and action in ("modify", "create"),
            "action_mismatch")
    require(target in task["outputs"] and action in task["permissions"]["allow"]
            and action not in task["permissions"]["deny"], "task_scope")
    require(task["permissions"]["owner"] == policy["owner"], "owner")
    require(task["permissions"]["deny"] == ["delete", "publish", "activate"], "unsupported_exclusions")
    require(all(c in [{"scope":"execution","key":"agents","operator":"==","value":1},
                      {"scope":"execution","key":"new_paid_cost","operator":"==","value":0}]
                and type(c["value"]) is int for c in task["constraints"]), "unsupported_constraint")
    path = exact_path(root, target)
    require(path.exists() == (action == "modify"), "existence_mismatch")
    identity = file_identity(path) if action == "modify" else None
    before = digest(path.read_bytes()) if identity is not None else None
    require(plan["before"] == before, "before_mismatch")
    require(target.split("/")[0].casefold() != "ledger", "control_target")
    require(plan["record"]["allowed_roots"] == [path.as_posix()], "nonexact_grant")
    require(plan["record"]["allowed_operations"] == [action], "operation_scope")
    require(plan["record"]["allowed_stages"] == [plan["stage"]], "stage_scope")
    for item in task["inputs"]:
        require(item.get("required") is True, "unsupported_input")
        src = exact_path(root, item["path"])
        require(src != path and digest(src.read_bytes()) == policy["inputs"][item["path"]], "input_changed")
    record = plan["record"]
    window = Window(record, task["budget"], now)
    window.check(now)
    for grant, anchor, operation, obj in (
        (record, plan["anchor"], action, path),
        (policy["audit_record"], policy["audit_anchor"], "create",
         exact_path(root, "ledger/%06d.intent" % request["step"])),
        (policy["audit_record"], policy["audit_anchor"], "create",
         exact_path(root, "ledger/%06d.result" % request["step"]))):
        require(all(grant[k] == record[k] for k in ("effective_at","deadline","budget_limit")), "split_window")
        bind_action(grant, anchor, task=task_id, digest=digest(raw), stage=plan["stage"],
                    operation=operation, target=obj, now=now, revoked=policy["revoked"])
    bound_preflight(doc, root=root, binding=record, now=now)
    return root, task_id, plan, path, before, data, window, identity


def execute(raw, policy_bytes, request):
    """Do not accept a trust pin or wall clock from the request."""
    try:
        pin = digest(policy_bytes)
        require(pin == os.environ.get("AET_HOST_POLICY_SHA256"), "host_pin_missing_or_changed")
        policy = json.loads(policy_bytes)
        root, task, plan, path, before, data, window, identity = admit(raw, policy, request, time.time())
        journal = OperationJournal(root / "ledger", pin, task)
        tail_source = os.environ.get("AET_HOST_TAIL")
        require(bool(tail_source), "external_tail_required")
        tail = json.loads(tail_source)
        previous = journal.replay(tail)
        index = request["step"]
        require(len(previous) == index, "sequence_or_replay")
        require_step(previous, plan, root)
        lease = window.reserve(previous, index, time.time())
    except Exception as exc:
        return {"status":"BLOCKED", "reason":str(exc), "executed":False, "audit":"NOT_STARTED"}
    try:
        window.check(time.time())
        intent = journal.begin(lease, plan, before, tail)
    except Exception as exc:
        return {"status":"STOPPED_UNKNOWN", "reason":str(exc), "executed":False,
                "audit":"INTENT_UNCONFIRMED", "effect":"NOT_STARTED", "automatic_retry":False}
    after = None
    try:
        def recheck():
            require(tail_source == os.environ.get("AET_HOST_TAIL"), "tail_changed")
            require(journal._path(index,"intent").read_bytes() == journal._encode(intent), "intent_changed")
            require(pin == os.environ.get("AET_HOST_POLICY_SHA256"), "policy_changed")
            current = admit(raw, policy, request, time.time())
            require(current[-1] == identity, "target_replaced")
            window.check(time.time())

        after = guarded_file_call(task, request["operation"], path, data, before, recheck,
                                  expected=identity, check_clock=lambda: window.check(time.time()))
        require(after == plan["sha256"], "after_mismatch")
        settlement = window.settle(lease, time.time())
        require(time.time() < window.end, "settlement_deadline")
        result, proposed = journal.commit(intent, after, settlement)
        return {"status":"COMMITTED", "result":result, "proposed_tail":proposed,
                "external_anchor_updated":False}
    except Exception as exc:
        return {"status":"STOPPED_UNKNOWN", "operation_id":intent["operation_id"], "reason":str(exc),
                "audit":"SETTLEMENT_UNCONFIRMED", "effect":"UNKNOWN" if after is None else "READ_BACK",
                "observed":after, "recovery":recovery_disposition(intent, after)}

