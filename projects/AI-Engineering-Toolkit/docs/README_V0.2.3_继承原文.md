> **历史原文阅读说明 / Historical snapshot notice (2026-12-22)**
>
> 下方保留 V0.2.3 README 原文及原始链接。原链接以旧版项目根目录为基准，部分历史资产未公开或已迁移，不应视为现行导航。The original text and links below are preserved; some targets are historical or unpublished.

## 现行入口 / Current navigation

- [AET V0.41 中文说明](../README.md) · [English](../README_EN.md)
- [工程任务书现行公开入口](../../Engineering-Task-Templates/README.zh-CN.md)
- [docs/skill-authoring-spec.md](../docs/skill-authoring-spec.md)
- [case-studies/case-001-stopbat-false-negative.md](../case-studies/case-001-stopbat-false-negative.md)
- [skills/README.md](../skills/README.md)
- [modules/README.md](../modules/README.md)
- [templates/README.md](../templates/README.md)
- [verification/README.md](../verification/README.md)
- [case-studies/INDEX.md](../case-studies/INDEX.md)
- [tests/README.md](../tests/README.md)
- [Taskbook-Standard/README.md](../Taskbook-Standard/README.md)
- [Taskbook-Templates/README.md](../Taskbook-Templates/README.md)
- [examples/README.md](../examples/README.md)
- [examples/verify-skeleton.md](../examples/verify-skeleton.md)
- [case-studies/README.md](../case-studies/README.md)
- [docs/engineering-principles.md](../docs/engineering-principles.md)
- [docs/module-interface-plan.md](../docs/module-interface-plan.md)
- [docs/acceptance-spec.md](../docs/acceptance-spec.md)
- [docs/known-issues.md](../docs/known-issues.md)
- [docs/pending-confirmations.md](../docs/pending-confirmations.md)
- [docs/phase-report-v0.1.md](../docs/phase-report-v0.1.md)

以下旧版目标在当前公开树中无同路径对应项（不推定已删除或已迁移）：

- `V0.2.3/README.md`
- `_private/README.md`
- `_private/执行档案/README.md`
- `docs/v0.2.3/README.md`
- `research/README.md`
- `docs/README.md`
- `docs/architecture.md`
- `docs/v0.2.2/README.md`
- `docs/roadmap.md`
- `docs/phase-report-v0.2.md`
- `docs/audit-report-v0.2.md`
- `docs/phase-report-v0.2.1.md`
- `docs/audit-report-v0.2.1.md`
- `docs/remediation-matrix-v0.2.1.md`
- `docs/controlled-trial-v0.2.1.md`
- `docs/handoff-v0.2.1.md`
- `docs/final-delivery-v0.2.1.md`
- `research/reference-projects-index.md`

---

> **工程资产治理入口（XUT-ADM-GOV-01，2026-12-16）**
> - 当前版本查阅集合：**[V0.2.3/README.md](V0.2.3/README.md)**（CANDIDATE，本地整改完成待验收；字节一致副本）
> - 内部资料与历史档案：**[_private/README.md](_private/README.md)**；档案索引 **[_private/执行档案/README.md](_private/执行档案/README.md)**（2026-12-16 FIX-01 实际整理，历史研究档案已分类移入 `_private/`）
> - 治理时状态（未改变）：PRE-01 CLOSED_WITH_LIMITATIONS；PRE-01-FIX-01 NOT_REQUIRED；ACC-01 PENDING_APPROVAL；V0.3 PROPOSED；完整技术验收 NOT_FULLY_ACCEPTED；公开状态 PUBLIC_WITH_LIMITATIONS；AET-V2 研究分支 SUSPENDED；正式工程施工/真实 Agent 测试/GitHub 新版发布 NOT_AUTHORIZED。
> - 本次治理不构成 ACC-01 执行授权，不创建不存在的 V0.3 目录。以下为原 README 正文，未改动。

---

# AI Engineering Toolkit

跨 AI 编程客户端的通用工程工具包：Skills、可复用模块、工程规范、自动化验收工具与真实工程案例。

