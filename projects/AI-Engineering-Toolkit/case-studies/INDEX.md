# 工程案例索引

0.3.1 核对共有 20 份 case-001 至 case-020 文件，包含候选记录。历史映射及待展开行不重复计数。原项目路径只作历史定位，已取消或无法访问的项目不作为运行依赖，未核实的取消状态记 UNKNOWN。

> 建立日期：2026-11-29（子代理 C）。案例来源均为本机参考项目的真实文档记录，证据以引用的文件为准。
> 映射编号采用《工程原则对照》P1~P14（V0.2 起新增 P12~P14）。
> 2026-11-30 增补（子代理 B，V0.2 夜间任务）：正式案例扩至 case-001~case-007；新增 GameAutoQA 为第六个参考项目来源。
> 2026-11-30 V0.2.1 增补（主代理整合）：case-008~015 入索引（其中 case-010/013/015 为候选，证据不足如实登记）；Sol 专项审计作为 case-012 来源。

## 案例列表

| 编号 | 标题 | 来源项目 | 映射工程原则 | 状态 |
|---|---|---|---|---|
| case-001 | stop.bat 双重假阴性：自动化全绿但真实入口停止失败 | AI Workspace Manager | P1、P2、P4、P5、P7 | 已展开（见 `case-001-stopbat-false-negative.md`） |
| case-002 | 正式库混入人工验收测试数据：「111」模板事件与只读基线核对 | AI Prompt Manager | P3、P7 | 已展开（见 `case-002-apm-prod-db-test-data.md`） |
| case-003 | 跳过与失败与未测试是三种状态：「浏览器未安装误记为失败」与「假通过回读验证」 | GameAutoQA（主）＋ AI-Agent-Watchdog、AI-Toolchain-Manager（对照） | P7、P1 | 已展开（见 `case-003-skip-not-pass.md`） |
| case-004 | 本地 60/60 全绿但纯净系统安装从未发生：一键养鱼的「真实完成」口径防线 | 一键养鱼（明天再说科技有限公司/） | P1、P6、P7 | 已展开（见 `case-004-clean-vm-missing.md`） |
| case-005 | 供应商侧拒绝与限额导致并行计划两连中断：预案降级、缩小重派与接力启动 | AI-Engineering-Toolkit 自身（主）＋ 一键养鱼（台账 DS-002）、AI-Agent-Watchdog（现场佐证） | P10、P14、P12 | 已展开（见 `case-005-supplier-invalid-response.md`） |
| case-006 | 原生客户端日志含正文、命令与凭证：采集链路的字段级白名单纪律 | AI-Agent-Watchdog（主）＋ AI-Toolchain-Manager、AI Workspace Manager、AI Prompt Manager（对照） | P11、P5 | 已展开（见 `case-006-native-log-secrets.md`） |
| case-007 | 跨会话接力零重建：V0.1→V0.2 夜间开发交接与成果整合实例 | AI-Engineering-Toolkit 自身（主）＋ AI Workspace Manager、GameAutoQA（对照） | P10、P12、P13、P14 | 已展开（见 `case-007-cross-session-handoff.md`） |
| case-008 | 数据隔离失效路径：断言屏障在优化模式下消失、破坏性镜像与活跃库备份 | 本机参考项目真实文档（详见案例 §九） | P3、P7 | 已展开（见 `case-008-data-isolation-safety.md`，V0.2.1） |
| case-009 | 证据脱敏与凭证泄露处置：三形态分存与逐位置回读 | 本机参考项目真实文档（详见案例 §九） | P11、P7 | 已展开（见 `case-009-evidence-redaction.md`，V0.2.1） |
| case-010 | 进程身份与停止安全：PID 复用、进程树误杀与实例口径 | 证据不足（候选登记，未展开事件） | P4、P2 | 候选（见 `case-010-process-identity-safety.md`，V0.2.1） |
| case-011 | 验收结论纪律：状态超前宣称与必测项跳过 | AI-Engineering-Toolkit 自身（audit-report-v0.2 F9/F10） | P7、P1 | 已展开（见 `case-011-acceptance-verdict-discipline.md`，V0.2.1） |
| case-012 | 多模型工具链参数不兼容：output 上限、推理级别、协议转换与并发隔离 | `[本机路径]`（Sol，证据分级 A/B/C） | P10、P14 | 已展开（见 `case-012-provider-param-incompatibility.md`，V0.2.1） |
| case-013 | 多代理写入隔离越权：白名单仅靠提示词约束的失效路径 | 证据不足（候选登记，未展开事件） | P14、P12 | 候选（见 `case-013-write-isolation-violation.md`，V0.2.1） |
| case-014 | 工具发现证据分级与超时分诊：`--max-depth 5`、673 条 depth_limited | AI-Toolchain-Manager（`README.md`、`docs/ROUND4-ACCEPTANCE.md`、`docs/KNOWN-ISSUES-ROADMAP.md`） | P2、P6 | 已展开（见 `case-014-tool-discovery-evidence-levels.md`，V0.2.1） |
| case-015 | 检查点完整性与固定路径索引节号冲突 | 证据不足（候选登记，未展开事件） | P12、P10 | 候选（见 `case-015-checkpoint-integrity.md`，V0.2.1） |

## V0.2.2 补充与历史映射

