# -*- coding: utf-8 -*-
"""AET V0.41 L0 静态骨架与一致性自检。

用法:
    python -B verification/check_toolkit.py [--root DIR]

输出: 每项一行 [OK]/[FAIL]/[WARN]；末行 SUMMARY: PASS=x FAIL=y WARN=z；
仅当 FAIL==0 时退出码为 0。WARN 不影响退出码。

本脚本只做静态检查（L0）。通过只表示骨架、版本标注、模板/元数据与索引在
静态层面一致，不代表任何功能可用，也不等于 L1/L2 或独立验收（原则 P1、P7）。
"""

import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED_FILES = ("README.md", "STATE.md", "CHANGELOG.md")
REQUIRED_DIRS = ("modules", "skills", "docs", "templates", "Taskbook-Standard",
                 "Taskbook-Templates", "registry", "verification", "tests", "examples",
                 "case-studies", "_admin")
SKILLS = ("external-tool-discovery", "local-app-lifecycle", "multi-agent-development",
          "project-handoff", "release-readiness", "safe-data-management", "software-acceptance")
PRINCIPLE_TOTAL = 18
CONTRACT_FIELDS = ("task_id", "objective", "baseline", "inputs", "outputs", "permissions",
                   "constraints", "dependencies", "budget", "acceptance", "recovery")
CANONICAL_DOCS = ("docs/engineering-principles.md", "docs/acceptance-spec.md",
                  "docs/skill-authoring-spec.md")
INHERITED_DOCS = ("docs/engineering-principles_V0.2.3_继承原文.md",
                  "docs/acceptance-spec_V0.2.3_继承原文.md",
                  "docs/README_V0.2.3_继承原文.md")
SKILL_VERSION = "0.4.1"  # V0.43 授权建设：七项 Skills 集合 V0.4.1（运行仍 UNVERIFIED）
BASELINE = "0.3.2"  # 历史基线与继承模板版本
CANDIDATE = "0.4.1rc1"  # archived FT18 fixture
RELEASE = "0.4.1"
RELEASE_CANDIDATE = "0.4.2"  # V0.42 EFFECTIVE 基线
V043_CANDIDATE = "0.4.3"      # V0.43 授权建设候选（未生效，待独立验收与行政裁决）


def check_v2_standard(text, checklist):
    issues = []
    for term in ["编写规范 V2.0", "simulation_only", "EXTERNAL_REQUIRED", "ownership",
                 "conflict_policy", "risk_change", "校长", "instantiate_v2", "UNKNOWN",
                 "T1", "T2", "T3", "T4", *["AC%02d" % i for i in range(1,7)]]:
        if term not in text:
            issues.append("V2.0缺少" + term)
    for term in ["检查清单 V2.0", "simulation_only", "risk_change", "独立验收", "收尾"]:
        if term not in checklist:
            issues.append("清单缺少" + term)
    return issues


def _machine_versions(source):
    import ast
    values = [node.value.value for node in ast.parse(source).body
              if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant)
              and any(isinstance(t, ast.Name) and t.id == "__version__" for t in node.targets)]
    return values


def candidate_version_ok(source, state):
    values = _machine_versions(source)
    header = state.split("---", 1)[0]
    return (values == [CANDIDATE] and CANDIDATE in header and "V0.41" in header
            and "V0.3.2" in header and "禁止正式调用" in header)

STALE_PATTERNS = (
    re.compile(r"__version__\s*=\s*['\"]0\.[12]\b"),
    re.compile(r"(?m)^version:\s*0\.[12]\b"),
    re.compile(r"模板版本：0\.2\."),
)
LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


class Report:
    def __init__(self):
        self.items = []

    def add(self, level, code, message):
        self.items.append((level, code, message))

    def check(self, code, condition, ok_message, fail_message, warn=False):
        if condition:
            self.add("OK", code, ok_message)
        else:
            self.add("WARN" if warn else "FAIL", code, fail_message)

    def summary(self):
        counts = {"OK": 0, "FAIL": 0, "WARN": 0}
        for level, _, _ in self.items:
            counts[level] += 1
        return counts


