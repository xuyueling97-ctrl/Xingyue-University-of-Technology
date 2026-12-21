# verification/ — 自动化验收工具（V0.41 EFFECTIVE）

## 用途

把工程原则转化为可执行的门槛检查：L0 静态一致性（`check_toolkit.py`）与 L2 真实入口（`l2_real_entry.py`）；L1 为 `tests/` 下的单元测试。

## 当前内容

| 文件 | 用途 | 状态 |
|---|---|---|
| [check_toolkit.py](check_toolkit.py) | V0.41 L0 静态骨架与一致性检查：C01 根文件、C02 目录、C03 规范与继承原文、C04 原则 P1–P18、C05/C06 Skill 结构版本与引用、C07 九份模板版本、C08 任务书规范 V2.0 及历史 V1.1/V1.0、C09 八类模板与示例、C10 能力索引同步、C11 版本一致、C12 旧版本残留、C13 缓存/探针残留 | 可用（纯标准库） |
| [l2_real_entry.py](l2_real_entry.py) | L2 真实子进程入口验证：22 项，覆盖 preflight、authorization、budget、environment、handoff、verify-evidence、registry 与 L0 自检；`--out` 可保存 JSON 结果 | 可用（纯标准库） |

## 用法

```bash
python -B verification/check_toolkit.py
python -B -m unittest discover -s tests -v
python -B verification/l2_real_entry.py
python -B -m unittest discover -s tests -p test_v03_modules.py -k fix02 -v
```

- L0 输出：每项一行 `[OK]/[FAIL]/[WARN] Cxx 说明`，末行 `SUMMARY: PASS=x FAIL=y WARN=z`；仅当 `FAIL=0` 时退出码 0。
- L2 输出：每项 `[PASS]/[FAIL] L2-xx 说明`，末行 `SUMMARY: PASS=x FAIL=y TOTAL=z`；仅当 `FAIL=0` 时退出码 0。通过真实子进程运行模块、索引与检查器。17–21 复用 L1 用例，不累计为独立覆盖。22 在临时副本中动态生成 T3/T4 截止时间，检查未到期无截止阻断原因、到点出现 `deadline_invalid_or_passed` 并保持拒绝，夹具写入临时目录并在结束时清理。
- 检查项与验收分级以 `docs/acceptance-spec.md` 为准，脚本与规范必须保持同步。

## 边界

- **L0 通过 ≠ 验收通过**（原则 P1、P7）：L0 只证明骨架、版本标注、模板元数据与索引在静态层面一致，不等于功能可用或真实环境可用。
- 2026-12-22 公开版在独立临时目录、Windows + Python 3.13.14 实测：L0 13/13 通过；L1 130 项中 127 通过、3 跳过（2 项因未公开历史归档 `历史版本/AET_V0.321.zip`，1 项因文件符号链接权限 1314）；L2 22/22 通过。跳过项不计 PASS。
- 公开版已增加 GitHub Actions 基础配置（`.github/workflows/aet-public.yml`，Windows + Linux，Python 3.10/3.12）；该 CI 配置尚未在 GitHub Actions 实际运行，状态为 UNVERIFIED。
- L3 现场联动 UNVERIFIED，历史结论见校内裁决档案（未随公开版发布）。
- 本目录不执行任何发布、归档或迁移动作。
