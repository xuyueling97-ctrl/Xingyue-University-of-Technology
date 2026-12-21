"""Capability index query, search and consistency verification.

Usage:
    python -B -m registry list [--type TYPE]
    python -B -m registry show <ID>
    python -B -m registry search <term> [<term> ...]
    python -B -m registry verify
    python -B -m registry write-doc      (regenerate capabilities.md from the JSON)

The JSON file is the source of truth; capabilities.md is a human-readable view
that `verify` requires to be in sync. `verify` checks structure and that every
declared location, module attribute, CLI subcommand and test path exists. It
does not execute the tools or prove any capability works.
"""

import argparse
import ast
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
INDEX_PATH = ROOT / "registry" / "capabilities.json"
DOC_PATH = ROOT / "registry" / "capabilities.md"
REQUIRED_FIELDS = ("id", "name", "type", "purpose", "module", "location", "entrypoint",
                   "inputs", "outputs", "parameters", "environment", "limitations",
                   "version", "status", "tests", "known_issues", "boundary")
TYPES = ("module", "cli", "skill", "standard", "template-set", "verification", "index")
CLI_COMMANDS = ("preflight", "verify-evidence", "handoff", "authorization", "environment", "budget")


def load_index(path=INDEX_PATH):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _local(path):
    try:
        resolved = path.resolve()
    except (ValueError, OSError, RuntimeError):
        return False
    return resolved.is_relative_to(ROOT.resolve()) and "历史版本" not in resolved.parts and resolved.exists()


