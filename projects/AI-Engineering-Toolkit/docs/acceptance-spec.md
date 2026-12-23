# 验收规范（Acceptance Spec）V0.43 候选增量

| 项目 | 内容 |
|---|---|
| 文档版本 | 0.4.3 |
| 状态 | CANDIDATE · AET V0.43 建设 / AET V0.43 建设授权 授权建设候选，未生效；V0.42（0.4.2）EFFECTIVE 与 V0.41（0.4.1）为历史生效基线 |
| 本轮依据 | 前置调查 `AET V0.43 建设-PRE-01` D03 RC-03/04/09 与 D06 BLK-01 |
| 继承来源 | `docs/acceptance-spec_V0.2.3_继承原文.md`（四层 L-A~L-D 与 L0–L3 口径保留） |
| 适用范围 | 本工程模块、CLI、Skills、规范与模板 |

## 1. 分层与含义

| 层级 | 做什么 | 命令 / 证据 | 不能证明什么 |
|---|---|---|---|
| L0 静态骨架 | 目录、文档、注册表、版本号、Skill 结构与陈旧引用 | `python -B verification/check_toolkit.py` | 任何功能可用性 |
| L1 自动化测试 | 模块函数级正常/异常路径 | `python -B -m unittest discover -s tests -p "test_*.py" -v` | 真实入口、真实环境 |
| L2 真实入口 | 真实子进程执行 CLI、受控临时目录、退出码与输出核对 | `python -B verification/l2_real_entry.py` | 多客户端真实 Agent 行为 |
| L3 多客户端真实 Agent | 不同模型/客户端实际使用索引与 Skills | 本轮未执行，记 UNVERIFIED | — |

规则：上层未通过不得越层宣布通过；必测项跳过时不得写该层通过。结构检查通过（`structure=PASS`）不等于合规（`compliance`）、授权（`authorization`）或运行时准入（`runtime_admission`）。

## 2. 本轮必测清单

### L0（由 VER-01 自动检查）
1. 必需目录与根文件存在：`modules/`、`skills/`、`docs/`、`templates/`、`Taskbook-Standard/`、`Taskbook-Templates/`、`registry/`、`verification/`、`tests/`、`examples/`、`case-studies/`、`README.md`、`STATE.md`、`CHANGELOG.md`、`_admin/`。
2. 七项 Skill 存在且 frontmatter `name` 与目录一致、`version` 为 0.4.0、`status` 为 released、`trial_authorization` 为 AUTHORIZED_FOR_TRIAL，含“状态：正式开放试用”横幅、`## V0.4 执行契约与工具索引（有限生效）`、`## 变更记录`；运行验证 UNVERIFIED，生产使用 NOT_AUTHORIZED。
3. `docs/engineering-principles.md`、`docs/acceptance-spec.md`、`docs/skill-authoring-spec.md` 存在；`docs/` 保留 V0.2.3 继承原文。
4. `Taskbook-Standard` 存在 V2.0 及历史 V1.1 规范 md 与发布前检查清单；`Taskbook-Templates` 八类模板 JSON/MD 成对，`template_version` 一致为 2.0，占位符与元数据变量一致；`examples/t1..t4` 内嵌 JSON 与文件一致。
5. `registry/capabilities.json` 条目字段齐全，`registry/capabilities.md` 与 JSON 同步。
6. 版本一致性（V0.43 候选态）：`modules.__version__ == STATE 版本 == README 版本 == 0.4.3` 且 `CANDIDATE_ONLY = True`；V0.42（0.4.2）EFFECTIVE 为前版生效基线，V0.41（0.4.1）为历史基线；源码中不残留 `0.2.1/0.2.2/0.2.3` 作为当前版本声明（继承原文与变更记录除外）。
7. Skills 中的相对引用（`../../case-studies/`、`../../docs/`、`../../modules/`、`../../templates/`、`../../skills/`）目标存在（继承原文目录中的历史链接除外，仅 WARN）。
8. 无本轮遗留的 `__pycache__`、`.pyc`、临时探针文件（WARN）。

