# 公共模块 · AET V0.43（0.4.3，限定生效）

> V0.42 候选新增：M08 `injection_guard`（不可信内容标记 + 启发式注入检测 + 工具输出检查）、M09 `enforced_entry`（单一受控执行入口，S2+，非 OS 沙箱）；M07 `authorization` 增加审批文本/HMAC 绑定与 `strict_approval` 严格模式（默认关闭，向后兼容）。上述为 V0.42 历史增量，已纳入 V0.43 公开版；M08/M09 仍为 candidate:tested，整体 CONDITIONAL PASS。以下 V0.41 继承边界继续适用。

## 继承使用边界（源自 V0.41）

- preflight 的 ok、eligible 和 ready 保留原静态语义。目标路径用 task.target 明示，outputs 仅描述产物。运行准入有阻断退出 1，输入解析错误退出 2，未核验退出 3。即使声明已批准也需宿主核实独立授权、环境、预算和停止条件。
- M07 受保护对象及下级一律拒绝。上级仅放行授权内的非递归 read、list、stat、inspect、preflight、list_dir、list_directory，其他或未指定操作拒绝并返回 protected_ancestor。宿主必须如实绑定操作和每个源、目标路径，逐个检查，不得用只读标识包装写入或递归访问。需阶段、操作、目标及含任务号、引用、授权摘要和两个相符批准摘要的独立锚。相对路径以调用时工作目录为基准，建议传绝对路径。授权有效区间左闭右开。额度声明不扣账。任务书分钟换算为预算秒，absolute_deadline_epoch 与 deadline_epoch 均为 Unix 秒。到点拒绝新租约，宿主负责终止。
- M02 对禁区上级要求工具名为上述只读标识（可带 fs. 前缀），声明动作也必须只读。区分大小写，精确名称或末尾星号前缀，拒绝优先。路径按 realpath 检查，不能防检查后替换。操作字段仅启发式识别，不解析任意脚本。无审计器或记录失败不能保证留痕，调用可能已经执行。指纹去重限当前实例。
- M04 撤销后回 RUNNING，复核后重新冻结。持久化后审计失败看 audit_status。M05 写探测使用已有目录内临时文件，工具发现只证明路径。M06 同一实例串行写链，不支持跨实例并发。严格目录核验指定 detect_extra=True。


Python 3.10+，仅标准库。从工程根目录执行：

```bash
python -B -m modules --help
python -B -m modules preflight Taskbook-Templates/examples/t3-multi-agent.json --root .
python -B -m registry list
python -B -m unittest discover -s tests -p "test_*.py"
```

命令输出 JSON；退出码：0 通过，1 静态拒绝/阻塞或校验失败，2 参数/解析/入口错误，3 预检运行条件或具体授权未核验。所有模块只读或仅写入调用方指定路径，不联网、不启动守护进程。

