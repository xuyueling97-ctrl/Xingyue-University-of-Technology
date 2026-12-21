# AI Agent 工程任务书编写规范 V1.1

| 项目 | 内容 |
|---|---|
| 产品版本 | V1.1 |
| 状态 | EFFECTIVE · AET V0.3.2 内部基线，依据 XUT-AET-V032-CLOSE-01 |
| 继承来源 | `AI Agent 工程任务书编写规范 V1.0.md` 及其 Word 原文（保留为历史原文，不改写） |
| 适用对象 | 本地或云端 AI Agent 的工程任务书编写、审查与交付 |
| 设计边界 | 客户端中立、供应商中立；Markdown 为准，V1.1 的 Word 版尚未同步生成 |

V1.1 在 V1.0 的 11 字段契约上做**分级写法**与**授权/停止/环境显式化**，不改变 V1.0 字段语义、不强制所有任务使用同等规模的文档与审批（P16）。

## 1. 分级写法（按风险与规模增减约束，而非一律加文档）

| 级别 | 适用 | 必须写清 | 可省略/从简 |
|---|---|---|---|
| 简洁版（T1） | 低风险、单文件、短时可逆 | 目标与完成判据、范围边界、验收方式、交付位置 | 阶段报告、正式检查清单、独立复核（由决策人注明） |
| 标准版（T2） | 调查、局部修复 | 目标、范围、输入、复现或调查步骤、交付、验收、恢复、授权与预算、停止条件 | 无绝对时限时可省截止时刻 |
| 协作版（T3） | 多阶段或委派 | T2 加操作对象、授权来源、责任分配、禁止项、绝对截止时间 | 可复用已批准分工和检查点 |
| 严格版（T4） | 高风险、正式验收、发布、归档、涉及受保护资产 | T3 要求 + 独立验收人、恢复方案、绝对截止时间、明确禁止清单与逐项授权 | — |

任务级别写入 `task_level`（单任务字段或文档级默认）；未声明级别时 `preflight` 对合规层给 UNVERIFIED，不默认当作低风险放行。

## 2. 机器预检结构（各级均用 11 个契约字段，人工短文按第 1 节）

`task_id`、`objective`、`baseline`、`inputs`、`outputs`、`permissions`、`constraints`、`dependencies`、`budget`、`acceptance`、`recovery`。缺省列表用 `[]`，授权与预算用对象，未知量写 `UNKNOWN` 并说明影响。

| 字段 | 编写要求（V1.1 强调） |
|---|---|
| task_id / objective | 唯一标识；说明要解决的实际问题、可判定的成功结果与明确不做的范围 |
| baseline | 已批准事实、版本、工作根；候选/待批准内容单列为 proposed |
| inputs / outputs | 输入来源、版本、可达性与缺失处理；输出路径、格式、责任人与状态 |
| permissions | 授权主体、允许与禁止操作；范围与任务书授权一致，不得把历史已消费授权写入 |
| constraints | 结构化 `scope/key/operator/value`；数值比较仅限有限数字；不得自相矛盾 |
| dependencies / budget | 依赖及不可得时的状态；预算含时间上限、单位、未知量、收尾额度，时长和收尾用分钟，T3/T4 执行前必填 `absolute_deadline_epoch`（Unix 秒） |
| acceptance / recovery | 验收命令、预期、证据位置；恢复检查点、暂停条件与接力方式 |

### 2.1 V0.3 扩展字段与条件要求（兼容 V1.0）

- 任务级：`task_level`（T1–T4）、`target`（输出目标路径，必须在工作根内）、`stop_conditions`（T2–T4 必填，T1 可省，提供时为非空字符串列表）、`independence`（T4 的独立验收安排）、`preconditions`（字符串列表）。
- 文档级：`authorization`（`{"status": "EFFECTIVE|PENDING_APPROVAL|...", "reference": "...", "expires_at": epoch 秒}`）、`environment`（`{"python_min": "3.10", "tools": ["python"]}`）。
- 文档仍使用 `{"schema_version": "1.0", "tasks": [...]}`；M01 不强制全部业务要求，授权人和执行方须另核级别、停止条件与截止时刻。正常静态预检退出 3，未获运行准入。

## 3. 授权与执行边界（V1.1 新增重点）

1. 任务书应写明授权来源与当前状态；`PENDING_APPROVAL`、候选、已消费或超范围的授权不得作为执行依据（P15）。
2. 执行者只在授权范围与级别内行动；超出范围、需新增付费、需系统级修改或可能破坏受保护资产时停止并报告（P16）。
3. 执行者不得自批验收；施工完成（completed）、候选冻结、独立验收（accepted）、正式生效分属不同判定。
4. 旧版工程、历史冻结成果与其他项目默认只读；归档、清理、发布另需授权。

## 4. 上下文独立性、证据与约束

- 任务书须脱离聊天历史独立成立；显式写工作根、版本、路径、命令、平台与时间范围。
- 每条关键结论绑定可达证据（编号、位置、哈希或版本、采集时间、actual/mock、结果与限制）。
- 约束统一四字段；冲突、越权或 proposed 试图覆盖 approved 时停止并要求裁决。
- 多代理时同一文件只有一个写者；独立复核角色只读。

## 5. 错误示例（V1.1 增补）

| 原句 | 问题 | 修订 |
|---|---|---|
| “授权已批准，直接开始。” | 未写授权状态与范围，历史授权不可复用 | 写明授权文号、状态 EFFECTIVE、允许与禁止范围、过期/截止时间 |
| “宏大的方案，顺便把历史问题都清掉。” | 范围膨胀、无停止条件 | 限定本轮目标，列出非目标与停止条件 |
| “二十分钟内全部做完，做不完再说。” | 无预算上限与超限处理 | 写总预算、阶段预算、到点停止并交付已有成果 |
| “所有文件都可以改。” | 未保护历史资产 | 列出可写目录与只读保护清单 |

## 6. 契约示例（机器可读）

`{"schema_version":"1.0","authorization":{"status":"EFFECTIVE","reference":"SIMULATION-ONLY"},"environment":{"python_min":"3.10","tools":["python"]},"tasks":[{"task_id":"T-001","task_level":"T2","objective":"整理隔离副本并输出索引","baseline":"XUT-AET-V03-R1","inputs":[{"path":"Taskbook-Templates/README.md","required":true}],"outputs":["隔离副本/索引.md"],"permissions":{"owner":"principal","allow":["写隔离副本"],"deny":["写历史资产"]},"constraints":[{"scope":"local","key":"max_calls","operator":"<=","value":3}],"dependencies":[],"budget":{"tokens":"UNKNOWN","duration_minutes":20},"stop_conditions":["超过预算上限","发现越界写入"],"acceptance":["回读索引并核对条目哈希"],"recovery":["从最近检查点继续"]}]}`

## 7. 自检要点

生成任务书后按等级核对，机器预检另查 11 字段齐全；级别与风险匹配；授权状态、范围与禁止项明确；预算与停止条件可判定；输入/输出/验收闭合；约束四字段合法；unknown 未被补造；完成、验收与生效未混写。发现缺项补全或标 UNKNOWN；发现越权、冲突或不可恢复时停止并报告。

## 8. 版本变更

- V1.1-candidate（2026-12-20，XUT-AET-V03-R1）：新增 T1/T2/T3/T4 分级写法表、可选字段（target、stop_conditions、authorization、environment 等）、授权与执行边界章节、V1.1 错误示例；保留 V1.0 全部 11 字段语义与原文；Word 版未同步，仅 Markdown 候选。
