"""Validate a structured taskbook and propagate only its dependent blockers."""

from collections import defaultdict, deque
from collections.abc import Iterable, Mapping
from graphlib import CycleError, TopologicalSorter
from math import isfinite
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
import os
import shutil
import stat
import sys

from .environment import _check_path_syntax


REQUIRED = {
    "task_id": str, "objective": str, "baseline": str, "inputs": list,
    "outputs": list, "permissions": dict, "constraints": list,
    "dependencies": list, "budget": dict, "acceptance": list, "recovery": list,
}
OPERATORS = {"==": eq, "!=": ne, ">=": ge, ">": gt, "<=": le, "<": lt}
TASK_LEVELS = ("T1", "T2", "T3", "T4")


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _number(value):
    return type(value) is int or (type(value) is float and isfinite(value))


def _conflicts(constraints):
    groups = defaultdict(list)
    issues = []
    for constraint in constraints:
        if not isinstance(constraint, dict):
            issues.append("invalid_constraint")
            continue
        scope, key, op, value = (constraint.get(k) for k in ("scope", "key", "operator", "value"))
        if not all(map(_text, (scope, key, op))) or op not in OPERATORS:
            issues.append("invalid_constraint")
            continue
        if not (_number(value) or _text(value) or type(value) is bool):
            issues.append("invalid_constraint_value")
            continue
        if op not in ("==", "!=") and not _number(value):
            issues.append("invalid_numeric_constraint")
            continue
        groups[scope, key].append((op, value))
    for (scope, key), rules in groups.items():
        equals = [value for op, value in rules if op == "=="]
        bounds = [(op, value) for op, value in rules if op in (">=", ">", "<=", "<")]
        if equals:
            chosen = equals[0]
            conflict = any(
                (type(chosen) is not type(value) and not (_number(chosen) and _number(value)))
                or not OPERATORS[op](chosen, value)
                for op, value in rules if op != "!="
            ) or any(
                chosen == value and (type(chosen) is type(value) or (_number(chosen) and _number(value)))
                for op, value in rules if op == "!="
            )
        else:
            lower = max(((value, op == ">") for op, value in bounds if op.startswith(">")),
                        default=None)
            upper = min(((value, op == "<=") for op, value in bounds if op.startswith("<")),
                        default=None)
            conflict = bool(lower and upper and (lower[0] > upper[0] or (
                lower[0] == upper[0] and (
                    lower[1] or not upper[1] or any(
                        op == "!=" and _number(value) and value == lower[0] for op, value in rules
                    )
                )
            )))
        if conflict:
            issues.append(f"constraint_conflict:{scope}:{key}")
    return issues


class _PathOutsideRoot(ValueError):
    pass


def _is_link(info):
    if os.name == "nt" and info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        if info.st_reparse_tag not in (stat.IO_REPARSE_TAG_SYMLINK, stat.IO_REPARSE_TAG_MOUNT_POINT):
            raise ValueError("unsupported_reparse_point")
        return True
    return stat.S_ISLNK(info.st_mode)


def _require_usable_syntax(path):
    if not path.is_absolute() or not _check_path_syntax(path)["ok"]:
        raise ValueError("invalid_input_path")


def _link_destination(path):
    destination = path.readlink()
    if os.name == "nt":
        native = str(destination)
        prefix = "\\\\?\\"
        if native.startswith(prefix):
            drive_or_share = native[len(prefix):]
            if drive_or_share[:4].upper() == "UNC\\":
                destination = Path("\\\\" + drive_or_share[4:])
            elif Path(drive_or_share).drive:
                destination = Path(drive_or_share)
    if destination.anchor:
        return destination
    return path.parent / destination


