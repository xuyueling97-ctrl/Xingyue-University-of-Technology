# AET V0.43 · 0.4.3 · EFFECTIVE（公开版）

> V0.43 正式生效（CONDITIONAL PASS，2026-12-23）：AET 0.4.3、工程任务书体系 V2.1（兼容增量，依赖 V2.0，见 [V2.1 规范](../Engineering-Task-Templates/Taskbook-Standard/AI%20Agent%20工程任务书编写规范%20V2.1.md) 与 [T1 简版入口](../Engineering-Task-Templates/Taskbook-Templates/00-t1-light.md)）、Skills 集合 V0.4.1；`verification/checkpoint_hash.py` 已落实 FRV-05/06 最小安全补正。许可：PolyForm Noncommercial 1.0.0（个人允许，商业另授权），历史 MIT/CC BY 4.0 不追溯撤销。保留全部能力与证据限制，非正式安全认证或生产授权。详见 [STATE.md](STATE.md) 与 [CHANGELOG.md](CHANGELOG.md)。

---

## 安全评估入口

- [M02 Call Guard](modules/call_guard.py)：进程内协作式调用前策略闸门，按调用方提供的策略检查工具与路径；非 OS 沙箱。
- [M07 Authorization](modules/authorization.py)：授权记录只读核验，不等于注入检测或强制执行。
- [M08 Injection Guard](modules/injection_guard.py)：候选级启发式文本检测，不保证语义级识别。
- [M09 Enforced Entry](modules/enforced_entry.py)：候选级受控文件写入入口，不阻止绕过入口的操作。

第三方评估成绩尚未验证；能力与限制以 [能力索引](registry/capabilities.md) 和 STATE.md 为准。

## 历史公开记录 · AET V0.41（已由 V0.43 取代）

> （注：`历史版本/` 目录已统一归入 `校内历史归档/AI-Engineering-Toolkit/`；AET 内冻结 JSON 中的旧相对路径不改写，按映射解释）

| 登记项 | 裁决 |
|---|---|
| 行政批准 | APPROVED · 校长许月绫 · J-CLOSE-01—06 |
| 专项 | XUT-INFRA-P0-R2-AET-01-FIX-01 · CLOSED_WITH_LIMITATIONS |
| 独立验收综合结论 | CONDITIONAL PASS |
| 生效日期 | 2026-12-21（北京时间） |
| 前版 | V0.3.2 转历史基线。0.4.1rc1 为生效前冻结证据 |

本版限校内按已验证能力使用。FT14 保持 BLOCKED，缺少独立可信尾锚。未验证宿主强制隔离、真实并发路径竞争安全、在途强制停止和生产恢复。AT19 限定通过。candidate-run 仅供隔离测试，禁止生产写入。七项 Skills（集合 V0.4，内部版本 0.4.0）文档于 2026-12-21 有限生效（独立验收 CONDITIONAL PASS，行政裁决 APPROVED）；2026-12-22 起正式开放试用（文档状态 RELEASED，试用授权 AUTHORIZED_FOR_TRIAL，允许在日常工程任务中按需加载和受控试用）；真实客户端加载及运行仍 UNVERIFIED，生产运行仍 NOT_AUTHORIZED，不得宣称已验证。原始失败、17 项承接义务、24 项历史审阅义务及 32 项本轮意见均保留。本裁决不授权发布、推送或 UAL 施工。

原始交付、收口清单与冻结快照：校内过程档案（未随公开版发布；状态与限制以本页及 [STATE.md](STATE.md) 为准）。


[English](README_EN.md) · [状态](STATE.md) · [任务书规范 V2.0](Taskbook-Standard/AI%20Agent%20工程任务书编写规范%20V2.0.md) · [模板库](Taskbook-Templates/README.md) · [许可](LICENSE) · [权利声明](../../RIGHTS.md)


## 公开版说明（2026-12-22 · XUT-AET-PUB-SUP-01）

以下为 2026-12-22 的 AET V0.41（0.4.1）历史公开记录，本次补充公开完整单元测试集、L0/L2 验证脚本、任务书规范与模板、文档、示例及脱敏案例。公开适配仅涉及路径相对化/占位化、测试对缺失历史归档的显式跳过、过时测试断言的更正；未修改核心模块能力与版本结论。2026-12-22 补充授权 J-AET-SKILL-TRIAL-01-SUP-01 将七项 Skills 同步为正式开放试用（RELEASED / AUTHORIZED_FOR_TRIAL；运行验证 UNVERIFIED，生产使用 NOT_AUTHORIZED）。许可保持不变：可执行代码与 Skills 为 **PolyForm Noncommercial 1.0.0**，文档与模板为 **CC BY-NC 4.0**，历史 V0.2.3 的 MIT / CC BY 4.0 授权继续有效；详见 [LICENSE](LICENSE)、[LICENSE-MIT-historical](LICENSE-MIT-historical)、[LICENSE-CC-BY-NC-4.0.md](LICENSE-CC-BY-NC-4.0.md) 与仓库根 `RIGHTS.md`。本版为 source-available，不是 OSI 开源软件。