def validate(entries):
    """Return a list of human-readable problems; empty means the index is consistent."""
    issues = []
    if not isinstance(entries, dict) or not isinstance(entries.get("entries"), list):
        return ["invalid_index_document"]
    if entries.get("schema_version") != "1.0":
        issues.append("schema_version_must_be_1.0")
    seen = set()
    for entry in entries["entries"]:
        if not isinstance(entry, dict):
            issues.append("entry_not_object")
            continue
        identifier = entry.get("id", "<missing-id>")
        if not isinstance(identifier, str) or not isinstance(entry.get("type"), str):
            issues.append("invalid_identifier_or_type")
            continue
        if identifier in seen:
            issues.append(f"duplicate_id:{identifier}")
        seen.add(identifier)
        for field in REQUIRED_FIELDS:
            if field not in entry:
                issues.append(f"missing_field:{identifier}:{field}")
            elif field == "known_issues":
                if not isinstance(entry[field], list) or any(
                        not isinstance(item, str) or not item.strip() for item in entry[field]):
                    issues.append(f"known_issues_must_be_list:{identifier}")
            elif field == "tests":
                pass  # validated with path existence below
            elif not isinstance(entry[field], str) or not entry[field].strip():
                issues.append(f"empty_field:{identifier}:{field}")
        if entry.get("type") not in TYPES:
            issues.append(f"invalid_type:{identifier}")
        location = entry.get("location")
        if isinstance(location, str) and not _local(ROOT / location):
            issues.append(f"location_missing:{identifier}:{location}")
        tests = entry.get("tests")
        if not isinstance(tests, list) or not tests or any(not isinstance(item, str) for item in tests):
            issues.append(f"tests_must_be_nonempty_list:{identifier}")
        else:
            for item in tests:
                path = ROOT / item.split("::")[0]
                if not _local(path) or not path.is_file():
                    issues.append(f"test_missing:{identifier}:{item}")
                elif "::" in item:
                    functions = {n.name for n in ast.walk(ast.parse(path.read_text("utf8")))
                                 if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
                    if item.split("::")[-1] not in functions:
                        issues.append(f"test_function_missing:{identifier}:{item}")
        module = entry.get("module")
        if isinstance(module, str) and module not in ("", "-"):
            name, _, attributes = module.partition(":")
            if (name != "registry.query" and not name.startswith("modules.")) or not _local(ROOT / (name.replace(".", "/") + ".py")):
                issues.append(f"module_unimportable:{identifier}:{name}")
                continue
            source = ROOT / (name.replace(".", "/") + ".py")
            try:
                symbols = {n.name for n in ast.parse(source.read_text("utf8")).body
                           if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
            except (SyntaxError, ValueError, OSError):
                issues.append(f"module_unreadable:{identifier}")
                continue
            for attribute in attributes.split(","):
                if attribute.strip() not in symbols:
                    issues.append(f"attribute_missing:{identifier}:{name}.{attribute.strip()}")
        entrypoint = entry.get("entrypoint")
        if isinstance(entrypoint, str) and entrypoint.startswith("python -B -m modules "):
            parts = entrypoint.split()
            if len(parts) < 5 or parts[3] != "modules" or parts[4] not in CLI_COMMANDS:
                issues.append(f"cli_subcommand_unknown:{identifier}")
        elif isinstance(entrypoint, str) and entrypoint.startswith("python -B -m registry ") and identifier != "REG-INDEX":
            issues.append(f"unexpected_registry_entrypoint:{identifier}")
    return issues


def search(entries, terms):
    words = [term.lower() for term in terms if term.strip()]
    hits = []
    for entry in entries["entries"]:
        haystack = json.dumps(entry, ensure_ascii=False).lower()
        if all(word in haystack for word in words):
            hits.append(entry)
    return hits


def render_markdown(entries):
    items = entries["entries"]
    lines = [
        "# AET V0.41 工具及能力索引（限定生效，FT14 BLOCKED）", "",
        "> 本文件由 `registry/capabilities.json` 生成；修改请改 JSON 后运行 "
        "`python -B -m registry write-doc`，`verify` 会检查两者一致。", "",
        f"schema_version：{entries.get('schema_version', 'UNKNOWN')} ｜ 条目数：{len(items)} ｜ "
        f"索引语义版本：{entries.get('index_version', 'UNKNOWN')}", "",
        "状态说明：`verified:l0+l1+l2` 有静态、单元与真实子进程证据；"
        "`verified:l1+l2` 有单元与真实子进程证据；`released:AUTHORIZED_FOR_TRIAL` 为文档 RELEASED、获准受控试用，运行验证与生产授权以条目字段为准；`draft:*` 为候选，未获验收或未真实加载；"
        "`candidate:*` 为规范候选稿，未正式生效。任何 `verified` 只覆盖已列出的测试，"
        "不替代独立验收（原则 P1、P7）。", "",
        "## 总表", "",
        "| ID | 类型 | 名称 | 状态 | 位置 | 入口 |",
        "|---|---|---|---|---|---|",
    ]
    for entry in items:
        cells = [entry["id"], entry["type"], entry["name"], entry["status"],
                 entry["location"], entry["entrypoint"].replace("|", "\\|")]
        lines.append("| " + " | ".join(cell.replace("\n", " ") for cell in cells) + " |")
    lines.extend(["", "## 条目明细", ""])
    for entry in items:
        lines.extend([f"### {entry['id']} — {entry['name']}", ""])
        for field in REQUIRED_FIELDS:
            value = entry[field]
            if isinstance(value, list):
                value = "；".join(str(item) for item in value) if value else "无"
            lines.append(f"- **{field}**：{value}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def write_doc(entries, path=DOC_PATH):
    Path(path).write_text(render_markdown(entries), encoding="utf-8", newline="\n")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -B -m registry")
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list", help="list entries")
    listing.add_argument("--type", choices=TYPES)
    show = commands.add_parser("show", help="show one entry as JSON")
    show.add_argument("id")
    find = commands.add_parser("search", help="search all fields for terms")
    find.add_argument("terms", nargs="+")
    commands.add_parser("verify", help="check index consistency against the workspace")
    commands.add_parser("write-doc", help="regenerate capabilities.md from the JSON")
    args = parser.parse_args(argv)
    try:
        entries = load_index()
        if args.command == "list":
            for entry in entries["entries"]:
                if args.type and entry["type"] != args.type:
                    continue
                print(f"{entry['id']}\t{entry['type']}\t{entry['status']}\t{entry['name']}")
            return 0
        if args.command == "show":
            for entry in entries["entries"]:
                if entry["id"] == args.id:
                    print(json.dumps(entry, ensure_ascii=False, indent=2))
                    return 0
            print(f"not found: {args.id}", file=sys.stderr)
            return 1
        if args.command == "search":
            for entry in search(entries, args.terms):
                print(f"{entry['id']}\t{entry['name']}\t{entry['purpose']}")
            return 0
        if args.command == "write-doc":
            write_doc(entries)
            print(f"wrote {DOC_PATH}")
            return 0
        issues = validate(entries)
        if DOC_PATH.exists():
            if DOC_PATH.read_text(encoding="utf-8") != render_markdown(entries):
                issues.append("capabilities_md_out_of_sync")
        else:
            issues.append("capabilities_md_missing")
        for issue in issues:
            print(f"[FAIL] {issue}")
        print(f"SUMMARY: entries={len(entries['entries'])} FAIL={len(issues)}")
        return 1 if issues else 0
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
