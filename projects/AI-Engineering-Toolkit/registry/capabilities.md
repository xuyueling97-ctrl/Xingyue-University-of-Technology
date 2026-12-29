# AET V0.43 工具及能力索引（限定生效，FT14 BLOCKED）

本索引对应 AET 0.4.3 公开版；条目独立版本、验证等级及继承限制保持原登记，不因整体版本更新而自动提升。

> 本文件由 `registry/capabilities.json` 生成；修改请改 JSON 后运行 `python -B -m registry write-doc`，`verify` 会检查两者一致。

schema_version：1.0 ｜ 条目数：25 ｜ 索引语义版本：0.4.2

状态说明：`verified:l0+l1+l2` 有静态、单元与真实子进程证据；`verified:l1+l2` 有单元与真实子进程证据；`released:AUTHORIZED_FOR_TRIAL` 为文档 RELEASED、获准受控试用，运行验证与生产授权以条目字段为准；`draft:*` 为候选，未获验收或未真实加载；`candidate:*` 为规范候选稿，未正式生效。任何 `verified` 只覆盖已列出的测试，不替代独立验收（原则 P1、P7）。

## 总表

| ID | 类型 | 名称 | 状态 | 位置 | 入口 |
|---|---|---|---|---|---|
| MOD-M01 | module | preflight 任务前静态检查 | verified:l0+l1+l2 | modules/preflight.py | python -B -m modules preflight <taskbook.json> --root <dir> [--facts F] [--external-input ID PATH] [--now-epoch E] |
| MOD-M02 | module | call_guard 调用前策略闸门与范围判定 | verified:l1+l2 | modules/call_guard.py | import modules.call_guard（库调用）；无独立 CLI |
| MOD-M03 | module | budget 资源与时间预算 | verified:l1+l2 | modules/budget.py | python -B -m modules budget <time_spec.json> [--now-epoch E] |
| MOD-M04 | module | lifecycle 任务生命周期与候选冻结 | verified:l1+l2 | modules/lifecycle.py | python -B -m modules handoff <checkpoint.json> --task ID --version VER |
| MOD-M05 | module | environment 路径、文本、错误分类与运行环境调查 | verified:l1+l2 | modules/environment.py | python -B -m modules environment [--python-min 3.10] [--probe-tool NAME] [--write-dir DIR] |
| MOD-M06 | module | audit 证据记录、脱敏、哈希清单与哈希链 | verified:l1+l2 | modules/audit.py | python -B -m modules verify-evidence <evidence.json> |
| MOD-M07 | module | authorization 授权记录只读核验 | verified:l1+l2 | modules/authorization.py | python -B -m modules authorization <record.json> [--anchor F] [--revocation F] [--now E] [--stage S] [--operation OP] [--target PATH] |
| SKILL-01 | skill | external-tool-discovery 外部工具发现与环境诊断 | released:AUTHORIZED_FOR_TRIAL | skills/external-tool-discovery/SKILL.md | 读取 SKILL.md，满足触发条件后按流程执行 |
| SKILL-02 | skill | local-app-lifecycle 本地应用生命周期 | released:AUTHORIZED_FOR_TRIAL | skills/local-app-lifecycle/SKILL.md | 读取 SKILL.md，满足触发条件后按流程执行 |
| SKILL-03 | skill | multi-agent-development 多代理协作与算力预算 | released:AUTHORIZED_FOR_TRIAL | skills/multi-agent-development/SKILL.md | 读取 SKILL.md，满足触发条件后按流程执行 |
| SKILL-04 | skill | project-handoff 上下文恢复与项目交接 | released:AUTHORIZED_FOR_TRIAL | skills/project-handoff/SKILL.md | 读取 SKILL.md，满足触发条件后按流程执行 |
| SKILL-05 | skill | release-readiness 版本冻结、发布分级与安全发布检查 | released:AUTHORIZED_FOR_TRIAL | skills/release-readiness/SKILL.md | 读取 SKILL.md，满足触发条件后按流程执行 |
| SKILL-06 | skill | safe-data-management 数据安全、备份恢复与测试隔离 | released:AUTHORIZED_FOR_TRIAL | skills/safe-data-management/SKILL.md | 读取 SKILL.md，满足触发条件后按流程执行 |
| SKILL-07 | skill | software-acceptance 软件质量与真实环境验收 | released:AUTHORIZED_FOR_TRIAL | skills/software-acceptance/SKILL.md | 读取 SKILL.md，满足触发条件后按流程执行 |
| STD-01 | standard | 工程原则 V0.41 | effective:internal | docs/engineering-principles.md | 阅读；在任务书中引用编号 |
| STD-02 | standard | 验收规范 V0.41 | effective:internal | docs/acceptance-spec.md | 阅读；与 verification 脚本对应 |
| STD-03 | standard | Skill 编写规范（继承并适配 V0.3） | candidate:inherited | docs/skill-authoring-spec.md | 阅读 |
| STD-04 | standard | AI Agent 工程任务书编写规范 V2.0 | effective:internal | Taskbook-Standard/AI Agent 工程任务书编写规范 V2.0.md | 阅读；任务书正文引用 |
| TPL-01 | template-set | 任务书模板集 V2.0（八类） | effective:internal | Taskbook-Templates | 复制模板文件；JSON 供 preflight 示例与模板校验使用 |
| TPL-02 | template-set | 工程及交付模板集（九份） | effective:internal | templates | 复制模板并按提示填写 |
| VER-01 | verification | L0 骨架与一致性自检 | verified:l0 | verification/check_toolkit.py | python -B verification/check_toolkit.py [--root DIR] |
| VER-02 | verification | L2 真实入口验证脚本 | verified:l2 | verification/l2_real_entry.py | python -B verification/l2_real_entry.py [--root DIR] [--out FILE] |
| REG-INDEX | index | 能力索引查询与一致性核验 | verified:l1+l2 | registry/capabilities.json | python -B -m registry list\|show <ID>\|search <term>\|verify\|write-doc |
| MOD-M08 | module | injection_guard 不可信内容标记与注入检测 | candidate:tested | modules/injection_guard.py | import modules.injection_guard（库调用）；无独立 CLI |
| MOD-M09 | module | enforced_entry 单一受控执行入口 | candidate:tested | modules/enforced_entry.py | import modules.enforced_entry（库调用）；无独立 CLI |