| 案例 | 任务书标识 | 来源等级与状态 |
|---|---|---|
| [case-016 重复工具调用](case-016-repeat-tool-calls.md) | CASE-A、C | 交接摘要。触发、调用链及费用待核。合成回归独立记载 |
| [case-017 Windows 中文路径](case-017-windows-path-encoding.md) | CASE-B | 交接摘要。本地 Unicode 复用和损坏输入回归 |
| [case-018 Muse 静态审计](case-018-muse-static-audit.md) | CASE-D | 案例候选，安全门原始触发证据未取得 |
| [case-019 低资源保护](case-019-resource-and-independent-acceptance.md) | CASE-I | 已回查来源项目报告。工具包回归使用注入环境样本 |
| [case-020 整改量化](case-020-remediation-median.md) | CASE-J | 已回查来源报告。可用内存样本与中位数可复算 |
| [case-005](case-005-supplier-invalid-response.md) 与 [case-012](case-012-provider-param-incompatibility.md) | CASE-E、G | 供应商及接口历史证据，风险参数化 |
| [case-007](case-007-cross-session-handoff.md) 与 [case-015](case-015-checkpoint-integrity.md) | CASE-F、H、K | 接力、约束作用域与证据缺失 |
| [case-010](case-010-process-identity-safety.md) | C12 | 进程身份候选。模拟 PID 复用验证 |

原始证据、已回查报告、摘要与合成回归的定位见 [V0.2.2 证据索引](../docs/v0.2.2/evidence-index.md)。

## 候选案例（历史待办）

| 编号（暂用） | 标题 | 来源项目 | 映射工程原则 | 状态 |
|---|---|---|---|---|
| 候选-01 | Codex 回合投影现场长测出现六段共约 289.6 分钟覆盖缺口，来源异常缺少固定错误分类 | AI-Agent-Watchdog（`V0.1/field_runs/2026-11-27/现场测试报告.md`「Codex 回合历史覆盖缺口」；台账 ISS-015 高） | P1、P6 | 待展开 |
| 候选-02 | 正式库中出现人工验收测试数据（自定义模板 `111`），隔离实例纪律事后补救 | AI Prompt Manager（`docs/ACCEPTANCE_REPORT_V0.1.0.md` §三.6） | P3 | 已展开（case-002，2026-11-30） |
| 候选-03 | 本地自动化 60/60 通过但真实 VM 验收未执行，进度表明确区分「本地通过/真实未验收」防夸大 | 一键养鱼（`PROGRESS.md` 模块状态表 M7、末行纪律） | P1、P6、P7 | 已展开（case-004，2026-11-30） |
| 候选-04 | GUI 扫描按钮 `KeyError: max_depth`：弹窗键与配置函数键名契约漂移，靠正式入口端到端才暴露 | AI-Toolchain-Manager（`docs/KNOWN-ISSUES-ROADMAP.md` BUG-010） | P2、P5、P7 | 待展开 |
| 候选-05 | `safe_id()` 丢弃中文字符导致 `components` 唯一键冲突（中文环境命名规范反例） | AI-Toolchain-Manager（`README.md` 第三轮返工状态 BUG-013） | P5 | 待展开 |
| 候选-06 | 主代理失败但部分子代理继续工作/未启动（AWM 子代理 C 首次因并发限额未启动后补发成功；台账 DS-002 因上游 503 缩小重派；Watchdog 现场记录 3 回合中断 2 回合失败）——尚无「主代理中断而子代理继续推进」的直接书面事件 | AI Workspace Manager（`docs/开发进度记录.md` §多代理消耗统计）＋ 总台账 ISS-022 ＋ AI-Agent-Watchdog（现场测试报告） | P10、P14 | 待补充证据（2026-11-30 登记） |
| 候选-07 | 真实登录成功但托管任务无法继续：Watchdog 托管续接仅经模拟供应商验证（真实 Codex 进程 + 本地模拟 429 续接通过），生产账户/付费供应商/跨供应商续接受控现场验收未做，现场长测托管任务数为 0 | AI-Agent-Watchdog（`V0.1/docs/验收报告.md` §26/§33；`field_runs/2026-11-27/现场测试报告.md`「托管任务数为 0」；台账 ISS-016 高） | P6、P1 | 待补充证据（2026-11-30 登记；需真实账户受控试验后才可展开） |
| 候选-08 | 跨平台项目交接与固定工作目录：GameAutoQA install.bat/install.sh 以 `cd /d "%~dp0"`/`cd "$(dirname "$0")"` 锚定工作目录 + `chcp 65001`，install.sh 对 WebKit 安装失败容错（`|| true`）；一键养鱼修复中文 PS1 在 PowerShell 5.1 的编码问题（UTF-8 BOM）；V0.1 调研曾「未能定位」小游戏测试器项目（DEC-06），2026-11-30 经用户确认路径后关闭——教训：交接必须锚定绝对路径，不能靠名称/线索推断 | GameAutoQA（`install.bat`/`install.sh`/`start.bat`/`start.sh`）＋ 一键养鱼（`PROGRESS.md` 本轮完成 #9）＋ 本工具包（`research/reference-projects-index.md` §6、`docs/pending-confirmations.md` DEC-06） | P2、P10、P12 | 待展开（2026-11-30 登记；脚本证据充分，故未编造失败事件，按正面范式+交接事件合并候选） |

## 选取与展开规则

1. 案例必须来自真实发生的工程事件，注明来源文件与关键引文；不确定处标注「不确定/待核实」。
2. 一个案例聚焦一个可复用的教训，映射尽量少的工程原则（1~5 条），避免原则堆砌。
3. 候选案例升级为正式案例时才创建文件，编号顺延（case-002、case-003……），并回填本索引。
4. 展开新案例前先核对来源文档是否已被后续轮次更新（参考项目存在多轮整改，快照可能过期）。
