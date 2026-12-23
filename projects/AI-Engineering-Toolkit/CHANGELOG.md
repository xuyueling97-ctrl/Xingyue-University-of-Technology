# 0.4.3 EFFECTIVE · V0.43 · 2026-12-23（CONDITIONAL PASS）

> 正式生效：AET 0.4.3、工程任务书体系 V2.1（兼容增量，依赖 V2.0）、Skills 集合 V0.4.1；机器 Schema 兼容继承未修改；前版 V0.42 已归档，历史基线 0.3.2。
> - 版本与入口一致性（RC-03）：机器版本、验收规范 L0-6、L2-14 与静态校验口径统一；L0 13/13、L1 145 项（skip 1）、L2 23/23 实测通过。
> - 最小安全补正（FRV-05/06）：`verification/checkpoint_hash.py` 移除 os.replace 覆盖回退，原始根路径逐组件拒绝链接与 Windows 重解析点；ST-01—16 15 PASS + 1 ENV_LIMITED，哨兵无越界；无 OS 沙箱与 TOCTOU 限制保留。
> - 任务书 V2.1 与 T1 简版入口、Skills 0.4.1 同步于 `projects/Engineering-Task-Templates`；验收等级 CONDITIONAL PASS，全部既有能力/证据限制与历史义务继承，不解除生产 NOT_AUTHORIZED。

---

# 0.4.2 EFFECTIVE · V0.42 · 2026-12-22（公开版）

- 增量同步 V0.42 正式版核心修订：DEF-01 修复（M07 approval_text/HMAC 绑定 + strict 模式，向后兼容）；新增 M08 injection_guard（不可信内容标记 + 启发式注入检测）、M09 enforced_entry（单一受控执行入口，S2+ 非 OS 沙箱）；environment.exact_path 兼容 Python 3.13。
- 能力索引增至 25 条（MOD-M08/MOD-M09）；新增 tests/test_v042_modules.py（15 项）。
- 保留限制：FT14 BLOCKED、M09 非 OS 沙箱、M08 启发式、生产 NOT_AUTHORIZED、跨模型 UNKNOWN、L1 2 项继承 error、L2 3 项继承 FAIL、自动版本恢复已知缺陷、前序独立验收证据限制。
- 许可体系不变：PolyForm Noncommercial 1.0.0；历史 MIT / CC BY 4.0 授权不追溯撤销。

---

# 0.4.1 EFFECTIVE · V0.41 · 2026-12-21

## Skills 正式开放试用状态同步公开版 · 2026-12-22 · J-AET-SKILL-TRIAL-01-SUP-01

- 七项工程 Skills（集合 V0.4，内部 0.4.0）由草案阶段同步为正式开放试用：frontmatter `status: released`、`trial_authorization: AUTHORIZED_FOR_TRIAL`；文档状态 RELEASED。
- 允许执行代理在日常工程任务中根据任务性质主动选择相关 Skill、按需加载和受控试用，并记录实际使用中发现的问题。
- 运行验证保留实际状态 UNVERIFIED；生产使用保持 NOT_AUTHORIZED；不代表真实客户端加载验证通过、不代表全部功能已实现、不代表生产环境使用获得授权。
- 全部【待实现】【待验证】、已知缺陷、独立验收 CONDITIONAL PASS、历史义务与能力限制保留；未修改核心模块功能、未变更许可体系。
- 同步范围：七项 Skill 正文、`skills/README.md`、`skills/skill-index.json`、`registry/capabilities.json`/`capabilities.md`、`docs/acceptance-spec.md`、`docs/skill-authoring-spec.md`、`verification/check_toolkit.py`、README/README_EN/STATE/CHANGELOG 及仓库根 README；保留 XUT-AET-PUB-SUP-01 全部公开适配与修复。

## 公开补充发布 · 2026-12-22 · XUT-AET-PUB-SUP-01

