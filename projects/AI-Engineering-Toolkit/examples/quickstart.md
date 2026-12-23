# 最小可运行示例（AET V0.43 正式公开发行版）

> 前置条件：Python 3.10+（仅标准库），在本目录根执行；不需要安装依赖、联网或注册。
> 本示例展示真实命令与退出码语义；候选版本的 L0/L1/L2 实测结果见本候选随附 `logs/` 与 `evidence/`（公开入口不依赖不可访问的校内日志路径）。
> **注意**：`preflight` 对无有效外部授权的任务书返回退出码 1 属预期阻断，不是工具故障。

## 1. 查看可用能力

```bash
python -B -m registry list
python -B -m registry show MOD-M01
```

输出为能力索引条目；索引 JSON 与 Markdown 的一致性由 `python -B -m registry verify` 检查。

## 2. 运行 L0 静态自检

```bash
python -B verification/check_toolkit.py
echo $?    # Bash；PowerShell 用 Write-Output $LASTEXITCODE
```

V0.43 公开发行版实测：`SUMMARY: PASS=13 FAIL=0 WARN=0`，L1 `Ran 145 tests, OK (skipped=1)`，L2 `SUMMARY: PASS=23 FAIL=0 TOTAL=23`，退出码均为 0。L0 只表示骨架与版本陈述静态一致，**不等于验收通过**（P1、P7）。

## 3. 运行任务书预检（预期阻断）

```bash
python -B -m modules preflight Taskbook-Templates/examples/t1-general.json --root .
echo $?
```

无有效外部授权时返回退出码 1，JSON 中 `execution_allowed: false`、`authorization.status: BLOCKED`；这是安全设计，不是失败。

## 4. 交接检查点哈希登记与核验（RC-F01 安全补正版 · 独立演示工作区）

> 使用**独立演示工作区**，不向仓库根目录或系统 TEMP 写入。请先确认当前目录位于用户显式授权写入范围；示例名带唯一后缀以避免与已有检查点冲突（默认禁止覆盖）。

```bash
DEMO=".demo_workspace"
mkdir -p "$DEMO"
echo "demo document" > "$DEMO/demo_doc.txt"
TOOL="$(pwd)/verification/checkpoint_hash.py"
python -B "$TOOL" register --name DEMO01 --root "$DEMO" --files demo_doc.txt
echo $?
python -B "$TOOL" verify   --name DEMO01 --root "$DEMO"
echo $?
```

`register` 使用唯一临时文件安全写入 `checkpoints/DEMO01.sha256` 及唯一结束标记；`verify` 逐行重算并核对结束标记。退出码统一为 `0`=一致、`1`=拒绝/不一致、`2`=IO 失败。安全规则：拒绝越界名称、绝对路径、符号链接/目录联接点与重复登记；不提供 OS 沙箱，仍存在并发路径替换与 TOCTOU 局限。

## 5. 写第一份 T1 任务书

打开 [T1 简版任务书入口](../../Engineering-Task-Templates/Taskbook-Templates/00-t1-light.md)，先核对四条判定，再只填五处；用户明确要求执行本任务书，即构成人工执行授权；仅提交草稿或要求审阅不构成执行授权。机器强制执行入口仍须满足 `EXTERNAL_REQUIRED` 与独立授权锚。

## 常见问题

- **退出码被管道掩盖**：Bash 用 `set -o pipefail` 或 `cmd > log 2>&1; echo $?`；PowerShell 读 `$LASTEXITCODE` 而非 `$?`。详见 [验收报告模板](../templates/acceptance-report-template.md) 第 2A 节。
- **Skill 能否直接加载**：见 [skills/README.md](../skills/README.md) 的原生加载与文件方式边界；真实客户端加载仍 UNVERIFIED。
- **完整验收**：参见 [验收规范](../docs/acceptance-spec.md) 与 [验收报告模板](../templates/acceptance-report-template.md)。