> **当前工作区版本 V0.2.3，供本地审阅**
> 六个逻辑模块提供可显式调用的本地 Python 接口。七项 Skill 为独立的 V0.2.1 草案批次。两项任务书配套产品为 V1.0 内部试用稿。测试、边界与遗留事项见 [V0.2.3 交付记录](docs/v0.2.3/README.md)。
> **L2 / L3 真实环境验收未执行，不得作为成熟产品使用**。状态纪律见 [docs/skill-authoring-spec.md](docs/skill-authoring-spec.md)。

## 它解决什么问题

AI 辅助开发中最常见的四类工程事故：

1. **自动化全绿，真实环境翻车**——测试用 `--no-browser` 起服务，用户双击 bat 启动却失败（真实案例见 [case-studies/case-001-stopbat-false-negative.md](case-studies/case-001-stopbat-false-negative.md)）；
2. **进程误杀**——按名称模糊匹配 taskkill，杀错进程；
3. **测试污染正式数据**——自动化测试直接写入生产库；
4. **交接丢上下文**——无人值守任务中断后无人能接续。

工具包提供分级验收、测试隔离和工作接力规范，并可在本地脚本中调用任务预检、进程身份只读校验、调用防护、预算、检查点与证据接口。

## 目录地图

| 目录 | 用途 | 说明 |
|---|---|---|
| [skills/](skills/README.md) | 七个工程 Skill（草案） | 软件验收 / 应用生命周期 / 数据安全 / 工具发现 / 项目交接 / 多代理协作 / 发布就绪 |
| [modules/](modules/README.md) | 公共代码模块 | M01～M06 的可调用接口与配置 |
| [templates/](templates/README.md) | 模板家族 9 份 | 检查点 / 阶段报告 / 任务分工 / 子代理交付 / 审计报告 / 发布检查 + 原有 3 份 |
| [verification/](verification/README.md) | 自动化验收工具 | L0 自检 C0~C13（104 项）+ L1 测试 25 项 |
| [case-studies/](case-studies/INDEX.md) | 真实工程案例及候选线索 | 依证据等级登记，合成案例单列 |
| [research/](research/README.md) | 参考项目调研与市场调研 | 6 项目索引（含 GameAutoQA 建档）+ 候选模块清单 |
| [docs/](docs/README.md) | 规范、架构、路线图、报告 | 本阶段主体交付 |
| [tests/](tests/README.md) | 工具包自身测试 | 既有 L1、模块和集成测试 |
| [Taskbook-Standard/](Taskbook-Standard/README.md) | 任务书编写规范 V1.0 | Word、Markdown、发布前检查清单与模型自检 |
| [Taskbook-Templates/](Taskbook-Templates/README.md) | 任务书模板库 V1.0 | 八类模板、JSON 元数据及 T1～T4 示例 |
| [examples/](examples/README.md) | 使用示例 | 自检工具使用示例 |

## 快速开始

```bash
# L0 骨架自检（在本仓库根目录执行）
python -B verification/check_toolkit.py

# 运行自检工具自身的测试
python -B tests/run_tests.py

# 测试六个模块与配套产品
python -B -m unittest discover -s tests -p "test_*.py" -v

# 检查示例任务书
python -B -m modules preflight Taskbook-Templates/examples/t3-multi-agent.json --root .
```

退出码 0 且 `SUMMARY: FAIL=0` 表示骨架结构完整。注意：**L0 通过只代表结构合格，不代表任何功能验收通过（原则 P1）**。详见 [examples/verify-skeleton.md](examples/verify-skeleton.md)。

> **重要（V0.2.1 的由来）**：V0.2 的 81 项全绿 + 18 项测试通过，并**没有**发现规范正文的安全隐患——这些隐患是人工静态审查发现的（见 [case-studies/](case-studies/README.md)）。自动化检查不能替代语义审查。

## 核心文档

