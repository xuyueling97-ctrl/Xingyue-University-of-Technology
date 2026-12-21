# AI Agent 工程任务书编写规范 V2.0

AET V0.41 内部生效 | J-CLOSE-01—06 | 限定能力见 STATE.md

## 1　确定风险与任务边界

一项任务只设一个责任主体。先写成功判据、工作根、允许对象、禁止对象和失败后如何停下。按最高风险选级。任务级别不得自行下调。范围缩小仍须核实历史基线，不能因时间不足降级。

| 级别 | 适用情况 | 在前一级之上增加 |
|---|---|---|
| T1 | 局部只读或可逆的小改动 | 人工短文可只列目标、权限、交付和验收 |
| T2 | 涉及接口或多文件变更 | 非空 stop_conditions，说明停止和保留现场的条件 |
| T3 | 跨模块、资源竞争、并行或迁移 | evidence 列出证据义务，标明文件归属、预算及冲突处理 |
| T4 | 发布、权限、生产或不可逆影响 | independence 说明非施工方如何复验，明确行政生效关口 |

人工短文不能直接作为机器输入。机器入口只接收单任务实例。调查、开发、修复、协作、审计、验收、恢复等专项另填模板所列业务字段，由负责人复核。多人协作计划不能交给当前单文件验证宿主并行执行。

### 1.1　风险复核与责任

T3、T4 必须同时填写 ownership（每项输出的唯一责任人和文件边界）、conflict_policy（并发冲突的停止、保留现场及裁决方式）和 evidence。单代理也须填写。T4 另列独立验收人，施工方不得兼任。

风险降级只由校长批准。原等级 original_level 和新等级 task_level 必须与外部固定策略一致。降级时 risk_change 同时记录 from、to、reason、evidence、approval_ref。签发侧核对批准原文和证据后将同一对象及 principal_approval 固定到策略。字段存在只证明结构完整。缺原始依据或批准不一致时按原等级处理并拒绝降级任务。

## 2　机器实例与人工核对

文档填写 schema_version 为 2.0、kind 为 instance、simulation_only、environment.python_min 和 authorization.status 为 EXTERNAL_REQUIRED。tasks 数组只放一个对象。示例必须标记 simulation_only 为真。不得把授权锚、凭证或历史批准复制为有效授权。

任务对象写齐 task_id、task_level、objective、baseline、inputs、outputs、permissions、constraints、dependencies、budget、acceptance、recovery。输入写相对 path 与布尔 required，正式动作逐个绑定内容摘要。输出列精确相对路径。权限包含 owner、allow、deny。约束逐项填写 scope、key、operator、value，禁止用自由文本替代数值。未支持的依赖须拆分并由外部确认。验收列操作、预期、证据和失败处理。

时长 duration_minutes 和收尾 closing_minutes 都用分钟，收尾非负且短于总时长。记录实际费用和资源限制。未知项保持 UNKNOWN。关键资源未知时停工。高风险任务在执行前由签发侧绑定统一起止 epoch 秒，可另填 absolute_deadline_epoch 限制更早截止。预算不能按组累加。

### 2.1　从模板到运行

从模板目录选择适用等级，填写完整单任务文档。用 preflight.instantiate_v2(template, document, root=工程根) 验证专项字段和条件字段，保留所有输入字段；禁止转换时静默丢弃未知项。实例交给 validate_v2，使用随包固定摘要的 Schema 子集及语义检查。simulation_only 必须显式为 JSON 布尔值；演练始终为 true。preflight 另查本机输入和前置条件。任一静态检查均不能授予执行权。

实际入口还要求经外部核验的资源、原始等级、批准等级和逐动作策略。required_resources 列明资源名称，无法核实的必需量或已声明 UNKNOWN 的费用和令牌预算均阻断。宿主禁止任务自行设置 AET_HOST_POLICY_SHA256、AET_HOST_TAIL。分别固定策略原始字节摘要和外部回执头（task、pin、count、head）。初始头也须独立确认；缺失即停。账本授权逐个列出 intent 和 result 完整文件路径，父目录授权无效。

操作后必须由独立方对照实际输出和回执保存新头，候选返回的 proposed_tail 不能自证。删尾检测依赖可信外部记录。意图写入失败与工程动作失败分别登记；未结算且经独立确认无副作用时重新准入，确有副作用时只等待授权结算，状态不明冻结。所有情形均不自动重试。

## 3　施工控制与复验

| 条款 | 编写人必须给出的内容 | 施工入口及复验 |
|---|---|---|
| AC01 | 冻结原件摘要、实际输入、环境、前置条件、可用资源 | preflight.bound_preflight 与 execution_entry.admit 逐层判定。缺输入或未知即拒绝，保留原始 M01 结论 |
| AC02 | 逐操作授权、独立锚、撤权来源、保护对象、精确目标 | authorization.bind_action 与 environment.exact_path 校验实际操作及账本路径。不得用任务自报批准替代宿主绑定 |
| AC03 | 原始时窗、收尾、已耗资源、未结租约 | budget.Window 与 OperationJournal.replay 复核原截止及消耗，重启重新准入，未结状态先查证 |
| AC04 | 合法顺序、前序证据和停止条件 | lifecycle.require_step 按 prepare、build、verify、freeze 单向推进。缺证、跳步和重放均拒绝 |
| AC05 | 操作编号、实际目标、前后摘要、回执及独立复算 | audit.OperationJournal 与 call_guard.guarded_file_call 先登记意图后执行。失败保留旧记录，状态不明不重试 |
| AC06 | 原目录增量清单、保护原件、恢复和候选调用边界 | execution_entry.execute 限定测试根。非授权文件前后比对，候选冻结后禁止正式调用，另行独立验收和行政裁决 |

隔离测试宿主只支持隔离测试中的单文件 create 或 modify。外部宿主固定策略摘要、撤权表、输入摘要、分阶段授权、独立锚与证据，任务只提交 step、operation、target、text。停止新操作不能证明已经终止外部进程。需系统级隔离、生产执行或真实发布时，当前能力不足，必须停下。

## 4　增量维护、恢复与归档

先记录有效版本、历史包及成员摘要。只改清单中的当前对象，不覆盖历史正文。恢复演练在隔离根逐项比对。生产恢复、删除、归档、发布各按实际授权执行。恢复时沿用检查点、原始截止、未决状态和证据义务。未知结果不得重发。

每个交付只设一个主索引，引用已有任务、证据和结论编号。记录命令、退出码、时间、平台、真实与模拟边界及失败原文。摘要一致只能证明字节相同。未测、签名缺失和历史未决项持续列示。复用已验证归档，结案后按另行批准范围归档。

## 5　从旧实例迁移

旧 schema_version 1.0 继续走旧静态预检，V2 入口明确拒绝。复制到获准的新实例，保留原任务编号、目标、限制、禁止项、已耗预算、证据和旧摘要，补齐风险字段。授权状态改为 EXTERNAL_REQUIRED，演练保留模拟标志。比较迁移前后范围与绝对截止，任何扩大或缺证均需重新裁决。新摘要必须另行绑定。