| 模块 | 入口与配置 | 输出与边界 |
|---|---|---|
| M01 `preflight` | `preflight(document, *, root, facts=None, external_inputs=None, emit=None, now_epoch=None)`；CLI `python -B -m modules preflight <doc> --root <dir> [--facts F] [--now-epoch E] [--external-input TASK PATH]` | 保留 `ok/status/reasons/eligible/ready`，新增 `structure`、`compliance`、`authorization`、`environment`、`runtime_admission` 分层报告；文档级 `authorization`（仅 `EFFECTIVE` 生效）与 `environment`（`python_min`/`tools`）；任务级 `target` 边界与 `stop_conditions`；预算 `absolute_deadline_epoch` 校验。静态通过不等于合规或准入 |
| M02 `call_guard` | `CallGuard(task_id, policy=Policy(), *, clock=monotonic, classify=None, emit=None, poll_tools=(), retry_safe_tools=(), scope=None)`；`ScopePolicy`、`assess_call(tool, arguments, policy)` | `run(...)` 返回 `ok/executed/value/reason/fingerprint/audit_status` 等；`assess_call` 返回 `decision`（ALLOW/DENY/UNKNOWN）、`reasons`、`paths`；高风险工具与越界路径默认拒绝。进程内协作式闸门，非操作系统沙箱 |
| M03 `budget` | `Budget(task_id, *, limits, agent_limits=None, reserve=None, duration=None, closing_seconds=0, slots=1, ...)`；`time_status`、`evaluate_time_spec`；CLI `python -B -m modules budget <spec.json> [--now-epoch E]` | 额度、并发租约、收尾保留与绝对截止时间（`deadline_epoch`）；`time_report()`/`should_stop()` 给出 EXHAUSTED/CLOSING/OK；不主动杀进程，不采集平台真实额度 |
| M04 `lifecycle` | `Lifecycle.create(...)`/`Lifecycle.load(...)`；`transition/record/checkpoint/handoff/authorize/freeze/accept/make_effective/status_summary`；CLI `python -B -m modules handoff <checkpoint.json> --task ID --version VER` | 状态：NEW / PENDING_AUTHORIZATION / RUNNING / PAUSED / INTERRUPTED / CLOSING / BLOCKED / COMPLETED / FROZEN / ACCEPTED / EFFECTIVE / FAILED / CLOSED；`status_summary()` 分列施工完成、候选冻结、验收通过、正式生效四轴；单文件单写入者 |
| M05 `environment` | `check_path`、`decode_text`、`validate_model_params`、`classify_error`、`query_process_identity`、`verify_process_identity`、`runtime_survey`；CLI `python -B -m modules environment [--python-min X.Y] [--probe-tool NAME] [--write-dir DIR]` | 路径/编码校验、错误分类、只读进程身份核对、运行环境调查（OS/Python/工具存在性/临时目录写探针）；不安装工具、不改系统配置；进程核对存在 TOCTOU 窗口 |
| M06 `audit` | `EventLog(path=None, identities=(), chained=False)`、`redact`、`register_evidence`、`verify_evidence`、`build_manifest`、`verify_manifest`、`compare_manifests`、`verify_chain`、`compare_samples`、`summarize`；CLI `python -B -m modules verify-evidence <record.json>` | 结构化事件、模式脱敏、证据摘要登记/复核、文件清单 SHA-256 与差异、`chained=True` 时 seq/prev_hash/entry_hash 哈希链；`TRUST_LEVELS` 说明证据强度。哈希仅防误改，不防有写权限者整体重写 |
| M07 `authorization` | `evaluate_authorization(record, *, anchor=None, revocation=None, now=None, stage=None, operation=None, target=None)`、`record_digest(record)`；CLI `python -B -m modules authorization <record.json> [--anchor A] [--revocation R] [--now E] [--stage S] [--operation O] [--target T]` | 只读核验授权记录的摘要、锚、时间窗、阶段/操作、解析后路径根与保护对象；返回 ALLOWED / DENIED / UNVERIFIED；**缺独立锚一律 UNVERIFIED（退出 3）**；不验证批准原件来源、不写信任根、不继承历史授权（设计思路选择性继承自 AET-MIN `authz.py`，已重写去除环境绑定） |
| M08 `injection_guard` | `mark_untrusted(text, source)`、`detect_injection(text, *, policy=None)`、`check_tool_output(text, *, policy=None)`；无独立 CLI | 不可信内容来源标记 + 启发式注入模式检测（忽略先前指令/角色覆盖/工具调用诱导/伪造授权/中英文），返回 benign/suspicious/malicious 与匹配码；**启发式非语义保证，可能漏检混淆/编码注入**；纯函数，不执行工具、不改文件 |
| M09 `enforced_entry` | `EnforcedExecutor(policy, *, authorization_decision=None, emit=None)`；`write(target, data, *, operation, invoke)`；无独立 CLI | 单一受控文件写入入口，强制 ScopePolicy（可选 M07 判定）后才调用宿主写入回调；返回 executed/blocked/scope/sha256 与事件日志；**S2+ 进程内协作式，非 OS 沙箱，绕过本入口的直接写入无法阻止（S3 不成立）** |

## 依赖与边界

- 模块间单向依赖：M01 使用 M05 的路径/错误分类；各模块通过调用方传入的 `emit` 回调写 M06；M04 可保存 M03 `snapshot()` 与 M06 证据 ID；M07 不依赖其他业务模块。
- M02 为**进程内协作式**防护；M03 时间为建议性提示；M04 检查点不防拥有写权限者整体重写；M06 哈希链/清单不是独立可信证据；M07 缺外部锚时只给 UNVERIFIED。系统级隔离、真实资源额度与独立验收仍由宿主环境与人工落实（原则 P3、P4、P7）。
- 接口细节与已验证边界以 `registry/capabilities.json`（`python -B -m registry show MOD-M01` 等）为准。

[测试说明](../tests/README.md) · [验收规范](../docs/acceptance-spec.md) · [工程原则](../docs/engineering-principles.md) · [历史接口规划（V0.2.3 继承原文）](../docs/module-interface-plan.md)

## 继承内部使用限制（源自 V0.41）

以 python -B -m modules validate-v2 实例.json --root 绝对根 检查静态契约。candidate-run 实例.json 策略.json 请求.json 仅供隔离测试。宿主通过 AET_HOST_POLICY_SHA256 独立固定策略原始字节摘要，任务不得设置。策略含 root、mode、owner、inputs、revoked、steps、audit_record 和 audit_anchor。请求仅含 step、operation、target、text。仅支持 prepare → build → verify → freeze，账本目录 ledger 须已存在。示例使用合成锚，禁止作为生产授权。

V0.41 按 J-CLOSE-01—06 限定生效。candidate-run 还要求外部 AET_HOST_TAIL，不能自行证明信任来源。FT14 BLOCKED。
