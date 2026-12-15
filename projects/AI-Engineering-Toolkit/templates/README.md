# templates/ — 工程及交付模板

## 用途

所有示例均为演练占位。文中的公开版检查命令从 Toolkit 目录运行，仅检查发行结构；历史 L0 及其他项目测试必须按相应原始规范另行完成。项目问题和决策记录请写入自己的工作副本。

提供可直接复制使用的标准模板，保证各项目产出的结构一致性，使验收工具与交接流程有稳定的解析目标。

## 当前内容（9 份：6 新 + 2 旧 + skill-template）

| 模板 | 用途 | 使用场景 |
|---|---|---|
| [skill-template/SKILL.md](skill-template/SKILL.md) | Skill 标准骨架模板（含六必备章节与填空说明） | 新建任何 Skill 时复制 |
| [acceptance-report-template.md](acceptance-report-template.md) | 验收报告模板（等级/环境/步骤/异常/结论） | 每次验收（L1–L3）留证 |
| [handoff-note-template.md](handoff-note-template.md) | 接力说明模板（检查点衔接/固定路径索引/待确认/恢复方法/跨平台注意） | 无人值守任务、中断恢复、跨平台接力（P10） |
| [checkpoint-template.md](checkpoint-template.md) | 每步落盘检查点模板（当前步骤/已完成/下一步/阻塞/恢复方法/恢复依据） | 每完成一个独立步骤立即填写落盘（P12） |
| [phase-report-template.md](phase-report-template.md) | 阶段开发报告模板（P13 七要素） | 每个阶段随进展落盘更新，不得项目结束才补写（P13） |
| [multi-agent-assignment-template.md](multi-agent-assignment-template.md) | 多代理任务分工模板（主代理职责/子代理五要素/并发依据/审计/接力预案） | 派发前由主代理填写并做白名单冲突检查（P14） |
| [subagent-delivery-template.md](subagent-delivery-template.md) | 子代理交付说明模板（清单/白名单零写入声明/真实自检/遗留/待确认） | 子代理完工向主代理交接（P14） |
| [audit-report-template.md](audit-report-template.md) | 独立审计报告模板（范围/只读方法/逐项发现/三态结论/建议） | 独立审计角色逐项核对（P14；审计者不承担开发） |
| [release-checklist-template.md](release-checklist-template.md) | 发布前检查清单与证据包模板（冻结基线/版本一致性/证据绑定/风险披露/哈希/交付边界） | 发布前逐项核对（配合 release-readiness，P8/P7/P11） |

## 使用规则

- **复制使用，不原地填写**：把模板复制到目标位置后填空；模板本体保持干净；
- **模板本体修改视为接口变更**：须升模板版本号，并同步检查依赖它的规范（acceptance-spec、skill-authoring-spec）、Skills 流程小节与检查脚本 checker（P8 精神；V0.2 新增六份模板被 checker C9 项校验）；
- 模板中 `<!-- ... -->` 注释与「填写提示」行是填写指引，交付产物中应删除；
- **检查点 → 接力 → 阶段报告的链条（P12/P13）**：执行中每步落盘 [checkpoint-template.md](checkpoint-template.md)（建议存 `<项目根>/checkpoints/`）→ 会话交接用 [handoff-note-template.md](handoff-note-template.md)（「上次检查点」字段引用最近检查点）→ 阶段收尾用 [phase-report-template.md](phase-report-template.md) 汇总；
- **多代理链条（P14）**：派发前填 [multi-agent-assignment-template.md](multi-agent-assignment-template.md)（白名单互不重叠）→ 子代理交付用 [subagent-delivery-template.md](subagent-delivery-template.md)（含零写入声明）→ 独立审计用 [audit-report-template.md](audit-report-template.md)（只读）；
- 新增模板须在本 README 登记并说明适用场景；示例值一律用 `<占位符>`，不得写真实凭据。

## 扩展说明

- V0.2 已产出六份新模板（checkpoint / phase-report / multi-agent-assignment / subagent-delivery / audit-report / release-checklist）；仍为候选：模块 README 模板、case study 模板（随对应 Skill 晋升一并产出）；
- 模板与 L0 自检的关系：checker 会校验必需模板存在（C5 项），并校验 V0.2 六份新模板存在且非空（C9 项，V0.2 新增）——删除或改名会触发 FAIL。