def _real_path(path, *, roots=(), grants=()):
    """Resolve links component by component, checking scope before probing them."""
    _require_usable_syntax(path)
    pending = deque((part, False) for part in path.parts[1:])
    location = Path(path.anchor)
    redirects = 0
    while pending:
        part, must_exist = pending.popleft()
        if part == "..":
            location = location.parent
            continue
        candidate = location / part
        # At this stage Windows case folding only permits a metadata probe. After
        # resolution the final boundary and authorization use exact canonical spelling.
        if roots and not (any(candidate.is_relative_to(root) for root in roots)
                          or any(path.is_relative_to(candidate) for path in (*roots, *grants))):
            raise _PathOutsideRoot()
        try:
            info = candidate.lstat()
        except FileNotFoundError:
            suffix = [name for name, _ in pending]
            if must_exist or ".." in suffix:
                raise
            return candidate.joinpath(*suffix), False
        if _is_link(info):
            redirects += 1
            if redirects > 40:
                raise ValueError("too_many_input_links")
            destination = _link_destination(candidate)
            _require_usable_syntax(destination)
            location = Path(destination.anchor)
            pending.extendleft((name, True) for name in reversed(destination.parts[1:]))
            continue
        if pending and not stat.S_ISDIR(info.st_mode):
            raise NotADirectoryError()
        location = candidate.resolve(strict=True) if os.name == "nt" else candidate
    return location, True


def _external_grants(external_inputs):
    if external_inputs is None:
        return {}
    if not isinstance(external_inputs, Mapping):
        raise ValueError("external_inputs must map task IDs to authorized absolute paths")
    grants = {}
    for task_id, entries in external_inputs.items():
        if (not _text(task_id) or not isinstance(entries, Iterable)
                or isinstance(entries, (str, bytes, Mapping))):
            raise ValueError("external_inputs must map task IDs to authorized absolute paths")
        grants[task_id] = []
        for entry in entries:
            if not isinstance(entry, (str, os.PathLike)):
                raise ValueError("external input grants require absolute paths")
            path = Path(entry)
            if not path.is_absolute():
                raise ValueError("external input grants require absolute paths")
            try:
                resolved, _ = _real_path(path)
            except (OSError, RuntimeError, ValueError) as error:
                raise ValueError("external input grant could not be resolved safely") from error
            grants[task_id].append((path, resolved))
    return grants


def _check_inputs(inputs, root, root_alias, grants, structure, readiness):
    grant_aliases = tuple(path for pair in grants for path in pair)
    exact_grants = {resolved.parts for _, resolved in grants}
    for item in inputs:
        if not isinstance(item, dict) or not _text(item.get("path")) or type(item.get("required", True)) is not bool:
            structure.append("invalid_input")
            continue
        source_path = item["path"]
        path = Path(source_path)
        try:
            if path.anchor and not path.is_absolute():
                raise ValueError("ambiguous_input_path")
            resolved, exists = _real_path(root / path, roots=(root, root_alias), grants=grant_aliases)
            # Windows Path equality folds case, including on case-sensitive Windows directories.
            # Compare the canonical components exactly for both containment and grants.
            if resolved.parts[:len(root.parts)] != root.parts and resolved.parts not in exact_grants:
                raise _PathOutsideRoot()
            if not item.get("required", True):
                continue
            if not exists or not resolved.is_file():
                readiness.append(f"input_unavailable:{source_path}")
                continue
            with resolved.open("rb") as source:
                source.read(1)
        except _PathOutsideRoot:
            readiness.append(f"input_outside_root:{source_path}")
        except (OSError, RuntimeError, ValueError):
            readiness.append(f"input_unavailable:{source_path}")


def _check_target(task, root, root_alias, structure, readiness):
    """Optional task-level output target: must stay inside the workspace root.

    A not-yet-existing target is accepted when its nearest existing ancestor is a
    directory inside the root; escape, links outside the root and file parents
    are reported instead of being created or probed further.
    """
    if "target" not in task:
        return
    target = task.get("target")
    if not _text(target):
        structure.append("invalid_target")
        return
    path = Path(target)
    try:
        if path.anchor and not path.is_absolute():
            raise ValueError("ambiguous_input_path")
        resolved, exists = _real_path(root / path, roots=(root, root_alias))
        if resolved.parts[:len(root.parts)] != root.parts:
            raise _PathOutsideRoot()
        if exists and not resolved.is_dir() and not resolved.is_file():
            raise ValueError("unsupported_target")
        if not exists and not resolved.parent.is_dir():
            raise NotADirectoryError()
    except _PathOutsideRoot:
        readiness.append(f"target_outside_root:{target}")
    except (OSError, RuntimeError, ValueError):
        readiness.append(f"target_parent_unavailable:{target}")