## 使用边界

- preflight 的 ok、eligible 和 ready 保留原静态语义。目标路径用 task.target 明示，outputs 仅描述产物。运行准入有阻断退出 1，输入解析错误退出 2，未核验退出 3。即使声明已批准也需宿主核实独立授权、环境、预算和停止条件。
- M07 受保护对象及下级一律拒绝。上级仅放行授权内的非递归 read、list、stat、inspect、preflight、list_dir、list_directory，其他或未指定操作拒绝并返回 protected_ancestor。宿主必须如实绑定操作和每个源、目标路径，逐个检查，不得用只读标识包装写入或递归访问。需阶段、操作、目标及含任务号、引用、授权摘要和两个相符批准摘要的独立锚。相对路径以调用时工作目录为基准，建议传绝对路径。授权有效区间左闭右开。额度声明不扣账。任务书分钟换算为预算秒，absolute_deadline_epoch 与 deadline_epoch 均为 Unix 秒。到点拒绝新租约，宿主负责终止。
- M02 对禁区上级要求工具名为上述只读标识（可带 fs. 前缀），声明动作也必须只读。区分大小写，精确名称或末尾星号前缀，拒绝优先。路径按 realpath 检查，不能防检查后替换。操作字段仅启发式识别，不解析任意脚本。无审计器或记录失败不能保证留痕，调用可能已经执行。指纹去重限当前实例。
- M04 撤销后回 RUNNING，复核后重新冻结。持久化后审计失败看 audit_status。M05 写探测使用已有目录内临时文件，工具发现只证明路径。M06 同一实例串行写链，不支持跨实例并发。严格目录核验指定 detect_extra=True。


星月理工大学内部工程基础设施：为 AI 辅助科研、软件开发、工程执行、任务书编制、独立验收与资产管理提供可实际运行的小型工具、规范与参考资产。

- **当前版本** 0.4.3 · EFFECTIVE（CONDITIONAL PASS，星月理工大学现行工程工具基线；任务书体系 V2.1、Skills 集合 V0.4.1）
- **正式位置**：`[校内路径]`（长期稳定目录名，版本由 `STATE.md` 与 `CHANGELOG.md` 管理）
- **生效依据**：J-AET-V043-CLOSE-01（2026-12-23）；历史 0.4.1 生效依据 J-CLOSE-01—06（2026-12-21）
- **状态入口**：见 [STATE.md](STATE.md)；变更见 [CHANGELOG.md](CHANGELOG.md)
- **运行环境**：Python 3.10+，仅标准库（本机实测 3.11.9）；不联网、不新增付费

> 2026-12-23 校长批准 AET 0.4.3 / 任务书 V2.1 / Skills 0.4.1 正式公开发行，总体验收 CONDITIONAL PASS（非独立验收通过声明）。见[行政裁决与保留限制](STATE.md)。七项 Skills 集合 V0.4.1、文档 RELEASED、试用授权 AUTHORIZED_FOR_TRIAL；原生加载与真实客户端运行 UNVERIFIED，生产运行 NOT_AUTHORIZED。

## 安装与快速使用

无需安装第三方依赖；Python 3.10+ 即可。首次使用请先阅读 [10 分钟最小可运行示例](examples/quickstart.md) 与 [示例索引](examples/README.md)；任务书独立入口见 [T1 简版](../Engineering-Task-Templates/Taskbook-Templates/00-t1-light.md)，Skills 使用说明见 [skills/README.md](skills/README.md)，许可见 [LICENSE](LICENSE) 与 [仓库权利说明](../../RIGHTS.md)。


```bash
# 1. 查工具与能力（先看这里）
python -B -m registry list
python -B -m registry show MOD-M01
python -B -m registry search authorization
python -B -m registry verify

# 2. 任务书静态检查（分层报告：structure / compliance / authorization / environment / runtime_admission）
python -B -m modules preflight Taskbook-Templates/examples/t1-general.json --root .

# 3. 授权记录只读核验（无锚=UNVERIFIED 退出 3；DENIED 退出 1；ALLOWED 退出 0）
python -B -m modules authorization <record.json> --anchor <anchor.json> --now <epoch>

# 4. 其他真实入口
python -B -m modules environment --python-min 3.10
python -B -m modules budget <time_spec.json>
python -B -m modules verify-evidence <evidence.json>
python -B -m modules handoff <checkpoint.json> --task ID --version VER

# 5. 检查与测试
python -B verification/check_toolkit.py          # L0 静态骨架与一致性
python -B -m unittest discover -s tests -p "test_*.py"   # L1 单元测试
python -B verification/l2_real_entry.py          # L2 真实子进程入口验证
```

所有命令输出 JSON 或逐行 `[OK]/[FAIL]/[WARN]`，退出码语义见各模块说明。写入仅发生在调用方指定路径或受控临时目录。

## 目录结构