- 公开仓库补充：`tests/` 完整单元测试集、`verification/` L0/L2 脚本、`Taskbook-Standard/`、`Taskbook-Templates/` 全部模板与示例、`docs/` 缺项、`examples/`、脱敏 `case-studies/` 以及 Windows/Linux GitHub Actions 配置。
- 公开适配：内部绝对路径改为通用占位；依赖未公开历史归档 `历史版本/AET_V0.321.zip` 的 2 个用例在公开环境显式 skip（不计 PASS）；L2 脚本 3 处过时断言按 V0.41 实际语义更正并实测。
- 版本与能力状态不变：0.4.1 EFFECTIVE、CONDITIONAL PASS、CLOSED_WITH_LIMITATIONS，全部已知限制保留；本次不新增核心能力。

校长按 J-CLOSE-01—06 批准限定生效，总体验收 CONDITIONAL PASS，专项 CLOSED_WITH_LIMITATIONS。任务书规范与模板库 V2.0 在 AET 内部生效。FT14 BLOCKED 及其他限制见 STATE.md。原始验收与失败记录不变，以下为历史记录。


## V0.41（0.4.1）· 2026-12-21 · 有限公开版更新

- 依据 J-CLOSE-01—06 批准为校内 EFFECTIVE（限按已验证能力使用）；独立验收 CONDITIONAL PASS；CLOSED_WITH_LIMITATIONS。
- 新增 M07 `authorization.py` 只读授权核验与 `execution_entry.py`；更新 M01—M06。
- 七项 Skills 更新至 V0.4（内部 0.4.0），slug 不变，`status: draft`；真实客户端加载与运行 UNVERIFIED。
- 能力索引公开子集（19 条）与公开验证脚本 `verification/verify_public.py`；本次补充公开后恢复完整索引 23 条并加入完整测试。
- 保留全部历史义务与失败记录：FT14 BLOCKED、AT19 限定通过、candidate-run 仅隔离测试、17+24+32 项义务。
- 许可分层：V0.41 新文件 PolyForm Noncommercial 1.0.0（代码/Skills）与 CC BY-NC 4.0（文档/模板）；历史 V0.2.3 的 MIT / CC BY 4.0 不撤销。

## V0.2.3 有限公开版 · 2026-12-15

- 历史公开快照（Skills 0.2.1 草案，6 模块）；保留于 Git 历史，按原 MIT / CC BY 4.0 许可继续有效。

# V0.4.0rc1 · 有限自举候选

- 新增隔离文件宿主与外部绑定输入、固定时窗、顺序证据、意图和回执。
- 新增任务书规范及模板 V2.0。旧版有效状态不变。
- 已知失败为 AT16、AT19 缺模拟标志时静态契约漏检，以及旧检查器 C09、C11。详见校内验收记录（未随公开版发布）。

## 0.3.2 EFFECTIVE · 2026-12-20
校长批准为内部工程工具基线。总体验收 CONDITIONAL PASS，保留限制见校内裁决档案（未随公开版发布）。功能代码与测试未改。

## 0.3.2 CANDIDATE · FIX-02
M07 与 M02 保护上级目录。修订七项 Skill、分级模板和验证入口。预检示例在临时副本生成截止时间。

## 0.3.1 CANDIDATE · FIX-01
预检退出码区分阻断和未核验，统一截止边界，修正授权、调用范围、撤销、并发审计、目录比对与探测。详见校内施工记录（未随公开版发布）。

# CHANGELOG — AI Engineering Toolkit

## 0.3.0（2026-12-20，候选 / 待独立验收）

任务：XUT-AET-V03-R1；授权：XUT-AET-V03-R1-J01；执行：WorkBuddy / DeepSeek。基线：`[校内路径]` V0.2.3 候选工作树（只读继承，未修改）。

