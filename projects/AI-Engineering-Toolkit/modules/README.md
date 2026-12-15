# 公共模块 V0.2.3

Python 3.10+ 标准库。从 projects/AI-Engineering-Toolkit 目录执行：

```powershell
python -B -m modules --help
python -B -m modules preflight ../Engineering-Task-Templates/Taskbook-Templates/examples/t3-multi-agent.json --root ../Engineering-Task-Templates
python -B verification/examples.py
```

命令输出 JSON。预检以既有 `ok` 字段决定退出码，静态检查通过为 0，静态阻塞为 1。证据校验以其自身结果决定 0 或 1。命令参数、文档解析或入口读写错误返回 2。证据校验接受 M06 保存的记录。接力读取校验任务与版本。

| 模块 | 入口与配置 | 输出与边界 |
|---|---|---|
| M01 `preflight` | `preflight(document, root=absolute_path, facts={}, external_inputs=None, emit=None)` | 保留静态 `ok/status/reasons/eligible/ready`，另提供 `structure`、`compliance`、`runtime_admission` |
| M02 `call_guard` | `CallGuard(task_id, policy=Policy(), classify=None, emit=None, poll_tools=(), retry_safe_tools=())`。使用 `run(tool, arguments, invoke, target="", revision="", poll=False, retry_reason="")` 或 `stop()` | 在 `ok/executed/reason/fingerprint` 基础上，增加执行和审计状态。成功返回 `value`。`invoke` 失败须抛出异常。历史计数使用 `inspect_log` |
| M03 `budget` | `Budget(task_id, limits=..., agent_limits=..., reserve=..., duration=..., closing_seconds=..., slots=..., resource_minimums=..., emit=None)` | `acquire` 返回租约；`settle` 登记实际消耗；`lease` 适用于同步本地范围；远端需确认结束再 `reclaim`。不采集平台额度，不杀进程 |
| M04 `lifecycle` | `Lifecycle.create(path, task_id, version, {item_id: required}, ...)` 或 `Lifecycle.load(path, task_id, version, ...)`，两者均可传 `emit` 与 `authorize_reopen` | `transition`、`resume`、`record`、`reopen`、`checkpoint` 增量更新。`handoff` 返回结构化快照，`render_handoff` 返回本地接力 Markdown。单任务单写入所有者 |
| M05 `environment` | `check_path`、`decode_text`、`validate_model_params`、`classify_error`、`query_process_identity`、`verify_process_identity` | 本地路径和编码检查、按证据配置的参数校验与只读进程核对。供应商探测与真实客户端出站接口未接入 |
| M06 `audit` | `EventLog.emit(task_id, action, status, **details)`；`redact`、`register_evidence`、`verify_evidence`、`compare_samples`、`summarize` | 状态 PASS、FAIL、BLOCKED、SKIP、UNVERIFIED。摘要逐态计数，原证据与派生记录由 ID 关联。仅基础脱敏和完整性核对，人工复核后才能对外交付 |

模块间单向依赖。预检用 M05 路径对象检查，防护默认使用 M05 错误分类。其余模块通过调用方传入 M06 的 `log.emit` 写结构化事件。M04 可保存 M03 的 `snapshot()` 与 M06 证据 ID。M03 不自行派发，M04 不重新执行任何已记录结果。退出和任务状态无自动的跨系统同步。预算使用运行开始后的单调时钟。

## M01 最小结构

文档是 `{"schema_version":"1.0","tasks":[...]}`。每项包含：

| 字段 | 类型与约定 |
|---|---|
| task_id / objective / baseline | 非空字符串，ID 在文件内唯一 |
| inputs | `{"path":"文件","required":true}` 列表，默认必需。相对路径锚定 root。内部路径支持相对和绝对写法，外部文件使用调用方发放的任务级授权 |
| outputs / acceptance / recovery | 非空字符串列表。交付位置、证据判据、恢复步骤 |
| permissions / budget | JSON 对象，声明配置。执行时分别核对授权、调用 M03 |
| constraints | `{"scope":"local.model","key":"parallel","operator":"<=","value":1}` 列表，逐任务检查同作用域同键的约束 |
| dependencies | 本文件任务 ID 列表 |
| preconditions | 可选，事实名称列表。显式 true 才通过，CLI 用 --facts 传本地 JSON |
| task_level | 可选，`T1`～`T4`。可在文档顶层登记默认值，任务级值优先 |

操作符为 ==、!=、>=、>、<=、<。等值支持非空字符串、布尔和有限数值，比较只支持有限数值。缺失的内部可选输入允许略过。可选输入也须经过路径边界检查。