def _read(path):
    return path.read_text(encoding="utf-8")


def _frontmatter(text):
    if not text.startswith("---\n"):
        return {}
    block = text.split("---\n", 2)[1]
    data = {}
    for line in block.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            data[key.strip()] = value.strip()
    return data


def _resolve_links(path, text):
    broken = []
    for target in LINK.findall(text):
        target = target.strip()
        if not target or target.startswith(("http://", "https://", "mailto:", "#", "file:")):
            continue
        target = target.split("#", 1)[0]
        if not target:
            continue
        if not (path.parent / target).resolve().exists():
            broken.append(target)
    return broken


def run_checks(root):
    report = Report()
    root = Path(root).resolve()

    missing = [name for name in REQUIRED_FILES if not (root / name).is_file()]
    report.check("C01", not missing, "根目录必需文件齐全", f"缺少根文件: {', '.join(missing)}")
    missing_dirs = [name for name in REQUIRED_DIRS if not (root / name).is_dir()]
    report.check("C02", not missing_dirs, "必需目录齐全", f"缺少目录: {', '.join(missing_dirs)}")

    missing_docs = [name for name in (*CANONICAL_DOCS, *INHERITED_DOCS) if not (root / name).is_file()]
    report.check("C03", not missing_docs, "规范文档与 V0.2.3 继承原文存在",
                 f"缺少文档: {', '.join(missing_docs)}")

    principles = _read(root / "docs/engineering-principles.md") if (root / "docs/engineering-principles.md").is_file() else ""
    found = {int(number) for number in re.findall(r"(?m)^### P(\d+)\b", principles)}
    report.check("C04", found >= set(range(1, PRINCIPLE_TOTAL + 1)),
                 f"工程原则 P1–P{PRINCIPLE_TOTAL} 齐全",
                 f"原则编号缺失: {sorted(set(range(1, PRINCIPLE_TOTAL + 1)) - found)}")

    skill_problems, link_problems = [], []
    for slug in SKILLS:
        path = root / "skills" / slug / "SKILL.md"
        if not path.is_file():
            skill_problems.append(f"{slug}:missing")
            continue
        text = _read(path)
        meta = _frontmatter(text)
        if meta.get("name") != slug:
            skill_problems.append(f"{slug}:name")
        if meta.get("version") != SKILL_VERSION:
            skill_problems.append(f"{slug}:version={meta.get('version')}")
        if meta.get("status") != "released":
            skill_problems.append(f"{slug}:status={meta.get('status')}")
        if meta.get("trial_authorization") != "AUTHORIZED_FOR_TRIAL":
            skill_problems.append(f"{slug}:trial_authorization={meta.get('trial_authorization')}")
        for needle in ("状态：正式开放试用", "AUTHORIZED_FOR_TRIAL", "UNVERIFIED", "NOT_AUTHORIZED",
                       "## V0.4 执行契约与工具索引（有限生效）", "## 变更记录",
                       "### L-A", "### L-B", "### L-C", "### L-D"):
            if needle not in text:
                skill_problems.append(f"{slug}:missing:{needle}")
        link_problems.extend(f"{slug}:{target}" for target in _resolve_links(path, text))
    report.check("C05", not skill_problems, "七项 Skill 结构、版本与标注合规",
                 f"Skill 问题: {', '.join(skill_problems)}")
    report.check("C06", not link_problems, "Skill 相对引用全部可达", f"失效引用: {', '.join(link_problems)}")

    template_files = sorted(path for path in (root / "templates").glob("*.md") if path.name != "README.md")
    bad_templates = [path.name for path in template_files if "模板版本：0.3.2" not in _read(path)]
    skill_template = root / "templates/skill-template/SKILL.md"
    if not skill_template.is_file() or "version: 0.3.2" not in _read(skill_template):
        bad_templates.append("skill-template/SKILL.md")
    report.check("C07", len(template_files) + 1 == 9 and not bad_templates,
                 "九份工程模板及 0.3.2 版本标注存在",
                 f"模板数={len(template_files) + 1}，版本标注异常: {bad_templates}")

    standard = root / "Taskbook-Standard/AI Agent 工程任务书编写规范 V1.1.md"
    standard_problems = []
    if not standard.is_file():
        standard_problems.append("V1.1规范缺失")
    else:
        text = _read(standard)
        standard_problems.extend(f"field:{name}" for name in CONTRACT_FIELDS if name not in text)
        if "分级" not in text:
            standard_problems.append("缺分级写法")
        contract = re.search(r"^`(\{\"schema_version\".*\})`$", text, re.MULTILINE)
        if not contract:
            standard_problems.append("契约示例缺失")
        else:
            try:
                if "tasks" not in json.loads(contract.group(1)):
                    standard_problems.append("契约示例无 tasks")
            except ValueError:
                standard_problems.append("契约示例不可解析")
    if not (root / "Taskbook-Standard/任务书发布前检查清单 V1.1.md").is_file():
        standard_problems.append("V1.1清单缺失")
    if not ((root / "Taskbook-Standard/AI Agent 工程任务书编写规范 V1.0.md").is_file()
            and (root / "Taskbook-Standard/AI Agent 工程任务书编写规范 V1.0.docx").is_file()):
        standard_problems.append("V1.0原文缺失")
    try:
        standard_problems.extend(check_v2_standard(
            _read(root / "Taskbook-Standard/AI Agent 工程任务书编写规范 V2.0.md"),
            _read(root / "Taskbook-Standard/任务书发布前检查清单 V2.0.md")))
    except (OSError, UnicodeError):
        standard_problems.append("V2.0文件不可读")
    v21_std = root / "Taskbook-Standard/AI Agent 工程任务书编写规范 V2.1.md"
    v21_list = root / "Taskbook-Standard/任务书发布前检查清单 V2.1.md"
    if not v21_std.is_file():
        standard_problems.append("V2.1规范身份文件缺失")
    else:
        v21_text = _read(v21_std)
        for term in ("V2.1", "人工执行授权", "EXTERNAL_REQUIRED", "handoff_duty", "T1", "T2", "T3", "T4"):
            if term not in v21_text:
                standard_problems.append("V2.1规范缺少:" + term)
    if not v21_list.is_file() or "V2.1" not in _read(v21_list):
        standard_problems.append("V2.1清单缺失")
    report.check("C08", not standard_problems, "规范 V2.0 与 V2.1 权威兼容增量及历史 V1.1、V1.0 检查通过",
                 f"任务书规范问题: {', '.join(standard_problems)}")

    tpl_problems = []
    models = sorted((root / "Taskbook-Templates").glob("*.json"))
    schema = root / "Taskbook-Templates/taskbook.schema.json"
    models = [p for p in models if p != schema]
    try:
        from hashlib import sha256
        content = schema.read_bytes()
        if (sha256(content).hexdigest() != "867808c76f819d790d6c3842679bcdf31684bd37fb90d3b650d95712fab55d84" or
                "simulation_only" not in json.loads(content)["required"]):
            tpl_problems.append("schema_changed")
    except (OSError, ValueError, KeyError, TypeError):
        tpl_problems.append("schema_invalid")
    if len(models) != 8:
        tpl_problems.append(f"模板JSON数={len(models)}")
    for path in models:
        try:
            model = json.loads(_read(path))
        except ValueError:
            tpl_problems.append(f"{path.name}:json")
            continue
        if (not isinstance(model,dict) or model.get("kind") != "template"
                or model.get("schema_version") != "2.0" or model.get("template_version") != "2.0"
                or model.get("template_id") != "TB-" + path.name[:2]
                or model.get("body_path") != path.with_suffix(".md").name):
            tpl_problems.append(f"{path.name}:identity")
            continue
        if model.get("risk_requirements") != {"T2":["stop_conditions"],
                "T3":["evidence","ownership","conflict_policy"],"T4":["independence"]}:
            tpl_problems.append(f"{path.name}:template_version")
        required = [item["name"] for item in model.get("required_variables", [])]
        optional = [item["name"] for item in model.get("optional_variables", [])]
        if not set(CONTRACT_FIELDS) <= set(required):
            tpl_problems.append(f"{path.name}:required_fields")
        if set(required) & set(optional):
            tpl_problems.append(f"{path.name}:variable_overlap")
        body_path = root / "Taskbook-Templates" / model.get("body_path", "")
        if not body_path.is_file():
            tpl_problems.append(f"{path.name}:body_missing")
            continue
        placeholders = sorted(set(re.findall(r"\{\{([a-z_]+)\}\}", _read(body_path))))
        if placeholders != sorted(required + optional):
            tpl_problems.append(f"{path.name}:placeholders")
    examples = sorted((root / "Taskbook-Templates/examples").glob("*.json"))
    if len(examples) != 4:
        tpl_problems.append(f"示例数={len(examples)}")
    for path in examples:
        body = path.with_suffix(".md").read_text(encoding="utf-8")
        fence = chr(96) * 3 + "json\n"
        try:
            embedded = json.loads(body.split(fence, 1)[1].split(chr(96) * 3, 1)[0])
            if embedded != json.loads(path.read_text(encoding="utf-8")):
                tpl_problems.append(f"{path.name}:embedded_mismatch")
        except (IndexError, ValueError):
            tpl_problems.append(f"{path.name}:embedded_unreadable")
    report.check("C09", not tpl_problems, "八类任务书模板 V2.0 元数据、占位符与示例一致",
                 f"任务书模板问题: {', '.join(tpl_problems)}")

    registry_problems = []
    try:
        sys.path.insert(0, str(root))
        from registry.query import DOC_PATH, load_index, render_markdown, validate
        entries = load_index(root / "registry/capabilities.json")
        registry_problems.extend(validate(entries))
        if not DOC_PATH.is_file() or _read(DOC_PATH) != render_markdown(entries):
            registry_problems.append("capabilities_md_out_of_sync")
    except Exception as error:  # import or IO problem
        registry_problems.append(f"registry_check_error:{type(error).__name__}:{error}")
    report.check("C10", not registry_problems, "能力索引 JSON 与 Markdown 一致且引用可达",
                 f"能力索引问题: {', '.join(registry_problems)}")

    state_text = _read(root / "STATE.md") if (root / "STATE.md").is_file() else ""
    version_problems = []
    # V0.42: accept two consistent states -- V0.41 EFFECTIVE (baseline) or
    # V0.42 CANDIDATE (this candidate, NOT effective pending acceptance).
    is_v043_effective = state_text.startswith("# AET V0.43 · 0.4.3 · EFFECTIVE")
    is_v043_candidate = state_text.startswith("# AET V0.43 · 0.4.3 · CANDIDATE")
    is_candidate = state_text.startswith("# AET V0.42 · 0.4.2 · CANDIDATE")
    is_effective = (state_text.startswith("# AET V0.41 · 0.4.1 · EFFECTIVE")
                    or state_text.startswith("# AET V0.42 · 0.4.2 · EFFECTIVE")
                    or state_text.startswith("# AET V0.43 · 0.4.3 · EFFECTIVE"))
    try:
        source = _read(root / "modules/__init__.py")
        machine = _machine_versions(source)
        if is_v043_effective:
            if (machine != [V043_CANDIDATE] or "CANDIDATE_ONLY = False" not in source
                    or "CLOSED_WITH_LIMITATIONS" not in state_text.split("\n---\n", 1)[0]):
                version_problems.append("V0.43生效机器版本与STATE状态不匹配")
        elif is_v043_candidate:
            if machine != [V043_CANDIDATE] or "CANDIDATE_ONLY = True" not in source:
                version_problems.append("V0.43候选机器版本与CANDIDATE状态不匹配")
        elif is_candidate:
            if machine != [RELEASE_CANDIDATE] or "CANDIDATE_ONLY = True" not in source:
                version_problems.append("候选机器版本与CANDIDATE状态不匹配")
        elif is_effective:
            expected = RELEASE_CANDIDATE if state_text.startswith("# AET V0.42") else RELEASE
            if (machine != [expected] or "CANDIDATE_ONLY = False" not in source
                    or not (state_text.startswith("# AET V0.42")
                            or "CONDITIONAL PASS" in state_text.split("\n---\n", 1)[0])):
                version_problems.append("机器版本与生效状态不匹配")
        else:
            version_problems.append("STATE版本标识不可识别")
    except (SyntaxError, OSError, UnicodeError):
        version_problems.append("版本声明不可读")
    if BASELINE not in state_text:
        version_problems.append("STATE缺历史基线版本")
    readme = _read(root / "README.md") if (root / "README.md").is_file() else ""
    if is_v043_effective:
        if not readme.startswith("# AET V0.43 · 0.4.3 · EFFECTIVE"):
            version_problems.append("README缺 V0.43 生效标识")
    elif is_v043_candidate:
        if not readme.startswith("# AET V0.43 · 0.4.3 · CANDIDATE"):
            version_problems.append("README缺 V0.43 候选标识")
    elif is_candidate:
        if not readme.startswith("# AET V0.42 · 0.4.2 · CANDIDATE"):
            version_problems.append("README缺 V0.42 候选标识")
    elif not (readme.startswith("# AET V0.41 · 0.4.1 · EFFECTIVE")
              or readme.startswith("# AET V0.42 · 0.4.2 · EFFECTIVE")
              or readme.startswith("# AET V0.43 · 0.4.3 · EFFECTIVE")):
        version_problems.append("README缺生效标识")
    changelog = _read(root / "CHANGELOG.md") if (root / "CHANGELOG.md").is_file() else ""
    if BASELINE not in changelog:
        version_problems.append("CHANGELOG缺历史基线版本")
    report.check("C11", not version_problems,
                 "V0.41/V0.42/V0.43 EFFECTIVE 或 V0.42/V0.43 CANDIDATE 版本陈述一致（含 FIX01），历史基线 0.3.2",
                 f"版本不一致: {', '.join(version_problems)}")

    stale = []
    scan_files = list((root / "modules").glob("*.py")) + list((root / "skills").glob("*/SKILL.md"))
    scan_files += [root / name for name in CANONICAL_DOCS]
    scan_files += list((root / "templates").glob("*.md")) + list((root / "Taskbook-Templates").glob("*.md"))
    for path in scan_files:
        if not path.is_file():
            continue
        text = _read(path)
        if any(pattern.search(text) for pattern in STALE_PATTERNS):
            stale.append(path.relative_to(root).as_posix())
    report.check("C12", not stale, "未发现残留的旧版本当前声明",
                 f"旧版本声明残留: {', '.join(sorted(set(stale)))}")

    leftovers = []
    for path in root.rglob("*"):
        if "历史版本" in path.relative_to(root).parts:
            continue
        name = path.name
        if name in ("__pycache__", ".aet-write-probe") or name.endswith(".pyc"):
            leftovers.append(path.relative_to(root).as_posix())
    report.check("C13", not leftovers, "无缓存/探针残留",
                 f"残留缓存或探针: {', '.join(leftovers[:10])}", warn=True)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description="AET V0.41 L0 static consistency checker")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    report = run_checks(args.root)
    for level, code, message in report.items:
        print(f"[{level}] {code} {message}")
    counts = report.summary()
    print(f"SUMMARY: PASS={counts['OK']} FAIL={counts['FAIL']} WARN={counts['WARN']}")
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