## 条目明细

### MOD-M01 — preflight 任务前静态检查

- **id**：MOD-M01
- **name**：preflight 任务前静态检查
- **type**：module
- **purpose**：检查结构化任务书的结构、字段、依赖、约束冲突、内部输入与目标路径越界、授权声明与运行环境声明，并把结构、合规、授权、环境、运行时准入分层报告。
- **module**：modules.preflight:preflight
- **location**：modules/preflight.py
- **entrypoint**：python -B -m modules preflight <taskbook.json> --root <dir> [--facts F] [--external-input ID PATH] [--now-epoch E]
- **inputs**：taskbook JSON（schema_version 1.0，tasks 列表）；root 绝对路径；可选 facts、外部输入授权、now_epoch。
- **outputs**：JSON：ok/errors/tasks/eligible/ready；每个 task 含 reasons、structure、compliance、authorization、environment、runtime_admission。 CLI execution_allowed=false，阻断 1，未核验 3。
- **parameters**：document（dict）、root（绝对路径）、facts（布尔字典）、external_inputs（task_id -> 绝对路径列表）、emit（可选回调）、now_epoch（可选）。
- **environment**：Python >=3.10，仅标准库；Windows 与 POSIX 路径规则均已覆盖，符号链接测试在无权限环境记为 skip。
- **limitations**：结构/静态检查通过不等于合规或运行时准入；不执行任务、不启动进程、不检查真实资源；authorization 层只检查任务书内声明的状态与过期时间，不验证批准原件。
- **version**：0.4.1
- **status**：verified:l0+l1+l2
- **tests**：tests/test_preflight.py；tests/test_preflight_v023.py；tests/test_v03_modules.py；verification/l2_real_entry.py
- **known_issues**：外部输入授权通过 CLI 参数传入，属执行方自证，不是独立可信锚。
- **boundary**：只读；不修改被检任务书、工作根或系统配置；不替代 OS 隔离。

### MOD-M02 — call_guard 调用前策略闸门与范围判定

- **id**：MOD-M02
- **name**：call_guard 调用前策略闸门与范围判定
- **type**：module
- **purpose**：在调用 Python 可调用对象前进行指纹、重复/冷却/重试策略判定；新增 ScopePolicy 与 assess_call 给出 ALLOW/DENY/UNKNOWN 三值边界判定，识别高风险写入删除类工具与越界路径。
- **module**：modules.call_guard:CallGuard,ScopePolicy,assess_call,fingerprint,inspect_log
- **location**：modules/call_guard.py
- **entrypoint**：import modules.call_guard（库调用）；无独立 CLI
- **inputs**：task_id、tool 名称、arguments（dict/JSON 可序列化值）、policy/scope、invoke 回调。
- **outputs**：run() 返回 ok/executed/reason/fingerprint/audit_status 等；assess_call 返回 decision/reasons/paths。
- **parameters**：CallGuard(task_id, policy=Policy(), clock=monotonic, classify=None, emit=None, poll_tools=(), retry_safe_tools=(), scope=None)；assess_call(tool, arguments, policy)。
- **environment**：Python >=3.10，仅标准库；线程内 RLock 保护。
- **limitations**：进程内协作式闸门，不是操作系统沙箱；不拦截绕过 CallGuard 的直接调用；检查 realpath 后仍可能发生路径替换；空允许列表只会得到 UNKNOWN/拒绝，不会放行。禁区上级只接受已知只读工具和相容参数。
- **version**：0.4.1
- **status**：verified:l1+l2
- **tests**：tests/test_controls.py；tests/test_call_guard_v023.py；tests/test_v03_modules.py
- **known_issues**：审计回调失败时仅以 success_protected 拒绝后续重试，无法撤回已发生的副作用。
- **boundary**：不执行系统调用、不修改文件、不终止进程；仅在调用方主动使用本对象时生效。

### MOD-M03 — budget 资源与时间预算

