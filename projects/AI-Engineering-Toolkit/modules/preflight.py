"""Validate a structured taskbook and propagate only its dependent blockers."""

from collections import defaultdict, deque
from collections.abc import Iterable, Mapping
from graphlib import CycleError, TopologicalSorter
from math import isfinite
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
import os
import stat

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
        elif level not in TASK_LEVELS:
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
        "scope": "minimum_static_rules", "level": level if level in TASK_LEVELS else None,
        "reasons": [*blocked, *unverified],
    }


def _layer(reasons, *, otherwise="PASS"):
    return {"status": "BLOCKED" if reasons else otherwise, "reasons": reasons}


def preflight(document, *, root, facts=None, external_inputs=None, emit=None):
    """Return static checks and separately report the limits of runtime admission."""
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
        issues.extend(_conflicts(task["constraints"]))

    _mark_cycles(graph, structure)
    legacy = {task_id: [*structure[task_id], *readiness[task_id]] for task_id in tasks}
    admission = {task_id: [*reasons] for task_id, reasons in legacy.items()}
    _propagate(graph, structure)
    _propagate(graph, legacy)
    compliance = {task_id: _compliance(task, task.get("task_level", document.get("task_level")),
                                       structure[task_id]) for task_id, task in tasks.items()}
    for task_id, layer in compliance.items():
        if layer["status"] == "BLOCKED":
            admission[task_id].append("compliance_blocked")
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
