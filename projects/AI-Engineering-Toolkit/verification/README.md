# verification/ — 自动化验收工具（V0.41 EFFECTIVE）

## 用途

把工程原则转化为可执行的门槛检查：L0 静态一致性（`check_toolkit.py`）与 L2 真实入口（`l2_real_entry.py`）；L1 为 `tests/` 下的单元测试。

## 当前内容

| 文件 | 用途 | 状态 |
|---|---|---|
| [check_toolkit.py](check_toolkit.py) | V0.41 L0 静态骨架与一致性检查：C01 根文件、C02 目录、C03 规范与继承原文、C04 原则 P1–P18、C05/C06 Skill 结构版本与引用、C07 九份模板版本、C08 任务书规范 V2.0 及历史 V1.1/V1.0、C09 八类模板与示例、C10 能力索引同步、C11 版本一致、C12 旧版本残留、C13 缓存/探针残留 | 可用（纯标准库） |
| [l2_real_entry.py](l2_real_entry.py) | L2 真实子进程入口验证：23 项，覆盖 preflight、authorization、budget、environment、handoff、verify-evidence、registry、L0 自检与退出码/原始证据 JSON 结构（L2-23，RC-04）；`--out` 可保存 JSON 结果 | 可用（纯标准库） |
| [checkpoint_hash.py](checkpoint_hash.py) | V0.43-FIX01 安全补正版：交接检查点 SHA-256 登记与自动核验（`register` / `verify`），RC-F01 / F01-01—10；统一退出码 0=一致、1=拒绝/不一致、2=IO 失败；拒绝越界名称/链接/联接点，唯一临时文件，默认禁止覆盖；不证明历史顺序、不防同权限篡改、无 OS 沙箱 | 整改候选（ST-01—13 回归见 `evidence/st_security/`，真实会话接力 UNVERIFIED） |

## 用法

```bash
python -B verification/check_toolkit.py
python -B -m unittest discover -s tests -v
python -B verification/l2_real_entry.py
python -B -m unittest discover -s tests -p test_v03_modules.py -k fix02 -v
python -B verification/checkpoint_hash.py register --name C01 --root <项目根> --files README.md STATE.md
python -B verification/checkpoint_hash.py verify --name C01 --root <项目根>
```

- L0 输出：每项一行 `[OK]/[FAIL]/[WARN] Cxx 说明`，末行 `SUMMARY: PASS=x FAIL=y WARN=z`；仅当 `FAIL=0` 时退出码 0。
- L2 输出：每项 `[PASS]/[FAIL] L2-xx 说明`，末行 `SUMMARY: PASS=x FAIL=y TOTAL=z`；仅当 `FAIL=0` 时退出码 0。通过真实子进程运行模块、索引与检查器。17–21 复用 L1 用例，不累计为独立覆盖。22 在临时副本中动态生成 T3/T4 截止时间，检查到点与未到点阻断，夹具写入临时目录并在结束时清理；23（RC-04）调用嵌套子进程核验退出码与证据 JSON 结构，嵌套层不重复自检以免递归。
- 检查项与验收分级以 `docs/acceptance-spec.md` 为准，脚本与规范必须保持同步。

## 边界

- **L0 通过 ≠ 验收通过**（原则 P1、P7）：L0 只证明骨架、版本标注、模板元数据与索引在静态层面一致，不等于功能可用或真实环境可用。
- FIX-02 施工方 Windows / Python 3.11.9 实测 L0 13 通过，L1 共 99，97 通过、2 跳过，L2 22 通过。目录联接在沙箱外单测通过，文件符号链接仍缺权限（1314）。单测不并入完整轮。证据见 `历史版本/_admin/FIX-02.7z`。L3 现场联动 UNVERIFIED，最终结论见 `_admin/CLOSE-01/decision.md`。
- 本目录不执行任何发布、归档或迁移动作。

## V0.43-FIX01 补正说明（未生效）

- L0 C08 已覆盖任务书体系 V2.1 现行候选文件身份（`Taskbook-Standard/AI Agent 工程任务书编写规范 V2.1.md` 与 `任务书发布前检查清单 V2.1.md`）及 V2.0 历史规范。
- `checkpoint_hash.py` 安全回归 ST-01—13 单独统计，不并入旧版 181 项测试数量；原始输出与退出码见 `evidence/st_security/`。
- 安全边界限制：不提供 OS 级沙箱；并发路径替换与 TOCTOU 风险无法完全消除；Windows 符号链接创建权限不足（WinError 1314）时以目录联接点实测补充。