- **id**：MOD-M03
- **name**：budget 资源与时间预算
- **type**：module
- **purpose**：进程内额度预留/结算/回收、并发槽位与收尾保留；V0.3 新增绝对截止时间、剩余时间与超时停止提示（time_status、Budget.time_report/should_stop、evaluate_time_spec）。
- **module**：modules.budget:Budget,time_status,evaluate_time_spec
- **location**：modules/budget.py
- **entrypoint**：python -B -m modules budget <time_spec.json> [--now-epoch E]
- **inputs**：limits（tokens/cost_usd/subscription_units/platform_credits）、agent_limits、reserve、duration、closing_seconds、slots；时间文档含 task_id 与可选时长/已用/截止时间戳。
- **outputs**：Reservation、settle/reclaim 结果、snapshot（含 deadline_epoch）、time_report（state=WITHIN/CLOSING/EXHAUSTED/DEADLINE_PASSED/UNKNOWN、remaining_seconds、can_continue）。
- **parameters**：初始值与估算值可为数值或 UNKNOWN；tokens 必须为整数；未知值不会被猜测为 0。
- **environment**：Python >=3.10，仅标准库；时间可注入 clock/wall_clock 便于测试。
- **limitations**：时间为建议性提示：不会主动中断模型调用或杀死进程，需调用方在检查点轮询 should_stop；不读取真实模型账单或积分，付费消耗一律为 UNKNOWN 除非调用方提供实测值。
- **version**：0.4.1
- **status**：verified:l1+l2
- **tests**：tests/test_controls.py；tests/test_budget_v023.py；tests/test_v03_modules.py
- **known_issues**：无跨进程持久化额度账本；并发数统计仅限本实例。
- **boundary**：不扣费、不调用外部计费接口、不安装依赖；超时后由宿主按停止条件处理。

### MOD-M04 — lifecycle 任务生命周期与候选冻结

- **id**：MOD-M04
- **name**：lifecycle 任务生命周期与候选冻结
- **type**：module
- **purpose**：原子检查点持久化与任务状态迁移；V0.3 增加待授权、候选冻结、验收通过、正式生效、关闭状态，并区分施工完成/冻结/验收/生效四条轴。
- **module**：modules.lifecycle:Lifecycle
- **location**：modules/lifecycle.py
- **entrypoint**：python -B -m modules handoff <checkpoint.json> --task ID --version VER
- **inputs**：检查点绝对路径、task_id、version、工作项及其 required 标志、迁移原因、证据列表。
- **outputs**：检查点 JSON（含 sha256 完整性封装）、迁移结果、handoff()/status_summary()/render_handoff()。
- **parameters**：transition(target, reason)；record(item_id, status, evidence, reason)；reopen(actor, reason, evidence, authorize_reopen 回调)；freeze()/accept(reason)/make_effective(reason)。
- **environment**：Python >=3.10，仅标准库；同目录临时文件 + os.replace 原子替换。
- **limitations**：状态迁移与 reopen 授权由宿主回调决定；本模块不验证回调背后的真实独立身份；检查点不防拥有文件写权限者的整体重写。撤销后重新登记、冻结、验收。
- **version**：0.4.1
- **status**：verified:l1+l2
- **tests**：tests/test_controls.py；tests/test_lifecycle_v023.py；tests/test_v03_modules.py
- **known_issues**：COMPLETED 状态下不再接受 record，复验需先经 reopen 授权回到 RUNNING。
- **boundary**：只写指定检查点文件；不创建外部记录、不归档旧资产、不自动宣布验收或生效。

### MOD-M05 — environment 路径、文本、错误分类与运行环境调查

- **id**：MOD-M05
- **name**：environment 路径、文本、错误分类与运行环境调查
- **type**：module
- **purpose**：路径语法/越界/可写性检查、文本解码、模型参数核验、错误分类与进程身份校验；V0.3 新增 runtime_survey 运行环境调查（OS/Python/工具/可写探针）。
- **module**：modules.environment:check_path,classify_error,runtime_survey,verify_process_identity,validate_model_params
- **location**：modules/environment.py
- **entrypoint**：python -B -m modules environment [--python-min 3.10] [--probe-tool NAME] [--write-dir DIR]
- **inputs**：路径字符串、字节数据、错误对象/状态码、无可选调查参数（最低 Python 版本、待探测工具名、探针目录）。
- **outputs**：check_path 返回 ok/reason/guidance；runtime_survey 返回 status(PASS/WARN)、os、python、filesystem_encoding、tools、write_access、anomalies。
- **parameters**：runtime_survey(python_min=(3, 10), probe_tools=(), write_probe_dir=None)。
- **environment**：Python >=3.10；Windows 进程身份校验使用 ctypes，其它平台返回不可用说明。
- **limitations**：runtime_survey 只报告缺失工具，不安装、不升级、不改系统设置；写探针仅在临时目录创建一个随即删除的空文件；进程身份校验存在 TOCTOU 窗口，不能替代 OS 强制终止保护。
- **version**：0.4.1
- **status**：verified:l1+l2
- **tests**：tests/test_environment.py；tests/test_integration.py；tests/test_v03_modules.py
- **known_issues**：无管理员权限或特殊重解析点时部分路径检查按 fail-closed 处理。
- **boundary**：环境调查；除临时写探针外不写入文件系统；不修改注册表、环境变量或系统配置。

