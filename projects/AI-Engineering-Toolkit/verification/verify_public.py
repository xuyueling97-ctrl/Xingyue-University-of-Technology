"""Public-edition verification for AET V0.43. Read-only; writes nothing."""
import json, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
issues = []
# modules import
sys.path.insert(0, str(ROOT))
for name in ["preflight","call_guard","budget","lifecycle","environment","audit","authorization","execution_entry"]:
    try:
        __import__(f"modules.{name}")
    except Exception as e:
        issues.append(f"import modules.{name}: {e!r}")
try:
    import verification.checkpoint_hash
except Exception as e:
    issues.append(f"import verification.checkpoint_hash: {e!r}")
# registry verify via API
try:
    from registry.query import load_index, validate
    idx = load_index(ROOT/"registry"/"capabilities.json")
    probs = validate(idx)
    issues += [f"registry:{p}" for p in probs]
except Exception as e:
    issues.append(f"registry verify exception: {e!r}")
# skills
slugs = ["external-tool-discovery","local-app-lifecycle","multi-agent-development","project-handoff","release-readiness","safe-data-management","software-acceptance"]
idx = json.loads((ROOT/"skills"/"skill-index.json").read_text("utf-8"))
if [s["name"] for s in idx["skills"]] != slugs:
    issues.append("skill-index slugs mismatch")
for s in slugs:
    p = ROOT/"skills"/s/"SKILL.md"
    if not p.is_file(): issues.append(f"missing skill {s}"); continue
    t = p.read_text("utf-8")
    fm = t.split("---",2)[1] if t.startswith("---") else ""
    for key in ["name: "+s, "version: 0.4.1", "status: released"]:
        if key not in fm: issues.append(f"{s} frontmatter missing {key}")
    for sec in ["## 适用范围","## 触发条件","## 执行流程","## 安全边界","## 验收标准","## 参考资料"]:
        if sec not in t: issues.append(f"{s} missing section {sec}")
# templates
try:
    schema = json.loads((ROOT/"../Engineering-Task-Templates/Taskbook-Templates/taskbook.schema.json").read_text("utf-8"))
    assert isinstance(schema, dict)
except Exception as e:
    issues.append(f"taskbook schema: {e!r}")
print(json.dumps({"ok": not issues, "issues": issues, "checks": ["imports","registry","skills","schema"]}, ensure_ascii=False))
sys.exit(0 if not issues else 1)