- `structure` 核对必填字段、类型、依赖图、验收条目形状和可判定约束。
- `compliance` 的 `scope` 固定为 `minimum_static_rules`。最小规则检查授权和预算是否有声明，据任务等级检查已知的权限列表、T3/T4 授权主体及时间与收尾预算、T4 独立复核计划。缺少任务等级或声明格式无法判定时保留 UNVERIFIED。PASS 对应这组静态规则，完整合规仍需语义复核。
- `runtime_admission` 在已知阻塞时为 BLOCKED，其余情况为 UNKNOWN。实际授权、可用资源和执行环境需要在运行入口重新核对。既有 `ok/status/eligible/ready` 以及预检退出码仍供静态处理及依赖排序。

受信任调用方可使用 `external_inputs={"T1": [absolute_path]}` 为指定任务授予一个确切目标。CLI 可重复指定 `--external-input T1 "<已获授权的绝对路径>"`。任务书内部的 `permissions` 只声明授权，外部路径许可由调用方单独提供。对链接目标逐级核对，可识别符号链接和 Windows 目录联接，并拒绝无法安全解析的重解析路径。未获授权的外部路径停止在内容读取之前。

预检的路径结果是一次快照。操作系统隔离、硬链接来源和检查至实际使用期间的替换风险仍需由运行方处理。

## 调用、预算与恢复配置

- M02 参数以 JSON 规范化，键顺序无关。分页传不同页参数。数据确实变化时传新的 revision。轮询工具与间隔须预先配置。若执行成功且结果审计抛出常规异常，调用保留 `ok=true`、`value` 和 `execution_status=SUCCEEDED`，同时返回 `audit_status=FAIL`。同一守卫实例后续拒绝该指纹，并报告 `previous_execution_status`。未配置审计时，审计状态为 UNVERIFIED。
- M02 捕获到工具异常时，`executed` 表示已进入适配器，`execution_status=UNKNOWN` 表示实际效果尚未证实。仅将只读或具有可信幂等保障的工具显式加入 `retry_safe_tools`，且仍须符合临时错误分类、重试依据、次数及退避规则。保护范围限同一守卫实例内的同一指纹，跨进程或服务端去重需要额外的持久化或幂等机制。
- M03 计量字段为 tokens、cost_usd、subscription_units、platform_credits，分别登记。cost_usd 能用十进制字符串精确计数。显式 UNKNOWN 限额或缺失实际值会阻塞相关后续估算，未配置的计量项不参与限额判断。估计、实际值各自记录，不换算不同额度。时间以秒计。收尾开关仅由已授权编排者用于落盘对账；资源不足时可保存既有检查点后整体停下。资源字典键与量纲由执行侧约定，例如 available_mib。
- M03 发放租约时审计抛出异常会在锁内回滚槽位和预留量，再向调用方抛出原异常。实际用量已结算时，释放审计异常通过 `audit_status=FAIL` 报告，租约仍保持已释放。事件可能在写入部分数据后报错，调用方应以本地租约和用量状态核对审计。
- M04 用临时文件加原子替换保存校验信封。读回核对 SHA-256、任务 ID、版本和字段，旧 schema 1.0 检查点可继续读取。单文件只允许一个拥有写权限的执行者。跨进程排他、检查点真实性和文件读写权限由宿主负责。
- M04 的 `reopen(item_id, actor=..., reason=..., evidence=[...])` 仅对已有 PASS 开放。由受信任宿主在创建或加载时传入 `authorize_reopen`，用已验证身份和任务、版本、事项、原因及证据判定，明确返回 `True` 才能撤销。撤销和历史一次落盘，已完成任务返回 RUNNING，必测项改为 UNVERIFIED，复验通过前禁止完成。历史记录保留撤销前的 PASS 及随后复验结果。需要取得当前状态时从磁盘重新加载检查点。
- M05 路径成功结果的 `usable_path` 是 Path 对象，解码结果可携带原始 bytes。传给事件接口前按用途提取结构化安全字段。参数配置键可用 `供应商|模型|接口`，每条含 `evidence_id`，限值键为 `max_tokens`、`max_output_tokens` 或 `max_completion_tokens`。无法验证的参数返回 UNKNOWN。风险登记可用 `provider_risk_template`、`register_provider_risk`。Windows 进程读取优先使用 `query_process_identity` 返回的整数 `create_time_100ns`，连同 PID 和可选 exe 路径传给 `verify_process_identity`。核对为某次只读快照，当前实现不提供后续系统操作。
- M06 可读文件记录有 evidence_id、path、source_grade、source、derived_from、time、sha256。校验通过只说明文件内容仍匹配。默认遮蔽常见凭证和个人目录片段，可传入需脱敏的身份字符串。发布前核对 URL、嵌套格式、截图、二进制及压缩附件。原始证据继续存于授权本地路径。