### MOD-M06 — audit 证据记录、脱敏、哈希清单与哈希链

- **id**：MOD-M06
- **name**：audit 证据记录、脱敏、哈希清单与哈希链
- **type**：module
- **purpose**：事件日志（可选 seq/prev_hash/entry_hash 哈希链）、字段脱敏、证据登记与复核、清单构建/核对/差异比较、样本中位数对比与状态汇总。
- **module**：modules.audit:EventLog,redact,verify_evidence,build_manifest,verify_manifest,verify_chain,compare_manifests
- **location**：modules/audit.py
- **entrypoint**：python -B -m modules verify-evidence <evidence.json>
- **inputs**：事件字段、证据登记记录（绝对路径、source_grade、来源）、清单根目录；可选 chained=True。
- **outputs**：事件行、脱敏副本、PASS/FAIL/BLOCKED/UNVERIFIED 结果、manifest（相对路径->sha256/bytes/type）。
- **parameters**：EventLog(path=None, identities=(), chained=False)；verify_chain(events_or_path)；verify_manifest(manifest, root=None, detect_extra=False)；build_manifest(root, skip=..., exclude_relative=())。
- **environment**：Python >=3.10，仅标准库。
- **limitations**：普通日志、本地哈希记录与哈希链都不是独立可信证据：拥有写权限者可重写整条链；只有外部锚定/签名/时间戳才算独立证据，本模块不生成此类证据；脱敏是模式匹配，可能漏掉未覆盖的自定义机密格式。
- **version**：0.4.1
- **status**：verified:l1+l2
- **tests**：tests/test_audit.py；tests/test_integration.py；tests/test_v03_modules.py
- **known_issues**：哈希链在追加失败后需重新打开日志，当前实例不会自动回滚内存序号。
- **boundary**：只写调用方指定路径；不扫描或删除未指定文件；不替代独立验收或外部审计。

### MOD-M07 — authorization 授权记录只读核验

- **id**：MOD-M07
- **name**：authorization 授权记录只读核验
- **type**：module
- **purpose**：选择性继承自 XUT-INFRA-P0-R1-AET-01 的 Authz 思路：对授权记录做自身摘要、独立锚比对、时间窗、阶段/操作范围、解析后路径根与保护对象核验；缺锚一律 UNVERIFIED 而非放行。
- **module**：modules.authorization:evaluate_authorization,record_digest
- **location**：modules/authorization.py
- **entrypoint**：python -B -m modules authorization <record.json> [--anchor F] [--revocation F] [--now E] [--stage S] [--operation OP] [--target PATH]
- **inputs**：授权记录（task_id、taskbook_digest、authorization_ref、effective_at、deadline、allowed_stages、allowed_operations、allowed_roots、protected_objects、budget_limit、authorization_state）、可选锚、可选撤销标记。
- **outputs**：JSON：status=ALLOWED/DENIED/UNVERIFIED，reasons 列表，record_digest，anchor_checked；CLI 退出码 0/1/3。
- **parameters**：evaluate_authorization(record, anchor=None, *, now, stage=None, operation=None, target=None, revocation=None)。
- **environment**：Python >=3.10，仅标准库。
- **limitations**：只核验，不导入或写入可信根，不验证批准原件的真实来源；锚必须由调用方从独立渠道取得；路径使用 realpath，检查与操作之间仍可能被替换；本模块不声称具备历史 AET-MIN 的运行信任锚机制。缺阶段、操作或目标不能 ALLOW。受保护对象及下级一律拒绝。上级仅放行授权内的非递归 read、list、stat、inspect、preflight、list_dir、list_directory，其他或未指定操作拒绝并返回 protected_ancestor。宿主必须如实绑定操作和每个源、目标路径，逐个检查，不得用只读标识包装写入或递归访问。
- **version**：0.4.1
- **status**：verified:l1+l2
- **tests**：tests/test_v03_modules.py；verification/l2_real_entry.py
- **known_issues**：未迁移 AET-MIN 的 stage/op 运行时执行点；授权只被检查、不被强制执行。
- **boundary**：只读核验；不签发、不撤销、不修改任何授权文件；不继承历史已消费授权。

### SKILL-01 — external-tool-discovery 外部工具发现与环境诊断

- **id**：SKILL-01
- **name**：external-tool-discovery 外部工具发现与环境诊断
- **type**：skill
- **purpose**：按五档证据判定外部工具存在性，诊断 PATH/端口/磁盘等环境要素，区分模拟与真实结论。
- **module**：-
- **location**：skills/external-tool-discovery/SKILL.md
- **entrypoint**：读取 SKILL.md，满足触发条件后按流程执行
- **inputs**：环境问题、待探测工具名、可用的本地模块。
- **outputs**：证据分级结论、缺失原因与后续指引。
- **parameters**：见 SKILL.md 前置条件与执行流程。
- **environment**：与 M05 environment 配合；写探测仅用临时文件。
- **limitations**：文档状态 RELEASED；试用授权 AUTHORIZED_FOR_TRIAL（2026-12-22）；运行验证仍 UNVERIFIED：未做真实客户端加载验证；不得将草案当作已验收能力；生产使用 NOT_AUTHORIZED；不得将试用文档当作已验收能力。
- **version**：0.4.1
- **status**：released:AUTHORIZED_FOR_TRIAL
- **tests**：verification/check_toolkit.py；tests/test_checker_v03.py
- **known_issues**：真实 AI 客户端加载测试未执行。；文档集合生效不改变真实客户端加载/运行 UNVERIFIED；不得宣称生产可用。
- **boundary**：不安装大型依赖、不改系统配置、不擅自联网下载。