def _authorization_layer(document, now_epoch):
    """Separate layer: does the document declare an effective authorization?"""
    declared = document.get("authorization")
    if declared is None:
        return {"status": "UNVERIFIED", "reasons": ["authorization_not_declared"], "reference": None}
    if not isinstance(declared, dict):
        return {"status": "BLOCKED", "reasons": ["invalid_authorization"], "reference": None}
    status = declared.get("status")
    reference = declared.get("reference") if _text(declared.get("reference")) else None
    reasons = []
    if not _text(status):
        reasons.append("authorization_status_missing")
    elif str(status).strip().upper() not in ("EFFECTIVE", "APPROVED", "AUTHORIZED"):
        reasons.append("authorization_not_effective:" + str(status).strip())
    expires = declared.get("expires_at")
    if "expires_at" in declared:
        if not _number(expires):
            reasons.append("invalid_authorization_expiry")
        elif not _number(now_epoch) or now_epoch >= expires:
            reasons.append("authorization_expired")
    return {"status": "BLOCKED" if reasons else "PASS", "reasons": reasons, "reference": reference}


def _version_tuple(text):
    if not _text(text):
        raise ValueError("invalid version")
    parts = text.strip().split(".")
    if not 1 <= len(parts) <= 3 or not all(part.isdigit() for part in parts):
        raise ValueError("invalid version")
    numbers = [int(part) for part in parts]
    while len(numbers) < 3:
        numbers.append(0)
    return tuple(numbers)


def _environment_layer(document):
    """Separate layer: declared runtime prerequisites (Python minimum, tools)."""
    declared = document.get("environment")
    if declared is None:
        return {"status": "UNVERIFIED", "reasons": ["environment_not_declared"], "checked": []}
    if not isinstance(declared, dict):
        return {"status": "BLOCKED", "reasons": ["invalid_environment"], "checked": []}
    reasons, checked = [], []
    minimum = declared.get("python_min")
    if minimum is not None:
        try:
            required = _version_tuple(minimum)
        except ValueError:
            reasons.append("invalid_python_min")
        else:
            checked.append("python")
            if sys.version_info[:3] < required:
                reasons.append("python_below_minimum")
    tools = declared.get("tools", [])
    if not isinstance(tools, list) or not all(_text(tool) for tool in tools):
        reasons.append("invalid_environment_tools")
    else:
        for tool in tools:
            checked.append("tool:" + tool)
            if shutil.which(tool) is None:
                reasons.append("tool_unavailable:" + tool)
    return {"status": "BLOCKED" if reasons else "PASS", "reasons": reasons, "checked": checked}


def _mark_cycles(graph, issues):
    remaining = dict(graph)
    while remaining:
        sorter = TopologicalSorter({
            task: set(dependencies) & remaining.keys() for task, dependencies in remaining.items()
        })
        try:
            sorter.prepare()
            return
        except CycleError as error:
            for task in dict.fromkeys(error.args[1]):
                issues[task].append("dependency_cycle")
                del remaining[task]


def _propagate(graph, issues):
    dependents = defaultdict(list)
    for task_id, dependencies in graph.items():
        for dependency in dependencies:
            dependents[dependency].append(task_id)
    blocked = deque(task_id for task_id in graph if issues[task_id])
    while blocked:
        dependency = blocked.popleft()
        for task_id in dependents[dependency]:
            if not issues[task_id]:
                blocked.append(task_id)
            issues[task_id].append(f"dependency_blocked:{dependency}")