| 路径 | 内容 |
|---|---|
| `modules/` | 核心工具：M01 preflight、M02 call_guard（含 ScopePolicy）、M03 budget、M04 lifecycle、M05 environment、M06 audit、M07 authorization（只读核验）、M08 injection_guard（候选级启发式检测）、M09 enforced_entry（候选级受控文件写入）；CLI `python -B -m modules` |
| `skills/` | 7 项工程 Skill（集合 V0.4，内部 0.4.0；文档状态 RELEASED、试用授权 AUTHORIZED_FOR_TRIAL（2026-12-22，J-AET-SKILL-TRIAL-01）；真实客户端加载及运行 UNVERIFIED，生产使用 NOT_AUTHORIZED；关联索引条目 SKILL-01..07） |
| `docs/` | `engineering-principles.md`（P1–P18）、`acceptance-spec.md`（L0–L3）、`skill-authoring-spec.md`（继承），以及 V0.2.3 继承原文 |
| `Taskbook-Standard/` | 任务书编写规范和检查清单 V2.0，V1.1 与 V1.0 原文保留 |
| `Taskbook-Templates/` | 八类任务书模板 V2.0（Markdown + 结构化 JSON 元数据）+ T1–T4 示例 |
| `templates/` | 九份工程与交付模板（版本 0.3.2） |
| `registry/` | 工具及能力索引：`capabilities.json`（源）+ `capabilities.md`（人类视图）+ 查询/校验 CLI |
| `verification/` | `check_toolkit.py`（L0）、`l2_real_entry.py`（L2 真实入口） |
| `tests/` | L1 单元测试（模块、模板、索引、检查器） |
| `examples/` | 继承的示例说明（`verify-skeleton.md`：如何用检查器验证骨架） |
| `case-studies/` | 继承的 18 个工程案例（被 Skills 引用的证据来源；历史记录，未重审） |
| `_admin/` | 公开版仅保留说明；授权记录、来源与指纹、施工证据为校内档案，未随公开版发布 |

## 历史记录 · V0.3 实际更新（相对 V0.2.3 候选）

1. **核心模块**：M01–M06 实际修复与增补——preflight 增加授权层/环境层/`target`/`stop_conditions`/`absolute_deadline_epoch`；call_guard 增加 `ScopePolicy`/`assess_call` 三值判定与高风险工具识别；budget 增加绝对截止时间、剩余时间与 `should_stop`；lifecycle 增加待授权/候选冻结/验收/生效/关闭状态与四轴 `status_summary`；environment 增加 `runtime_survey`；audit 增加哈希链与清单/差异工具。新增 `modules/authorization.py`（选择性继承自 AET-MIN `authz.py`，仅只读核验）。
2. **工具及能力索引**：`registry/` 提供人类可读与机器可读索引及真实查询/校验入口（覆盖 23 个条目）。
3. **Skills**：7 项逐项更新版本至 0.3.2，新增「V0.3 工具与能力索引关联」、边界与未验证状态声明。
4. **规范与模板**：新增工程原则 V0.3（P15–P18）、验收规范 V0.3、任务书规范 V1.1 候选；八类任务书模板升至 1.1（T2–T4 要求 `stop_conditions`）；九份工程模板版本升至 0.3.2。
5. **验证**：新增 L0 一致性检查器、L2 真实入口脚本与对应测试；原始输出保存在校内历史档案（未随公开版发布）。

## 明确边界与已知限制

- 本工程**不是**操作系统沙箱：`CallGuard` 为进程内协作式闸门；`Budget` 时间为建议性，不主动杀进程；哈希清单/哈希链为本地防误改，不是独立可信证据。
- 授权核验只读且**不验证批准原件的真实来源**；缺独立锚时为 `UNVERIFIED`；不继承历史已消费授权或 AET-MIN 运行时链。
- L3（多客户端真实 Agent 加载与运行）、真实数据库备份恢复演练、V1.1 Word 版未执行/未生成，均登记为 `UNVERIFIED`。
- 旧版 AET 归档清单原件保留于校内档案。AET-MIN、WP01 冻结成果未修改。公开范围与许可见仓库根 `RIGHTS.md`。

## 继承来源与保护

- 主要继承来源：`[校内路径]`（V0.2.3 工作树）的 modules、skills、templates、tests、docs 原文、Taskbook 规范/模板、verification、case-studies、examples。
- 选择性参考并适配：`XUT-INFRA-P0-R1-AET-01` 的 `aet/authz.py`、`aet/auditlog.py`、`aet/paths.py`（仅设计思路与最小函数，重写为只读、无环境绑定实现）。
- 来源指纹、旧版 AET 保护基线、继承/更新/暂缓清单与最终执行报告：校内过程档案（未随公开版发布）。

### 外部跨平台复现（报告记录）

2026-12-22 千问 AI 外部独立调查报告记载：Linux / Python 3.13.14，L0 13/13 通过；L1 共130项，126项通过、4项跳过（报告无失败）；L2 22/22 通过。跳过数量可能因平台而异。此为外部报告证据，非官方 CI 结果，原始运行日志未独立回读，不代表生产能力已验证。