| 文档 | 内容 |
|---|---|
| [docs/architecture.md](docs/architecture.md) | 总体架构设计（分层、工作流、设计决策） |
| [docs/engineering-principles.md](docs/engineering-principles.md) | 工程原则 P1–P14（唯一事实源，规范性文件） |
| [docs/skill-authoring-spec.md](docs/skill-authoring-spec.md) | Skill 编写规范 |
| [docs/module-interface-plan.md](docs/module-interface-plan.md) | 历史接口规划，当前实现见 modules |
| [docs/v0.2.3/README.md](docs/v0.2.3/README.md) | V0.2.3 主报告、整改矩阵、证据与接力入口 |
| [docs/v0.2.2/README.md](docs/v0.2.2/README.md) | V0.2.2 历史交付与原始证据 |
| [docs/acceptance-spec.md](docs/acceptance-spec.md) | 自动化验收规范（L0→L3 分级门槛；L-A~L-D 项目验收衔接） |
| [docs/roadmap.md](docs/roadmap.md) | 开发路线图（V0.1→V1.0，含 V0.2.1） |
| [docs/known-issues.md](docs/known-issues.md) | 已知问题及风险清单 |
| [docs/pending-confirmations.md](docs/pending-confirmations.md) | 待确认项清单（DEC-01~13 正式裁决） |
| [docs/phase-report-v0.1.md](docs/phase-report-v0.1.md) | V0.1 阶段开发与验收报告 |
| [docs/phase-report-v0.2.md](docs/phase-report-v0.2.md) | V0.2 阶段开发与验收报告（含 V0.2.1 修订记录） |
| [docs/audit-report-v0.2.md](docs/audit-report-v0.2.md) | V0.2 独立审计报告（含 V0.2.1 更正记录） |
| [docs/phase-report-v0.2.1.md](docs/phase-report-v0.2.1.md) | V0.2.1 整改报告（整改落盘完成，待人工验收） |
| [docs/audit-report-v0.2.1.md](docs/audit-report-v0.2.1.md) | V0.2.1 独立审计报告 |
| [docs/remediation-matrix-v0.2.1.md](docs/remediation-matrix-v0.2.1.md) | 99 项 × 11 任务销账矩阵 |
| [docs/controlled-trial-v0.2.1.md](docs/controlled-trial-v0.2.1.md) | 六份新增模板受控试填记录（非真实项目验收） |
| [docs/handoff-v0.2.1.md](docs/handoff-v0.2.1.md) | 跨客户端接力恢复记录 |
| [docs/final-delivery-v0.2.1.md](docs/final-delivery-v0.2.1.md) | 最终交付报告与剩余未验证事项 |

## 工程原则（速览）

P1 自动化通过≠验收通过 · P2 必须测真实启动入口 · P3 测试不污染正式数据 · P4 停止前校验进程身份 · P5 异常报告含原因与指引 · P6 模拟≠真实 · P7 未验证不标通过 · P8 冻结后修改进新版本 · P9 多代理三模式默认节能 · P10 不假设 Token 无限 · P11 免费功能不隐瞒安全风险 · **P12 逐步落盘 · P13 阶段报告 · P14 受控并行开发**

完整定义与落实位置见 [docs/engineering-principles.md](docs/engineering-principles.md)。

## 与现有项目的关系

本工具包**只读参考**以下项目（不迁移、不重构其源代码）：AI Workspace Manager、AI Prompt Manager、AI-Agent-Watchdog、AI-Toolchain-Manager、一键养鱼、全自动小游戏测试器（GameAutoQA）。调研结论见 [research/reference-projects-index.md](research/reference-projects-index.md)。

**生态分工（DEC-07）**：AI 研发生态项目总台账是项目登记与状态权威数据源；AWM 负责工作空间管理；ATM 负责工具链管理；Toolkit 负责工程规范与公共能力。

## 版本控制

- V0.2.1 起建立本地 Git 仓库（DEC-02），初始基线为真实 V0.2 状态（commit `efb16a7`）。
- 未配置远程仓库，**不推送**。
- 未伪造 V0.1 历史。

## 多代理协作说明

V0.1 构建采用"主代理 + 三子代理并行"；V0.2 采用"主代理 + A/B/C 子代理 + 降级接管"；V0.2.1 由 OpenCode 接力，按 R01–R11 分批派发子代理（文件白名单隔离）。档案见各阶段报告。

## 待用户确认

现有裁决与待办见 [docs/pending-confirmations.md](docs/pending-confirmations.md)。KI-19 原证恢复延期。KI-20 保留待授权状态。V0.2.1 和 V0.2.2 的用户审阅证据单独登记。