### L1（模块单测）
对 M01–M07（含新增 `authorization`）分别覆盖：正常输入、异常输入（缺字段、越界、过期、篡改）、边界行为；记录实际运行数、通过、失败、跳过。历史 59 项与新增 20 项合并计入，数量不是目标。

### L2（真实入口，VER-02）
至少覆盖：① 正常静态预检（ok=true，运行条件未核验退出 3）；② 缺失/不符合要求的任务书（退出 1/2）；③ 未授权或超范围操作（authorization DENIED 退出 1、无锚 UNVERIFIED 退出 3、preflight 声明未生效授权退出 1）；④ 预算异常或停止条件（预算超额 BLOCKED、时间窗耗尽退出 1）；⑤ 实际证据文件检查（PASS 退出 0、改后 FAIL 退出 1、不可读 BLOCKED）；⑥ 交接与生命周期（COMPLETED→FROZEN→ACCEPTED→EFFECTIVE，CLI handoff 只读）；⑦ 范围判定（ScopePolicy 拒绝先于调用）；⑧ 索引查询与一致性（`registry verify` 退出 0）。

### 退出码与证据采集口径（RC-04）
- 每次真实入口测试必须同时登记命令、`returncode`、stdout/stderr 原文与时间戳；L2 使用 `--out` 写出含 `code/name/status/detail/raw` 的原始 JSON 证据。退出码语义按入口定义，不得为制造 PASS 改写预期、删除测试或隐瞒非 0 退出码。
- 静态预检声明未生效授权时，V0.42 起 `ok=true, execution_allowed=false, authorization.status=BLOCKED` 且 CLI 退出 1；输入解析错误退出 2；历史 L0-6 中的“未核验退出 3”仅作 V0.41 历史口径保留。

### 测试过程异常识别（RC-09）
- 单元测试或 L2 出现 `ERROR`、超时、FileNotFoundError、路径硬编码或环境变量污染时，必须区分“测试夹具/环境异常”与“产品功能缺陷”，逐项登记原始错误并复跑定位，不得直接标记通过或删除该项。

### 跳过、失败与未执行
- 每项分别记录 `PASS / FAIL / SKIP / UNVERIFIED / BLOCKED` 及原因；Windows 无符号链接权限导致的 skip 保留为合法跳过项；
- 未执行项（L3、Skills 真实客户端加载、真实数据库恢复演练）在报告与 `STATE.md` 如实写 UNVERIFIED；
- 失败项若有阻断影响必须修复并回归；非阻断项登记为已知问题。

## 3. 证据与报告

- 原始输出保存在 `历史版本/_admin/FIX-02.7z`（L0、L1、L2、registry verify、历史保护核对）；
- 普通日志、哈希记录、哈希链与独立可信证据按 `modules/audit.py` 的说明区分，不混称；
- 验收报告使用 `templates/acceptance-report-template.md`；结论只写实际达到的层级与覆盖范围。

## 4. 独立验收

修订候选时撤销相关验收并保存历史，回归后重新冻结再独立验收。测试数量不替代覆盖证据。施工方自检仅构成候选成果提交；最终验收由非施工方独立开展，校核技术质量、执行合规、证据充分性、交付完整性与总体可用性。执行方不得自批验收、自动宣布通过或自动启动下一轮整改。

## 变更记录

- 0.3.0-candidate（2026-12-20）：继承 V0.2.3 四层口径，按 V0.3 实际产物更新 L0/L1/L2 清单、必测项与证据位置；L3 明确为本轮未强制、未执行。

## V0.41 内部使用限制

验收以外部回读为准。比对 ledger 中相同序号的 intent 和 result、实际文件及独立摘要。缺回执时按未知处理，禁止重复执行。AT01—20 的实测层级和失败记录见 D04，本轮总体验收 CONDITIONAL PASS。