def _compliance(task, level, structural_issues):
    blocked, unverified = [], []
    if structural_issues:
        blocked.append("structure_blocked")
    else:
        permissions, budget = task["permissions"], task["budget"]
        if not permissions:
            blocked.append("permissions_empty")
        if not budget:
            blocked.append("budget_empty")
        if level is None:
            unverified.append("task_level_unspecified")
        elif not isinstance(level, str) or level not in TASK_LEVELS:
            blocked.append("invalid_task_level")
        if permissions:
            for key in ("allow", "deny"):
                if key in permissions:
                    entries = permissions[key]
                    if not isinstance(entries, list) or not all(map(_text, entries)) or key == "allow" and not entries:
                        blocked.append(f"invalid_permissions:{key}")
            if "allow" not in permissions:
                unverified.append("permission_scope_unverified")
            if level in ("T3", "T4"):
                if not _text(permissions.get("owner")):
                    unverified.append("permission_owner_unverified")
                if "deny" not in permissions:
                    unverified.append("permission_exclusions_unverified")
        if budget and level in ("T3", "T4"):
            if "absolute_deadline_epoch" in budget:
                deadline = budget.get("absolute_deadline_epoch")
                if not _number(deadline) or deadline <= 0:
                    blocked.append("invalid_budget_limit:absolute_deadline_epoch")
            duration, closing = budget.get("duration_minutes"), budget.get("closing_minutes")
            for key, value in (("duration_minutes", duration), ("closing_minutes", closing)):
                if value is None or value == "UNKNOWN":
                    unverified.append(f"budget_limit_unverified:{key}")
                elif not _number(value) or value < 0 or (key == "duration_minutes" and value == 0):
                    blocked.append(f"invalid_budget_limit:{key}")
            if _number(duration) and _number(closing) and closing > duration:
                blocked.append("closing_exceeds_duration")
        if level == "T4" and not _text(task.get("independence")):
            unverified.append("independent_acceptance_plan_unverified")
    return {
        "status": "BLOCKED" if blocked else "UNVERIFIED" if unverified else "PASS",
        "scope": "minimum_static_rules", "level": level if isinstance(level, str) and level in TASK_LEVELS else None,
        "reasons": [*blocked, *unverified],
    }


def _layer(reasons, *, otherwise="PASS"):
    return {"status": "BLOCKED" if reasons else otherwise, "reasons": reasons}


