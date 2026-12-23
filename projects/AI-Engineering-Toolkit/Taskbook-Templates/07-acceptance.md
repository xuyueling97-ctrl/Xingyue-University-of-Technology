# 测试与验收模板 V2.0 · AET V0.41 内部生效

用于定义必测入口、环境与结论门槛。

适用等级为 T2、T3、T4。

生成单任务 instance，显式填写布尔 simulation_only。使用 instantiate_v2 保留专项字段。仅接受 EXTERNAL_REQUIRED。时长与收尾用分钟，起止用 epoch 秒，恢复不得延长截止。

风险字段逐级累加。T2 增加 stop_conditions，T3 增加 evidence、ownership、conflict_policy，T4 增加 independence。仅在模板适用等级内填写。降级时必须提供 original_level 和 risk_change，包含 from、to、reason、evidence、approval_ref。

## 验收要求

PASS、FAIL、BLOCKED、SKIP、未验证分别计数。

## 任务编号（必填）

{{task_id}}

## 目标及完成判据（必填）

写明可复验的成功判据

{{objective}}

## 基线、工作根与版本（必填）

{{baseline}}

## 输入、来源和可达性（必填）

{{inputs}}

## 交付物及位置（必填）

{{outputs}}

## 授权主体、允许与禁止（必填）

列出 owner、allow、deny，附逐操作外部授权

{{permissions}}

## 带作用域的结构化约束（必填）

{{constraints}}

## 任务依赖与前置条件（必填）

{{dependencies}}

## 预算、时长、资源与收尾（必填）

duration_minutes 大于 closing_minutes，收尾非负，按原始时窗恢复

{{budget}}

## 验收入口、预期与证据（必填）

逐项写操作、预期、证据来源及失败处理

{{acceptance}}

## 检查点、暂停及恢复（必填）

{{recovery}}

## 环境与用例矩阵（必填）

{{test_matrix}}

## 非空字符串列表，列明越界、授权失效、预算耗尽等停止条件。（必填）

{{stop_conditions}}

## 补充说明及待决定事项（可选）

{{notes}}

## 原始操作证据位置、前后摘要及未决义务（T3、T4 必填）

{{evidence}}

## 非施工方复验方式与生效裁决（T4 必填）

{{independence}}

## 每项输出的责任人和路径归属（T3、T4 必填）

{{ownership}}

## 冲突时停工、保存现场和裁决方式（T3、T4 必填）

{{conflict_policy}}

## 风险复核前的任务等级（降级时必填）

{{original_level}}

## 校长批准的降级记录及证据（降级时必填）

{{risk_change}}

## 本阶段是否更新 STATE / HANDOFF（显式写是或否；未声明按否处理）

{{handoff_duty}}

> V2.1 / RC-F03：handoff_duty 不得规避必要交接义务；存在后续接续需求、未完成工作、重要状态变化或中断恢复需求时须保留最小充分交接记录；一次性简单 T1 任务不要求独立 HANDOFF。
