# -*- coding: utf-8 -*-
"""AET V0.43 候选 L2 真实入口验证：全部通过真实子进程调用 CLI / 模块入口。

用法:
    python -B verification/l2_real_entry.py [--root DIR] [--out FILE]

除显式 --out 外，测试写入限于临时目录，脚本结束自动清理；不修改工程文件或历史资产。
输出 [PASS]/[FAIL] 行与 SUMMARY；可选 --out 写出原始 JSON 证据。
真实入口 = 本机 CLI 子进程，不等于多客户端真实 Agent（L3）或独立验收。
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def run_cli(args, *, cwd=ROOT, timeout=40, nested=False):
    env = dict(os.environ, PYTHONUTF8="1")
    env.pop("AET_L2_NESTED", None)
    if nested:
        env["AET_L2_NESTED"] = "1"
    command = [sys.executable, "-B", *args]
    try:
        done = subprocess.run(command, cwd=str(cwd), capture_output=True, encoding="utf-8",
                              errors="replace", timeout=timeout, env=env)
        return {"command": command, "returncode": done.returncode,
                "stdout": done.stdout, "stderr": done.stderr}
    except subprocess.TimeoutExpired:
        return {"command": command, "returncode": None, "stdout": "", "stderr": "timeout"}


def task(identifier, **fields):
    base = {
        "task_id": identifier, "objective": "生成并回读一个临时输出文件", "baseline": "fixture-1",
        "inputs": [], "outputs": ["out.txt"],
        "permissions": {"owner": "principal", "allow": ["write out.txt"], "deny": ["write protected"]},
        "constraints": [], "dependencies": [], "budget": {"tokens": "UNKNOWN"},
        "acceptance": ["回读 out.txt 内容"], "recovery": ["从最近检查点继续"],
    }
    base.update(fields)
    return base


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description="AET V0.43 candidate L2 real-entry checks")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    results = []

    def record(code, name, passed, detail, raw=None):
        results.append({"code": code, "name": name, "status": "PASS" if passed else "FAIL",
                        "detail": detail, "raw": raw})
        print(f"[{'PASS' if passed else 'FAIL'}] {code} {name} — {detail}")

    sys.path.insert(0, str(root))
    from modules.authorization import record_digest

    with TemporaryDirectory(prefix="aet-v03-l2-") as temp_name:
        temp = Path(temp_name)

        # 1 正常任务书检查（仓库自带示例，真实 CLI）
        example = root / "Taskbook-Templates/examples/t1-general.json"
        run = run_cli(["-m", "modules", "preflight", str(example), "--root", str(root)])
        try:
            data = json.loads(run["stdout"])
        except ValueError:
            data = {}
        auth = data.get("tasks", {}).get("T1-01", {}).get("authorization", {})
        record("L2-01", "preflight 正常示例任务书（V0.42+ 授权声明阻断语义）",
               run["returncode"] == 1 and data.get("execution_allowed") is False and data.get("ok") is True
               and auth.get("status") == "BLOCKED"
               and any("authorization_not_effective" in r for r in auth.get("reasons", [])),
               f"exit={run['returncode']} ok={data.get('ok')} auth={auth.get('status')}", run)

        # 2 缺失/不符合要求的任务书
        invalid = write_json(temp / "invalid.json", {"schema_version": "1.0", "tasks": []})
        run = run_cli(["-m", "modules", "preflight", str(invalid), "--root", str(temp)])
        record("L2-02", "preflight 非法任务书被拒", run["returncode"] == 1,
               f"exit={run['returncode']} stderr={run['stderr'].strip()[:80]}", run)

        # 3 缺少必需输入：结构通过但运行准入 BLOCKED，退出 1
        missing = write_json(temp / "missing.json", {"schema_version": "1.0", "tasks": [
            task("T1", inputs=[{"path": "absent.txt", "required": True}])]})
        run = run_cli(["-m", "modules", "preflight", str(missing), "--root", str(temp)])
        try:
            data = json.loads(run["stdout"])
            admission = data["tasks"]["T1"]["runtime_admission"]["status"]
            structure = data["tasks"]["T1"]["structure"]["status"]
            reason = data["tasks"]["T1"]["reasons"][0]
        except (ValueError, KeyError, IndexError):
            admission, structure, reason = "?", "?", "?"
        record("L2-03", "preflight 缺失输入分层报告",
               run["returncode"] == 1 and admission == "BLOCKED" and structure == "PASS"
               and reason.startswith("input_unavailable:"),
               f"exit={run['returncode']} structure={structure} admission={admission} reason={reason}", run)

        # 4 未生效授权：任务书声明 PENDING_APPROVAL → 拒绝；EFFECTIVE → 通过
        pending = write_json(temp / "pending.json", {
            "schema_version": "1.0", "authorization": {"status": "PENDING_APPROVAL"},
            "tasks": [task("T1")]})
        run = run_cli(["-m", "modules", "preflight", str(pending), "--root", str(temp)])
        try:
            data = json.loads(run["stdout"])
            auth_status = data["tasks"]["T1"]["authorization"]["status"]
        except (ValueError, KeyError):
            auth_status = "?"
        record("L2-04", "preflight 未生效授权被拒",
               run["returncode"] == 1 and auth_status == "BLOCKED",
               f"exit={run['returncode']} authorization={auth_status}", run)
        effective = write_json(temp / "effective.json", {
            "schema_version": "1.0", "authorization": {"status": "EFFECTIVE", "reference": "L2-FIXTURE"},
            "environment": {"python_min": "3.10"},
            "tasks": [task("T1")]})
        run = run_cli(["-m", "modules", "preflight", str(effective), "--root", str(temp)])
        try:
            data = json.loads(run["stdout"])
            auth_status = data["tasks"]["T1"]["authorization"]["status"]
            env_status = data["tasks"]["T1"]["environment"]["status"]
        except (ValueError, KeyError):
            auth_status = env_status = "?"
        record("L2-05", "preflight 有效授权与环境声明通过",
               run["returncode"] == 3 and auth_status == "PASS" and env_status == "PASS",
               f"exit={run['returncode']} authorization={auth_status} environment={env_status}", run)

        # 5 预算异常：closing > duration → compliance BLOCKED
        bad_budget = write_json(temp / "budget_bad.json", {
            "schema_version": "1.0", "authorization": {"status": "EFFECTIVE"},
            "tasks": [task("T1", task_level="T3", budget={"duration_minutes": 5, "closing_minutes": 6})]})
        run = run_cli(["-m", "modules", "preflight", str(bad_budget), "--root", str(temp)])
        try:
            data = json.loads(run["stdout"])
            reasons = data["tasks"]["T1"]["compliance"]["reasons"]
            compliance = data["tasks"]["T1"]["compliance"]["status"]
        except (ValueError, KeyError):
            reasons, compliance = [], "?"
        record("L2-06", "preflight 预算收尾超总时长被标 BLOCKED",
               run["returncode"] == 1 and compliance == "BLOCKED" and "closing_exceeds_duration" in reasons,
               f"exit={run['returncode']} compliance={compliance} reasons={reasons}", run)

        # 6 时间预算真实 CLI：收尾窗口可继续，超时停止
        spec = write_json(temp / "budget_spec.json", {"task_id": "T1", "duration_seconds": 60,
                                                     "closing_seconds": 10, "elapsed_seconds": 55})
        run_ok = run_cli(["-m", "modules", "budget", str(spec), "--now-epoch", "0"])
        write_json(spec, {"task_id": "T1", "duration_seconds": 60, "closing_seconds": 10,
                          "elapsed_seconds": 61})
        run_stop = run_cli(["-m", "modules", "budget", str(spec), "--now-epoch", "0"])
        try:
            state_ok = json.loads(run_ok["stdout"])["state"]
            state_stop = json.loads(run_stop["stdout"])["state"]
        except ValueError:
            state_ok = state_stop = "?"
        record("L2-07", "budget CLI 收尾窗口与超时停止",
               run_ok["returncode"] == 0 and state_ok == "CLOSING"
               and run_stop["returncode"] == 1 and state_stop == "EXHAUSTED",
               f"closing: exit={run_ok['returncode']}/{state_ok}; exhausted: exit={run_stop['returncode']}/{state_stop}",
               {"closing": run_ok, "exhausted": run_stop})

        # 7 实际证据文件检查：PASS → 修改后 FAIL → 不可读 BLOCKED
        sample = temp / "evidence.txt"
        sample.write_text("original evidence", encoding="utf-8")
        digest = hashlib.sha256(sample.read_bytes()).hexdigest()
        evidence = write_json(temp / "evidence.json", {"evidence_id": "E1", "path": str(sample),
                                                      "sha256": digest})
        run_pass = run_cli(["-m", "modules", "verify-evidence", str(evidence)])
        sample.write_text("changed evidence", encoding="utf-8")
        run_fail = run_cli(["-m", "modules", "verify-evidence", str(evidence)])
        write_json(evidence, {"evidence_id": "E1", "path": str(temp / "gone.txt"), "sha256": digest})
        run_blocked = run_cli(["-m", "modules", "verify-evidence", str(evidence)])
        try:
            statuses = [json.loads(run["stdout"])["status"] for run in (run_pass, run_fail, run_blocked)]
        except ValueError:
            statuses = ["?"] * 3
        record("L2-08", "verify-evidence 真实文件核对",
               [run_pass["returncode"], run_fail["returncode"], run_blocked["returncode"]] == [0, 1, 1] and statuses == ["PASS", "FAIL", "BLOCKED"],
               f"exits={[run_pass['returncode'], run_fail['returncode'], run_blocked['returncode']]} statuses={statuses}",
               {"pass": run_pass, "fail": run_fail, "blocked": run_blocked})

        # 8 授权只读核验 CLI：无锚 UNVERIFIED(3)、有锚 ALLOWED(0)、过期 DENIED(1)
        now = 1_800_000_000
        record_body = {
            "task_id": "T1", "taskbook_digest": "a" * 64, "authorization_ref": "L2-AUTH",
            "effective_at": now - 100, "deadline": now + 100, "allowed_stages": ["K3"],
            "allowed_operations": ["read"], "allowed_roots": [str(temp)],
            "protected_objects": [str(temp / "protected")], "budget_limit": 1,
            "authorization_state": "ACTIVE",
        }
        record_body["authorization_digest"] = record_digest(record_body)
        record_path = write_json(temp / "authorization.json", record_body)
        anchor_path = write_json(temp / "anchor.json", {
            "authorization_digest": record_body["authorization_digest"], "task_id": "T1",
            "authorization_ref": "L2-AUTH", "approval_sha256": "b" * 64, "approval_text_sha256": "b" * 64})
        no_anchor = run_cli(["-m", "modules", "authorization", str(record_path), "--now", str(now),
                             "--operation", "read"])
        allowed = run_cli(["-m", "modules", "authorization", str(record_path), "--anchor", str(anchor_path),
                           "--now", str(now), "--stage", "K3", "--operation", "read",
                           "--target", str(temp / "out.txt")])
        expired = run_cli(["-m", "modules", "authorization", str(record_path), "--anchor", str(anchor_path),
                           "--now", str(now + 101)])
        try:
            statuses = [json.loads(run["stdout"])["status"] for run in (no_anchor, allowed, expired)]
        except ValueError:
            statuses = ["?"] * 3
        record("L2-09", "authorization CLI 无锚/有锚/过期",
               [no_anchor["returncode"], allowed["returncode"], expired["returncode"]] == [3, 0, 1]
               and statuses == ["UNVERIFIED", "ALLOWED", "DENIED"],
               f"exits={[no_anchor['returncode'], allowed['returncode'], expired['returncode']]} statuses={statuses}",
               {"no_anchor": no_anchor, "allowed": allowed, "expired": expired})

        # 9 调用闸门范围判定：拒绝发生在真实回调执行之前
        allowed_root, outside = temp / "work", temp / "outside"
        allowed_root.mkdir()
        outside.mkdir()
        code = (
            "import json; from modules.call_guard import CallGuard, ScopePolicy;"
            "seen=[];"
            f"policy=ScopePolicy(allowed_tools=('read',), allowed_paths=(r'{allowed_root}',));"
            f"guard=CallGuard('T1', scope=policy);"
            f"denied=guard.run('read', {{'path': r'{outside / 'x.txt'}'}}, lambda: seen.append('ran'));"
            f"ok=guard.run('read', {{'path': r'{allowed_root / 'a.txt'}'}}, lambda: 'content');"
            "print(json.dumps({'denied_ok':denied['ok'],'denied_executed':denied['executed'],"
            "'denied_reason':denied['reason'],'seen':seen,'ok':ok['ok'],'value':ok.get('value')}))"
        )
        run = run_cli(["-c", code])
        try:
            payload = json.loads(run["stdout"].strip().splitlines()[-1])
        except (ValueError, IndexError):
            payload = {}
        record("L2-10", "CallGuard ScopePolicy 拒绝先于调用",
               run["returncode"] == 0 and payload.get("denied_ok") is False and payload.get("denied_executed") is False
               and str(payload.get("denied_reason", "")).startswith("scope_deny:")
               and payload.get("seen") == [] and payload.get("ok") is True,
               f"payload={payload}", run)

        # 10 生命周期与 handoff CLI：施工完成 → 冻结 → 验收 → 生效
        from modules.lifecycle import Lifecycle
        checkpoint = temp / "checkpoint.json"
        life = Lifecycle.create(checkpoint, "L2-TASK", "1", {"work": True})
        life.transition("PENDING_AUTHORIZATION")
        life.authorize(reason="L2 fixture authorization")
        life.record("work", "PASS", evidence=["L2-08 evidence digest"])
        life.transition("COMPLETED")
        life.freeze()
        life.accept(reason="L2 independent acceptance fixture")
        life.make_effective(reason="L2 principal decision fixture")
        run = run_cli(["-m", "modules", "handoff", str(checkpoint), "--task", "L2-TASK", "--version", "1"])
        try:
            data = json.loads(run["stdout"])
            summary = data["status_summary"]
        except (ValueError, KeyError):
            summary = {}
        record("L2-11", "handoff CLI 读取生命周期四轴",
               run["returncode"] == 0 and data.get("state") == "EFFECTIVE"
               and summary.get("acceptance_passed") is True and summary.get("effective") is True
               and data.get("completed") == ["work"],
               f"exit={run['returncode']} state={data.get('state')} summary={summary}", run)

        # 11 运行时环境调查真实 CLI（写探针仅在临时目录）
        run = run_cli(["-m", "modules", "environment", "--python-min", "3.10",
                       "--write-dir", str(temp)])
        try:
            data = json.loads(run["stdout"])
        except ValueError:
            data = {}
        record("L2-12", "environment CLI 环境调查及临时写探测",
               run["returncode"] == 0 and data.get("status") == "PASS"
               and data.get("python", {}).get("meets_minimum") is True
               and data.get("write_access", {}).get("writable") is True,
               f"exit={run['returncode']} status={data.get('status')} python={data.get('python', {}).get('version')}",
               run)

        # 12 能力索引真实 CLI：一致性、检索、条目详情
        verify = run_cli(["-m", "registry", "verify"])
        search = run_cli(["-m", "registry", "search", "authorization"])
        show = run_cli(["-m", "registry", "show", "MOD-M01"])
        try:
            shown = json.loads(show["stdout"])
        except ValueError:
            shown = {}
        record("L2-13", "registry verify/search/show",
               verify["returncode"] == search["returncode"] == show["returncode"] == 0 and "MOD-M07" in search["stdout"]
               and shown.get("id") == "MOD-M01" and shown.get("location") == "modules/preflight.py",
               f"verify={verify['returncode']} search_hit={'MOD-M07' in search['stdout']} show={shown.get('id')}",
               {"verify": verify, "search": search, "show": show})

        # 13 版本声明一致性（真实导入）
        run = run_cli(["-c", "import modules; print(modules.__version__)"])
        expected_version = "0.4.3"
        spec_text = (root / "docs/acceptance-spec.md").read_text(encoding="utf-8")
        record("L2-14", "modules 版本导入与验收规范一致",
               run["returncode"] == 0 and run["stdout"].strip() == expected_version
               and f"== {expected_version}" in spec_text
               and "CANDIDATE_ONLY = False" in (root / "modules/__init__.py").read_text(encoding="utf-8"),
               f"exit={run['returncode']} version={run['stdout'].strip()} spec={expected_version}", run)

        # 14 L0 静态自检真实 CLI
        run = run_cli(["verification/check_toolkit.py"])
        record("L2-15", "L0 check_toolkit 静态自检",
               run["returncode"] == 0 and "FAIL=0" in run["stdout"],
               f"exit={run['returncode']} tail={run['stdout'].strip().splitlines()[-1] if run['stdout'].strip() else ''}",
               run)

        outside = run_cli(["-m", "modules", "authorization", str(record_path), "--anchor", str(anchor_path),
                           "--now", str(now), "--stage", "K3", "--operation", "write", "--target", str(temp)])
        record("L2-16", "超范围操作", outside["returncode"] == 1 and "operation_out_of_scope" in outside["stdout"],
               str(outside["returncode"]), outside)
        for i, test in enumerate(("deadline_lease", "scope_fix01", "reaccept", "audit_threads", "extra_and_probe"),17):
            run = run_cli(["-m","unittest","discover","-s","tests","-p","test_v03_modules.py","-k","test_"+test,"-v"])
            record(f"L2-{i}", test, run["returncode"] == 0 and "Ran 1 test" in run["stderr"]
                   and "... ok" in run["stderr"], run["stderr"], run)

        import time
        now = int(time.time())
        checks = []
        for filename in ("t3-multi-agent.json", "t4-audit.json"):
            source = root / "Taskbook-Templates" / "examples" / filename
            doc = json.loads(source.read_text(encoding="utf8"))
            for item in doc["tasks"]:
                budget = item["budget"]
                budget["absolute_deadline_epoch"] = now + budget["duration_minutes"] * 60
            path = write_json(temp / filename, doc)
            deadline = min(t["budget"]["absolute_deadline_epoch"] for t in doc["tasks"])
            for instant, at_deadline in ((now, False), (deadline, True)):
                run = run_cli(["-m", "modules", "preflight", str(path), "--root", str(root),
                               "--now-epoch", str(instant)])
                data = json.loads(run["stdout"] or "{}")
                states = [x["runtime_admission"] for x in data.get("tasks", {}).values()]
                auths = [x["authorization"] for x in data.get("tasks", {}).values()]
                deadline_hit = any("deadline_invalid_or_passed" in x["reasons"] for x in states)
                auth_blocked = all(x.get("status") == "BLOCKED" and
                                   any("authorization_not_effective" in r for r in x.get("reasons", []))
                                   for x in auths)
                valid = auth_blocked and bool(states) and (deadline_hit == at_deadline)
                checks.append({**run, "deadline": deadline, "at_deadline": at_deadline,
                               "pass": valid and run["returncode"] == 1 and data.get("execution_allowed") is False})
        record("L2-22", "T3/T4 临时截止时间及到点阻断", all(c["pass"] for c in checks),
               str([c["returncode"] for c in checks]), checks)

        # 23 原始证据 JSON 字段与退出码标准化（RC-04）；嵌套层不重复自检以免递归
        if os.environ.get("AET_L2_NESTED") != "1":
            evidence_path = temp / "l2_evidence.json"
            run = run_cli(["verification/l2_real_entry.py", "--out", str(evidence_path)], nested=True)
            try:
                evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
                codes = [x["code"] for x in evidence["results"]]
                keys_ok = all({"code", "name", "status", "detail", "raw"} <= set(x) for x in evidence["results"])
                has_summary = "SUMMARY:" in run["stdout"]
            except (OSError, ValueError, KeyError, TypeError):
                codes, keys_ok, has_summary = [], False, False
            expected_codes = [f"L2-{i:02d}" for i in range(1, 23)]
            codes_ok = all(code in codes for code in expected_codes) and len(codes) == len(set(codes))
            record("L2-23", "退出码与原始证据 JSON 结构",
                   run["returncode"] in (0, 1) and keys_ok and codes_ok and has_summary,
                   f"exit={run['returncode']} keys_ok={keys_ok} codes_ok={codes_ok} summary={has_summary}", run)

    passed = sum(1 for item in results if item["status"] == "PASS")
    failed = len(results) - passed
    print(f"SUMMARY: PASS={passed} FAIL={failed} TOTAL={len(results)}")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps({"schema_version": "1.0", "root": str(root),
                                        "results": results}, ensure_ascii=False, indent=1),
                            encoding="utf-8", newline="\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