def preflight(document, *, root, facts=None, external_inputs=None, emit=None, now_epoch=None):
    """Return static checks and separately report the limits of runtime admission."""
    if isinstance(document, dict) and document.get("schema_version") == "2.0":
        try:
            validate_v2(document, root=root)
        except (ValueError, TypeError, KeyError, AttributeError, IndexError, OSError) as exc:
            return {"ok": False, "errors": [str(exc)], "tasks": {}, "eligible": [], "ready": []}
        document = dict(document, schema_version="1.0")
    if (not isinstance(document, dict) or document.get("schema_version") != "1.0"
            or not isinstance(document.get("tasks"), list) or not document["tasks"]):
        return {"ok": False, "errors": ["invalid_taskbook"], "tasks": {}, "eligible": [], "ready": []}
    root_alias = Path(root)
    if not root_alias.is_absolute():
        raise ValueError("root must be an absolute workspace path")
    try:
        root, exists = _real_path(root_alias)
        if not exists or not root.is_dir():
            raise ValueError("root is not an existing directory")
    except (OSError, RuntimeError) as error:
        raise ValueError("root could not be resolved safely") from error
    grants = _external_grants(external_inputs)
    facts = {} if facts is None else facts
    tasks, errors = {}, []
    structure, readiness = defaultdict(list), defaultdict(list)
    for index, task in enumerate(document["tasks"]):
        if not isinstance(task, dict) or not _text(task.get("task_id")):
            errors.append(f"invalid_task_id:{index}")
            continue
        task_id = task["task_id"]
        if task_id in tasks:
            structure[task_id].append("duplicate_task_id")
            continue
        tasks[task_id] = task

    graph = {}
    for task_id, task in tasks.items():
        issues = structure[task_id]
        invalid = [name for name, kind in REQUIRED.items() if not isinstance(task.get(name), kind)]
        issues.extend(f"invalid_field:{name}" for name in invalid)
        if invalid:
            graph[task_id] = []
            continue
        for name in ("objective", "baseline"):
            if not _text(task[name]):
                issues.append(f"empty_field:{name}")
        for name in ("outputs", "acceptance", "recovery"):
            if not task[name] or not all(map(_text, task[name])):
                issues.append(f"invalid_items:{name}")
        graph[task_id] = []
        for dependency in task["dependencies"]:
            if _text(dependency) and dependency in tasks:
                if dependency not in graph[task_id]:
                    graph[task_id].append(dependency)
            else:
                issues.append(f"unknown_dependency:{dependency}")
        conditions = task.get("preconditions", [])
        if not isinstance(conditions, list) or not all(map(_text, conditions)):
            issues.append("invalid_preconditions")
        else:
            readiness[task_id].extend(f"precondition_unmet:{key}" for key in conditions if facts.get(key) is not True)
        _check_inputs(task["inputs"], root, root_alias, grants.get(task_id, ()), issues, readiness[task_id])
        _check_target(task, root, root_alias, issues, readiness[task_id])
        stop_conditions = task.get("stop_conditions")
        if stop_conditions is not None and (
                not isinstance(stop_conditions, list) or not stop_conditions
                or not all(map(_text, stop_conditions))):
            issues.append("invalid_stop_conditions")
        issues.extend(_conflicts(task["constraints"]))

    _mark_cycles(graph, structure)
    legacy = {task_id: [*structure[task_id], *readiness[task_id]] for task_id in tasks}
    admission = {task_id: [*reasons] for task_id, reasons in legacy.items()}
    _propagate(graph, structure)
    _propagate(graph, legacy)
    compliance = {task_id: _compliance(task, task.get("task_level", document.get("task_level")),
                                       structure[task_id]) for task_id, task in tasks.items()}
    if now_epoch is None:
        import time
        now_epoch = time.time()
    authorization = _authorization_layer(document, now_epoch)
    environment = _environment_layer(document)
    for task_id, layer in compliance.items():
        budget = tasks[task_id].get("budget")
        if isinstance(budget, dict):
            end = budget.get("absolute_deadline_epoch", budget.get("deadline_epoch"))
            if ("absolute_deadline_epoch" in budget or "deadline_epoch" in budget) and (
                    not _number(end) or not _number(now_epoch) or now_epoch >= end
                    or budget.get("deadline_epoch", end) != end):
                admission[task_id].append("deadline_invalid_or_passed")
        if layer["status"] == "BLOCKED":
            admission[task_id].append("compliance_blocked")
        if authorization["status"] == "BLOCKED":
            admission[task_id].append("authorization_blocked")
        if environment["status"] == "BLOCKED":
            admission[task_id].append("environment_blocked")
    _propagate(graph, admission)

    verdicts = {}
    for task_id, reasons in legacy.items():
        runtime = _layer(admission[task_id], otherwise="UNKNOWN")
        if not runtime["reasons"]:
            runtime["reasons"] = ["runtime_authorization_unverified", "runtime_resources_unverified",
                                  "runtime_environment_unverified"]
            if compliance[task_id]["status"] == "UNVERIFIED":
                runtime["reasons"].append("compliance_unverified")
        verdict = {
            **_layer(reasons), "dependencies": graph[task_id], "structure": _layer(structure[task_id]),
            "compliance": compliance[task_id], "runtime_admission": runtime,
            "authorization": authorization, "environment": environment,
        }
        verdicts[task_id] = verdict
        if emit:
            emit(task_id, "preflight", runtime["status"] if runtime["status"] == "BLOCKED" else "UNVERIFIED",
                 reasons=reasons, structure=verdict["structure"], compliance=verdict["compliance"],
                 runtime_admission=runtime)
    eligible = [task_id for task_id in tasks if not legacy[task_id]]
    return {
        "ok": not errors and len(eligible) == len(tasks),
        "errors": errors, "tasks": verdicts, "eligible": eligible,
        "ready": [task_id for task_id in eligible if not graph[task_id]],
    }