### 新增
- `modules/authorization.py`（M07）：授权记录只读核验 `evaluate_authorization` / `record_digest`（缺锚 UNVERIFIED；摘要、锚、时间窗、阶段/操作、词法路径根与保护对象；选择性继承自 AET-MIN `authz.py` 的设计，去除信任根写入与环境绑定）。
- `modules/audit.py`：`EventLog(chained=True)` 哈希链（seq/prev_hash/entry_hash）、`verify_chain`、`build_manifest`、`verify_manifest`、`compare_manifests`、`TRUST_LEVELS` 证据强度说明（部分思路继承自 AET-MIN `auditlog.py`）。
- `modules/call_guard.py`：`ScopePolicy`、`assess_call` 三值判定（ALLOW/DENY/UNKNOWN）、高风险工具与越界路径识别；`CallGuard(scope=...)` 在调用前拒绝。
- `modules/budget.py`：`deadline_epoch`、`time_status`、`Budget.time_report/should_stop`、`evaluate_time_spec`；CLI `budget`。
- `modules/lifecycle.py`：状态 `PENDING_AUTHORIZATION / FROZEN / ACCEPTED / EFFECTIVE / CLOSED`，方法 `authorize/freeze/accept/make_effective`，`status_summary()` 区分施工完成/冻结/验收/生效。
- `modules/environment.py`：`runtime_survey` 只读环境调查；CLI `environment`。
- `modules/preflight.py`：文档级 `authorization`（仅 EFFECTIVE 生效，含过期时间）与 `environment`（python_min/tools）层；任务级 `target`（根内边界）与 `stop_conditions`；预算 `absolute_deadline_epoch` 校验；CLI `--now-epoch` 与未生效授权退出 1。
- `registry/`：`capabilities.json`（23 条：7 模块 + 7 Skills + 4 规范 + 2 模板集 + 2 验证 + 1 索引）、`capabilities.md`（生成视图）、`python -B -m registry list|show|search|verify|write-doc`。
- `docs/engineering-principles.md`（V0.3 候选，P1–P18，新增 P15 人类授权/禁止自授权、P16 阻断区分与合理停止、P17 清理归档与版本记录、P18 防止重复调查与递归保障）。
- `docs/acceptance-spec.md`（V0.3 候选，L0/L1/L2 清单与 L3 未执行声明）。
- `Taskbook-Standard/AI Agent 工程任务书编写规范 V1.1.md`、`任务书发布前检查清单 V1.1.md`。
- `verification/check_toolkit.py` 重写为 V0.3 L0 一致性检查器（C01–C13）；`verification/l2_real_entry.py` 真实子进程 L2 验证（15 项）。
- `tests/test_v03_modules.py`、`tests/test_registry.py`、`tests/test_checker_v03.py`。
- `_admin/`：校内授权记录、来源与指纹、施工证据（公开版未包含）。

### 更新
- `modules/__init__.py`：`__version__ = "0.3.0"`。
- `modules/__main__.py`：新增子命令 `authorization` / `environment` / `budget`，preflight 增 `--now-epoch`，未生效授权返回 1。
- `skills/*`（7 项）：`version: 0.3.0`，状态横幅更新，新增「V0.3 工具与能力索引关联」与未加载验证声明；正文流程保留 V0.2.1。
- `Taskbook-Templates/`（8 类）：`template_version: 1.1`，新增可选变量 `stop_conditions` 及对应正文小节，标题 V1.1。
- `templates/*.md`（9 份）：模板版本标注 `0.3.0`。
- `Taskbook-Standard/README.md`：登记 V1.1 候选与 V1.0 原文并存。
- `tests/test_integration.py`：模板版本断言更新为 1.1。

### 继承（只读来源）
- 来自 `[校内路径]`：modules M01–M06 基础实现、7 Skills 正文、9 工程模板、Taskbook V1.0 原文、tests 基础套件、docs 原文（改名为 `*_V0.2.3_继承原文.md` 保留）、case-studies 18 例 + INDEX/README、examples、verification 结构说明。
- 来自 AET-01 `aet/`：authz / auditlog / paths 的思路与最小函数（已重写适配，未复制运行时链、授权状态或环境绑定）。
- 未继承：旧版 `.git` 历史、`_private/`、`对话原文/`、临时同步目录、V0.2.3 字节副本目录、WP01 运行时链与已消费授权。

### 暂缓 / 未完成
- L3 多客户端真实 Agent 测试、真实数据库备份恢复演练、Skills 真实客户端加载：UNVERIFIED。
- V1.1 规范的 Word 版同步、SOP 级文档全量重审：未做。
- WP01/REC04 迁移、AET-MIN F25/F26、旧版归档、GitHub 清理与发布：未授权，未做。

### 移除/清理
- 继承副本中的 `__pycache__`、`.pyc`；本轮临时脚本已删除；临时测试目录由测试自动清理。