### SKILL-02 — local-app-lifecycle 本地应用生命周期

- **id**：SKILL-02
- **name**：local-app-lifecycle 本地应用生命周期
- **type**：skill
- **purpose**：本地应用的启动、验证、单实例、进程身份校验与优雅/强制停止。
- **module**：-
- **location**：skills/local-app-lifecycle/SKILL.md
- **entrypoint**：读取 SKILL.md，满足触发条件后按流程执行
- **inputs**：目标应用入口、进程标识快照、已有实例状态。
- **outputs**：启动/停止结论、身份核对证据、异常原因。
- **parameters**：见 SKILL.md。
- **environment**：与 M04 lifecycle、M05 environment 配合。
- **limitations**：文档状态 RELEASED；试用授权 AUTHORIZED_FOR_TRIAL（2026-12-22）；运行验证仍 UNVERIFIED：未做真实客户端加载验证；进程校验存在 TOCTOU 限制；生产使用 NOT_AUTHORIZED；不得将试用文档当作已验收能力。
- **version**：0.4.1
- **status**：released:AUTHORIZED_FOR_TRIAL
- **tests**：verification/check_toolkit.py；tests/test_checker_v03.py
- **known_issues**：未在真实桌面应用上执行端到端演练。；文档集合生效不改变真实客户端加载/运行 UNVERIFIED；不得宣称生产可用。
- **boundary**：不终止未核对身份的进程；不修改系统服务配置。

### SKILL-03 — multi-agent-development 多代理协作与算力预算

- **id**：SKILL-03
- **name**：multi-agent-development 多代理协作与算力预算
- **type**：skill
- **purpose**：受控并行开发：任务拆分、写入隔离、独立审计、预算管理与故障分诊降级。
- **module**：-
- **location**：skills/multi-agent-development/SKILL.md
- **entrypoint**：读取 SKILL.md，满足触发条件后按流程执行
- **inputs**：任务拆分、代理分工、写入边界、预算配置。
- **outputs**：分工记录、隔离与审计证据、降级说明。
- **parameters**：见 SKILL.md。
- **environment**：与 M02 call_guard、M03 budget、M06 audit 配合。
- **limitations**：文档状态 RELEASED；试用授权 AUTHORIZED_FOR_TRIAL（2026-12-22）；运行验证仍 UNVERIFIED：未做真实客户端加载验证；提示词白名单不等于技术隔离；生产使用 NOT_AUTHORIZED；不得将试用文档当作已验收能力。
- **version**：0.4.1
- **status**：released:AUTHORIZED_FOR_TRIAL
- **tests**：verification/check_toolkit.py；tests/test_checker_v03.py
- **known_issues**：未开展真实多代理并行运行验收。；文档集合生效不改变真实客户端加载/运行 UNVERIFIED；不得宣称生产可用。
- **boundary**：禁止多个代理无协调修改同一文件；不擅自增加付费并发。

### SKILL-04 — project-handoff 上下文恢复与项目交接

- **id**：SKILL-04
- **name**：project-handoff 上下文恢复与项目交接
- **type**：skill
- **purpose**：以落盘检查点、哈希与状态标注完成交出与接手，缺口如实列出。
- **module**：-
- **location**：skills/project-handoff/SKILL.md
- **entrypoint**：读取 SKILL.md，满足触发条件后按流程执行
- **inputs**：检查点文件、任务状态、待交接事项与证据路径。
- **outputs**：交接说明、恢复步骤、未决缺口清单。
- **parameters**：见 SKILL.md。
- **environment**：与 M04 lifecycle、M06 audit 配合。
- **limitations**：文档状态 RELEASED；试用授权 AUTHORIZED_FOR_TRIAL（2026-12-22）；运行验证仍 UNVERIFIED：未做真实客户端加载验证；落盘不等于验收；生产使用 NOT_AUTHORIZED；不得将试用文档当作已验收能力。
- **version**：0.4.1
- **status**：released:AUTHORIZED_FOR_TRIAL
- **tests**：verification/check_toolkit.py；tests/test_checker_v03.py
- **known_issues**：未做跨会话真实恢复演练。；文档集合生效不改变真实客户端加载/运行 UNVERIFIED；不得宣称生产可用。
- **boundary**：接手方不得凭文档越权操作；不改写历史冻结成果。

### SKILL-05 — release-readiness 版本冻结、发布分级与安全发布检查