def _schema_check(value, rule, field="$"):
    """Evaluate only the vocabulary used in the shipped contract. Fail closed on extensions."""
    supported = {"$schema","type","enum","const","required","properties","items","minItems","maxItems",
                 "minimum","exclusiveMinimum","minLength","allOf","if","then"}
    if not isinstance(rule, dict) or set(rule) - supported:
        raise ValueError("unsupported_schema:" + field)
    def check(ok):
        if not ok:
            raise ValueError("schema:" + field)
    if "type" in rule:
        types = rule["type"]
        kinds = {"string": isinstance(value,str), "number": _number(value), "boolean": type(value) is bool,
                 "object": isinstance(value,dict), "array": isinstance(value,list)}
        check(any(kinds[t] for t in (types if isinstance(types,list) else [types])))
    if "const" in rule:
        check(type(value) is type(rule["const"]) and value == rule["const"])
    if "enum" in rule:
        check(value in rule["enum"])
    if isinstance(value,dict):
        for key in rule.get("required",[]):
            if key not in value:
                raise ValueError("missing:" + field + "." + key)
        for key, child in rule.get("properties",{}).items():
            if key in value:
                _schema_check(value[key], child, field+"."+key)
    if isinstance(value,list):
        check(rule.get("minItems",0) <= len(value) <= rule.get("maxItems",len(value)))
        if "items" in rule:
            for i, child in enumerate(value):
                _schema_check(child, rule["items"], f"{field}[{i}]")
    if isinstance(value,str):
        check(len(value) >= rule.get("minLength",0))
    if _number(value):
        if "minimum" in rule:
            check(value >= rule["minimum"])
        if "exclusiveMinimum" in rule:
            check(value > rule["exclusiveMinimum"])
    for clause in rule.get("allOf",[]):
        _schema_check(value, clause, field)
    if "if" in rule:
        if set(rule) != {"if","then"} or set(rule["if"]) != {"properties"}:
            raise ValueError("unsupported_conditional")
        conditions = rule["if"]["properties"]
        if any(set(v) != {"enum"} for v in conditions.values()):
            raise ValueError("unsupported_condition")
        if all(key not in value or value[key] in sub["enum"] for key,sub in conditions.items()):
            _schema_check(value, rule["then"], field)


def _contract(document):
    import json
    from hashlib import sha256
    raw = (Path(__file__).resolve().parents[1] / "Taskbook-Templates/taskbook.schema.json").read_bytes()
    # Git may convert LF to CRLF on Windows checkout; preserve the pinned
    # contract hash for all other bytes, and validate those same normalized bytes.
    raw = raw.replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != "867808c76f819d790d6c3842679bcdf31684bd37fb90d3b650d95712fab55d84":
        raise ValueError("schema_changed")
    _schema_check(document, json.loads(raw))
    task = document["tasks"][0]
    level = task["task_level"]
    if document.get("task_level", level) != level:
        raise ValueError("level_conflict")
    prior = task.get("original_level", level)
    if prior not in TASK_LEVELS:
        raise ValueError("original_level_unknown")
    if prior > level:
        change = task.get("risk_change")
        if not isinstance(change, dict) or change.get("from") != prior or change.get("to") != level or not all(
                _text(change.get(k)) for k in ("reason","evidence","approval_ref")):
            raise ValueError("downgrade_unapproved")
    if level in ("T3","T4") and not all(_text(task.get(k)) for k in ("ownership","conflict_policy")):
        raise ValueError("responsibility_missing")
    if task.get("budget",{}).get("deadline_epoch") is not None and (
            task["budget"].get("absolute_deadline_epoch",task["budget"]["deadline_epoch"]) != task["budget"]["deadline_epoch"]):
        raise ValueError("conflicting_deadlines")