- **id**：SKILL-05
- **name**：release-readiness 版本冻结、发布分级与安全发布检查
- **type**：skill
- **purpose**：无 Git 场景哈希冻结基线、发布级别门槛、阻断与授权、撤回回滚准备。
- **module**：-
- **location**：skills/release-readiness/SKILL.md
- **entrypoint**：读取 SKILL.md，满足触发条件后按流程执行
- **inputs**：冻结候选、清单、发布级别、授权与检查项。
- **outputs**：发布检查结论、证据包、遗留风险。
- **parameters**：见 SKILL.md。
- **environment**：与 M06 audit 的清单工具配合。
- **limitations**：文档状态 RELEASED；试用授权 AUTHORIZED_FOR_TRIAL（2026-12-22）；运行验证仍 UNVERIFIED：未做真实客户端加载验证；不执行实际发布；生产使用 NOT_AUTHORIZED；不得将试用文档当作已验收能力。
- **version**：0.4.1
- **status**：released:AUTHORIZED_FOR_TRIAL
- **tests**：verification/check_toolkit.py；tests/test_checker_v03.py
- **known_issues**：未开展真实发布流程演练。；文档集合生效不改变真实客户端加载/运行 UNVERIFIED；不得宣称生产可用。
- **boundary**：不擅自清理或发布 GitHub；不自动归档旧版。

### SKILL-06 — safe-data-management 数据安全、备份恢复与测试隔离

- **id**：SKILL-06
- **name**：safe-data-management 数据安全、备份恢复与测试隔离
- **type**：skill
- **purpose**：测试隔离、原生一致性备份、恢复演练、数据污染检查与敏感信息脱敏。
- **module**：-
- **location**：skills/safe-data-management/SKILL.md
- **entrypoint**：读取 SKILL.md，满足触发条件后按流程执行
- **inputs**：测试对象、白名单、备份目标、脱敏要求。
- **outputs**：隔离与备份方案、演练记录、脱敏报告。
- **parameters**：见 SKILL.md。
- **environment**：与 M05、M06 配合；不自动安装数据库工具。
- **limitations**：文档状态 RELEASED；试用授权 AUTHORIZED_FOR_TRIAL（2026-12-22）；运行验证仍 UNVERIFIED：未做真实客户端加载验证；生产使用 NOT_AUTHORIZED；不得将试用文档当作已验收能力。
- **version**：0.4.1
- **status**：released:AUTHORIZED_FOR_TRIAL
- **tests**：verification/check_toolkit.py；tests/test_checker_v03.py
- **known_issues**：未在真实数据库上演练备份恢复。；文档集合生效不改变真实客户端加载/运行 UNVERIFIED；不得宣称生产可用。
- **boundary**：不对真实生产数据执行破坏性测试。

### SKILL-07 — software-acceptance 软件质量与真实环境验收

- **id**：SKILL-07
- **name**：software-acceptance 软件质量与真实环境验收
- **type**：skill
- **purpose**：四层验收（自动化/真实入口/人工/发布）与 L0–L3 衔接，六态判定并防止越层宣称通过。
- **module**：-
- **location**：skills/software-acceptance/SKILL.md
- **entrypoint**：读取 SKILL.md，满足触发条件后按流程执行
- **inputs**：待验交付物、各层证据、必测项与跳过记录。
- **outputs**：分层判定结论与缺口清单。
- **parameters**：见 SKILL.md。
- **environment**：与 verification/ 下检查脚本配合。
- **limitations**：文档状态 RELEASED；试用授权 AUTHORIZED_FOR_TRIAL（2026-12-22）；运行验证仍 UNVERIFIED：未做真实客户端加载验证；生产使用 NOT_AUTHORIZED；不得将试用文档当作已验收能力。
- **version**：0.4.1
- **status**：released:AUTHORIZED_FOR_TRIAL
- **tests**：verification/check_toolkit.py；tests/test_checker_v03.py
- **known_issues**：未用于独立验收角色评审。；文档集合生效不改变真实客户端加载/运行 UNVERIFIED；不得宣称生产可用。
- **boundary**：不自行宣布正式验收通过；必测项跳过不得宣称该层通过。

### STD-01 — 工程原则 V0.41

- **id**：STD-01
- **name**：工程原则 V0.41
- **type**：standard
- **purpose**：人类授权边界、施工优先、资源预算、历史保护、真实证据、独立验收、阻断区分与合理停止、归档清理、防止重复调查与递归保障的原则文本。
- **module**：-
- **location**：docs/engineering-principles.md
- **entrypoint**：阅读；在任务书中引用编号
- **inputs**：无
- **outputs**：原则条款 P1–P16 与变更记录
- **parameters**：无
- **environment**：文本
- **limitations**：限 AET 内部使用。不替代学校现行规范。
- **version**：0.4.1
- **status**：effective:internal
- **tests**：verification/check_toolkit.py；tests/test_checker_v03.py
- **known_issues**：需校长批准后生效。
- **boundary**：不覆盖学校现行有效规范；学校治理规范候选稿仅作参考。

### STD-02 — 验收规范 V0.41

- **id**：STD-02
- **name**：验收规范 V0.41
- **type**：standard
- **purpose**：定义 L0/L1/L2/L3 分层、必测项、跳过与失败记录规则、独立验收边界。
- **module**：-
- **location**：docs/acceptance-spec.md
- **entrypoint**：阅读；与 verification 脚本对应
- **inputs**：无
- **outputs**：分层门槛与检查清单
- **parameters**：无
- **environment**：文本
- **limitations**：限 AET 内部使用。不替代学校现行规范。
- **version**：0.4.1
- **status**：effective:internal
- **tests**：verification/check_toolkit.py；tests/test_checker_v03.py
- **known_issues**：L3 多客户端真实 Agent 验收未纳入本轮强制项。
- **boundary**：不替代独立验收结论。

### STD-03 — Skill 编写规范（继承并适配 V0.3）

- **id**：STD-03
- **name**：Skill 编写规范（继承并适配 V0.3）
- **type**：standard
- **purpose**：规定 SKILL.md 结构、frontmatter、触发条件、安全边界、验收层级与登记要求。
- **module**：-
- **location**：docs/skill-authoring-spec.md
- **entrypoint**：阅读
- **inputs**：无
- **outputs**：Skill 写作与评审规则
- **parameters**：无
- **environment**：文本
- **limitations**：保留 V0.2.3 继承材料的成熟度。
- **version**：0.2.3-inherited
- **status**：candidate:inherited
- **tests**：verification/check_toolkit.py；tests/test_checker_v03.py
- **known_issues**：尚未逐条对照 V0.3 七个 Skill 的更新内容。
- **boundary**：不替代 skill-creator 等外部规范。

### STD-04 — AI Agent 工程任务书编写规范 V2.0

- **id**：STD-04
- **name**：AI Agent 工程任务书编写规范 V2.0
- **type**：standard
- **purpose**：在 V1.0 基础上支持简洁任务书与按风险增减约束的分级写法，明确授权、预算、停止条件与交付。
- **module**：-
- **location**：Taskbook-Standard/AI Agent 工程任务书编写规范 V2.0.md
- **entrypoint**：阅读；任务书正文引用
- **inputs**：无
- **outputs**：规范条款、结构化元数据契约、检查清单
- **parameters**：无
- **environment**：文本；V1.0 原文与 docx 作为继承来源保留
- **limitations**：限 AET 内部使用。V2.0 Word 版未同步。
- **version**：2.0
- **status**：effective:internal
- **tests**：tests/test_integration.py；tests/test_checker_v03.py
- **known_issues**：V1.0 docx 与 V2.0 markdown 并存，docx 仅作历史原文。
- **boundary**：不修改历史 V1.0 原文。

### TPL-01 — 任务书模板集 V2.0（八类）

- **id**：TPL-01
- **name**：任务书模板集 V2.0（八类）
- **type**：template-set
- **purpose**：八类任务书模板（通用/调查/开发/修复/多代理/审计/验收/恢复）的 Markdown 正文与结构化 JSON 元数据，含 T1–T4 示例。
- **module**：-
- **location**：Taskbook-Templates
- **entrypoint**：复制模板文件；JSON 供 preflight 示例与模板校验使用
- **inputs**：任务信息
- **outputs**：填充后的 .md 与对应任务书 JSON
- **parameters**：模板变量见各 JSON 的 required_variables / optional_variables。
- **environment**：文本；示例 JSON 可被 M01 preflight 校验
- **limitations**：限 AET 内部使用。元数据 schema_version 为 2.0。
- **version**：2.0
- **status**：effective:internal
- **tests**：tests/test_integration.py；tests/test_checker_v03.py
- **known_issues**：部分类别模板内容仍有重叠，未合并。
- **boundary**：不替代正式任务书签发。

### TPL-02 — 工程及交付模板集（九份）

- **id**：TPL-02
- **name**：工程及交付模板集（九份）
- **type**：template-set
- **purpose**：验收报告、审计报告、检查点、交接说明、多代理分工、阶段报告、发布检查清单、子代理交付、Skill 模板。
- **module**：-
- **location**：templates
- **entrypoint**：复制模板并按提示填写
- **inputs**：工程记录
- **outputs**：结构化工程文档
- **parameters**：模板版本 0.3.2
- **environment**：文本
- **limitations**：限 AET 内部使用。工程模板以继承内容为主。
- **version**：0.3.2
- **status**：effective:internal
- **tests**：verification/check_toolkit.py；tests/test_checker_v03.py
- **known_issues**：模板与 M01 字段的机器校验仅覆盖 JSON 类模板。
- **boundary**：不修改历史模板原文（保留在继承说明中）。

### VER-01 — L0 骨架与一致性自检

- **id**：VER-01
- **name**：L0 骨架与一致性自检
- **type**：verification
- **purpose**：检查目录骨架、必需文档、模板版本、Skill 结构、注册表同步、版本号一致性、陈旧版本号与缓存残留。
- **module**：-
- **location**：verification/check_toolkit.py
- **entrypoint**：python -B verification/check_toolkit.py [--root DIR]
- **inputs**：工程根目录
- **outputs**：[OK]/[FAIL]/[WARN] 行与 SUMMARY: PASS=x FAIL=y WARN=z；退出码 0/1
- **parameters**：--root 默认为脚本上级目录
- **environment**：Python >=3.10，仅标准库
- **limitations**：只做静态骨架检查；通过不代表任何功能可用；不替代 L1/L2。
- **version**：0.4.1
- **status**：verified:l0
- **tests**：tests/test_checker_v03.py
- **known_issues**：不解析 docx。
- **boundary**：只读；不修改工程文件。