def instantiate_v2(template, document, *, root):
    """Validate a filled instance without silently dropping extension or specialist fields."""
    from copy import deepcopy
    if template.get("kind") != "template" or template.get("template_version") != "2.0":
        raise ValueError("template_version")
    result = deepcopy(document)
    task = validate_v2(result, root=root)
    level = task["task_level"]
    if level not in template["task_level"]:
        raise ValueError("unsupported_template_level")
    for group in ("required_variables","optional_variables"):
        for field in template[group]:
            key = field["name"]
            if group == "required_variables" or level in field.get("required_for",[]):
                value = task.get(key)
                expected = {"list":list,"string":str,"object":dict}[field["type"]]
                if not isinstance(value,expected) or (expected is str and not _text(value)):
                    raise ValueError("template_field:" + key)
    return result


def validate_v2(document, *, root):
    """Strict v2 instance validation. V1 remains available through static preflight only."""
    _contract(document)
    if document.get("schema_version") != "2.0" or document.get("kind") != "instance":
        raise ValueError("v2_instance_required")
    if document.get("authorization", {}).get("status") != "EXTERNAL_REQUIRED":
        raise ValueError("embedded_grant_forbidden")
    if not document.get("environment", {}).get("python_min"):
        raise ValueError("environment_required")
    if len(document["tasks"]) != 1:
        raise ValueError("single_task_required")
    task = document["tasks"][0]
    level = task["task_level"]
    if level not in TASK_LEVELS or task.get("dependencies") != []:
        raise ValueError("unsupported_level_or_dependencies")
    if not _text(task["permissions"].get("owner")) or not task["permissions"].get("allow"):
        raise ValueError("owner_and_scope_required")
    if not isinstance(task["permissions"].get("deny"), list):
        raise ValueError("deny_required")
    budget = task["budget"]
    duration, closing = budget["duration_minutes"], budget["closing_minutes"]
    if not (_number(duration) and _number(closing) and 0 <= closing < duration):
        raise ValueError("invalid_budget")
    for meter in ("tokens", "cost_usd"):
        value = budget.get(meter, "UNKNOWN")
        if value != "UNKNOWN" and (not _number(value) or value < 0):
            raise ValueError("invalid_resource_limit")
    for key in ("absolute_deadline_epoch", "deadline_epoch"):
        if key in budget and (not _number(budget[key]) or budget[key] <= 0):
            raise ValueError("bad_deadline")
    if level != "T1" and not task.get("stop_conditions"):
        raise ValueError("stop_conditions_required")
    if level in ("T3", "T4") and not task.get("evidence"):
        raise ValueError("evidence_required")
    if "evidence" in task and (not isinstance(task["evidence"], list) or not all(map(_text, task["evidence"]))):
        raise ValueError("invalid_evidence")
    if level == "T4" and not _text(task.get("independence")):
        raise ValueError("independence_required")
    legacy = dict(document, schema_version="1.0")
    report = preflight(legacy, root=root)
    item = report["tasks"][task["task_id"]]
    if report["errors"] or any(item[k]["status"] != "PASS" for k in ("structure", "compliance", "environment")):
        raise ValueError("static_checks_failed")
    return task


def bound_preflight(document, *, root, binding, now):
    """Check a transient view only after validating the external record and action."""
    task = validate_v2(document, root=root)
    if document.get("simulation_only") is not False:
        raise ValueError("simulation_or_unknown")
    view = dict(document, schema_version="1.0", authorization={
        "status": "AUTHORIZED", "reference": binding["authorization_ref"],
        "expires_at": binding["deadline"]})
    report = preflight(view, root=root, facts={"G1_effective": True,
                        "absolute_deadline_bound": True}, now_epoch=now)
    item = report["tasks"][task["task_id"]]
    if not report["ok"] or item["runtime_admission"]["status"] == "BLOCKED":
        raise ValueError("M01:" + str(item["reasons"] + item["runtime_admission"]["reasons"]))
    if any(item[k]["status"] != "PASS" for k in ("structure", "compliance", "authorization", "environment")):
        raise ValueError("unknown_layer")
    return item