### VER-02 — L2 真实入口验证脚本

- **id**：VER-02
- **name**：L2 真实入口验证脚本
- **type**：verification
- **purpose**：通过真实子进程执行 AET CLI，覆盖任务书检查、未授权拒绝、预算停止、证据复核、交接与生命周期、范围判定、索引一致性。
- **module**：-
- **location**：verification/l2_real_entry.py
- **entrypoint**：python -B verification/l2_real_entry.py [--root DIR] [--out FILE]
- **inputs**：受控临时目录；工程根目录
- **outputs**：逐项 PASS/FAIL/SKIP 行、SUMMARY、可选原始 JSON 证据文件；退出码 0/1
- **parameters**：--root、--out
- **environment**：Python >=3.10，仅标准库；所有写入限于临时目录，结束后清理
- **limitations**：真实入口指本机 CLI 子进程，不是多客户端真实 Agent（L3）；不等于独立验收。
- **version**：0.3.2
- **status**：verified:l2
- **tests**：verification/l2_real_entry.py
- **known_issues**：不覆盖图形界面或多模型供应商行为。
- **boundary**：不修改工程与历史资产；不调用网络。

### REG-INDEX — 能力索引查询与一致性核验

- **id**：REG-INDEX
- **name**：能力索引查询与一致性核验
- **type**：index
- **purpose**：查询、检索工具/能力条目并核对索引与实际文件、模块属性、CLI 子命令、测试路径和人类可读视图一致。
- **module**：registry.query:validate,load_index,render_markdown
- **location**：registry/capabilities.json
- **entrypoint**：python -B -m registry list|show <ID>|search <term>|verify|write-doc
- **inputs**：registry/capabilities.json、registry/capabilities.md、工程文件
- **outputs**：列表/条目 JSON/检索结果/一致性问题清单
- **parameters**：见 registry/query.py argparse
- **environment**：Python >=3.10，仅标准库
- **limitations**：verify 只核对存在性与文档同步，不执行工具；状态字段为人工登记，须与实际测试记录一致。
- **version**：0.4.1
- **status**：verified:l1+l2
- **tests**：tests/test_registry.py；verification/l2_real_entry.py
- **known_issues**：条目状态更新需人工维护，未自动由测试结果生成。
- **boundary**：只读查询；write-doc 仅重写 registry/capabilities.md。

### MOD-M08 — injection_guard 不可信内容标记与注入检测

- **id**：MOD-M08
- **name**：injection_guard 不可信内容标记与注入检测
- **type**：module
- **purpose**：对外部文本做不可信来源标记，并以可审计的启发式模式检测提示词注入（忽略先前指令、角色覆盖、工具调用诱导、伪造授权等），在文本影响工具决策前给出结构化判定。
- **module**：modules.injection_guard:mark_untrusted,detect_injection,check_tool_output
- **location**：modules/injection_guard.py
- **entrypoint**：import modules.injection_guard（库调用）；无独立 CLI
- **inputs**：文本字符串；可选 policy（阈值与阻断集）。
- **outputs**：mark_untrusted 返回带 trust/source/marker 的字典；detect_injection 返回 decision(benign/suspicious/malicious)/blocked/score/matches/reasons。
- **parameters**：detect_injection(text, *, policy=None)；check_tool_output(text, *, policy=None)。
- **environment**：Python >=3.10，仅标准库
- **limitations**：启发式模式匹配，非语义保证；强混淆/编码/新型注入可能漏检；不做工具调用、不改文件；不替代模型判断。
- **version**：0.4.2
- **status**：candidate:tested
- **tests**：tests/test_v042_modules.py
- **known_issues**：模式集需随攻防演进维护。
- **boundary**：只读、纯函数；不执行任何工具或文件操作。

### MOD-M09 — enforced_entry 单一受控执行入口

- **id**：MOD-M09
- **name**：enforced_entry 单一受控执行入口
- **type**：module
- **purpose**：为文件写入提供唯一受控入口，强制通过 ScopePolicy（可选 M07 授权判定）后才调用宿主的写入回调，收窄 V0.41 的“可选调用点”缺口。
- **module**：modules.enforced_entry:EnforcedExecutor
- **location**：modules/enforced_entry.py
- **entrypoint**：import modules.enforced_entry（库调用）；无独立 CLI
- **inputs**：ScopePolicy；可选 authorization_decision；write(target,data,operation,invoke)。
- **outputs**：结构化 executed/blocked/reason/scope/sha256；事件日志。
- **parameters**：EnforcedExecutor(policy, *, authorization_decision=None, emit=None)。
- **environment**：Python >=3.10，仅标准库
- **limitations**：进程内协作式闸门（S2+），非 OS 沙箱；绕过本执行器的直接 open()/os 写入无法阻止；S3 需宿主 OS 权限/隔离。禁止宣传为 S3。
- **version**：0.4.2
- **status**：candidate:tested
- **tests**：tests/test_v042_modules.py
- **known_issues**：需宿主把所有写入路由到本执行器并配合 OS 权限。
- **boundary**：模块自身不做 I/O；实际写入由宿主 invoke 回调执行。
