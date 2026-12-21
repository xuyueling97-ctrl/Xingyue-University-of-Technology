# 0.3.1 接口对照

现行 M01–M07 签名及入口见 [模块表](../modules/README.md) 和 [索引](../registry/capabilities.md)。M03 资源申请与回收、M05 异常分类已实现。下方保留早期设计，planned 及旧接口只描述当时计划。

# 公共模块接口规划（V0.2）

> **V0.3 继承说明**：本文件继承自 V0.2.3 工作树原文，未在 XUT-AET-V03-R1 中重审，仅作历史设计参考；V0.3 实际接口以 `modules/README.md` 与 `registry/capabilities.json` 为准。

> V0.2.3 当前实现以 [公共模块接口](../modules/README.md) 为准。下文保留 V0.2 设计签名、整体计划与当时状态。data-guard、主动终止、跨客户端工具登记和全量发布打包仍属规划。

> 文档状态：**规划 / 草案（PLANNED DRAFT）**。本文档全部内容为接口规划，不含任何实现代码。
> 版本：V0.2-draft1 ｜ 日期：2026-11-30 ｜ V0.1 由子代理 B 编写，V0.2 由主代理增强
> V0.2 变更：逐模块补充输入输出与错误形态、错误处理策略（P5 三段式）、安全约束；
> 新增模块间依赖关系小节；纳入 P12（逐步落盘）/ P13（阶段报告）/ P14（受控并行）落点。
> 工程原则编号 P1~P14 的完整定义见 docs/engineering-principles.md；
> 验收体系见 docs/acceptance-spec.md；实现优先级与排期见 docs/roadmap.md。

## 1. 目的与范围

- 目的：为「跨 AI 编程客户端的通用工程工具包」规划一组公共模块，统一
  进程安全、数据隔离、环境诊断、工具登记、算力预算、证据打包与交接上下文
  等跨 Skill 的公共能力，避免七个 Skill 各自重复实现、实现口径不一致。
- 当前阶段边界（重要声明）：
  1. **只做接口规划，不写实现代码**；所有模块状态一律为 `planned`；
  2. **不迁移任何其他项目的源代码**；「候选代码来源」仅作为后续调研线索记录，
     是否采用以 research/reference-projects-index.md 的调研结论为准；
  3. 模块实现预计进入 V0.3+（V0.2 任务书明确「不急于实现全部公共模块」），
     届时按 docs/acceptance-spec.md 的 L1~L3 验收；
  4. 实现必须优先使用 Python 标准库，禁止引入第三方运行时依赖。
- 版本纪律（P8）：版本冻结后的功能修改一律进入新版本规划文档。

## 2. 推导方法

从七个 Skill 的工作流需求出发，归纳「至少两个 Skill 都需要」或「跨客户端通用」
的公共能力，再归并为模块。映射关系如下（取舍理由见各模块小节与第 6 节）：

| 来源 Skill | 核心需求 | 归并出的公共能力 | 对应模块 |
|---|---|---|---|
| software-acceptance | 分级验收、异常记录、报告产出 | 异常三段式报告、证据收集 | env-diagnose、evidence-pack |
| local-app-lifecycle | 应用启动、停止、进程安全 | 进程身份校验与安全停止 | process-guard |
| safe-data-management | 测试隔离、备份、恢复 | 快照 / 恢复 / 隔离工作区 | data-guard |
| external-tool-discovery | 工具发现、登记、真实性验证 | 工具注册表与验证 | tool-registry |
| project-handoff | 交接信息持久化与恢复 | 交接状态序列化 | handoff-context |
| multi-agent-development | 三模式、算力预算 | 模式开关与预算闸门 | token-budget |
| release-readiness | 发布证据、版本冻结 | 证据打包与冻结纪律 | evidence-pack |

## 3. 模块总览

| 模块 | 一句话用途 | 支撑 Skill | 映射原则 | 状态 |
|---|---|---|---|---|
| process-guard | 进程身份校验与安全停止 | local-app-lifecycle | P2/P4/P5 | planned |
| data-guard | 测试隔离、备份与恢复守卫 | safe-data-management | P3/P6 | planned |
| env-diagnose | 环境诊断与结构化异常报告 | 全部 Skill | P5 | planned |
| tool-registry | 外部工具发现与登记 | external-tool-discovery | P6/P7 | planned |
| token-budget | 多代理算力预算与三模式 | multi-agent-development | P9/P10/P14 | planned |
| evidence-pack | 发布 / 交付证据打包 | software-acceptance、release-readiness | P7/P8/P13 | planned |
| handoff-context | 交接上下文序列化与恢复 | project-handoff | P5/P12 | planned |

通用约定（对所有 planned 模块生效）：

1. 接口仅为草案签名，表达意图与约束，不承诺最终命名与参数顺序；
2. 任何失败路径都必须返回结构化结果（含原因与后续操作指引），禁止静默吞错（P5）；
3. 涉及文件 / 路径的入参一律使用绝对路径；
4. 所有模块实现后必须可被 tests/ 下的纯标准库测试覆盖（注意 P1：测试通过≠验收通过）；
5. 所有模块默认工作在「节能模式」的预算约束下（见 token-budget，P9/P10）；
6. **统一错误形态（V0.2）**：失败一律返回 `{ok: bool, reason: str, guidance: list[str], evidence: dict}`
   形态的结构化结果，可经 env-diagnose.format_report 渲染为三段式报告（P5）；
7. **输入输出纪律（V0.2）**：入参先校验后使用（非法入参返回结构化错误而非抛异常中断）；
   返回值必须可 JSON 序列化或可渲染为 markdown，便于落盘（P12）与入证据包（P13）；
8. **安全约束基线（V0.2）**：不外发任何采集数据；不修改用户全局环境（PATH / 注册表 / 全局配置）；
   涉及写操作前先快照（P3）；日志与报告自动脱敏（P5/P11）。

## 4. 模块接口草案

### 4.1 process-guard —— 进程身份校验与安全停止

用途：在停止本地应用 / 杀死进程之前，先确认「这就是我们启动的那个进程」，
再执行分级停止（优雅 → 强制）。支撑 local-app-lifecycle 的安全边界。

```python
class ProcessInfo:      # pid, name, exe_path, cmdline, start_time, user
class ProcessFingerprint:  # exe_path, cmdline_keywords, started_before/after, user
class IdentityReport:   # matched: bool, evidence: dict, reason: str
class StopResult:       # stopped: bool, reason: str, guidance: list[str]   # P5

def list_matching_processes(pattern: str, include_self: bool = False) -> list[ProcessInfo]:
    """按可执行名 / 命令行关键字模糊匹配进程；默认排除自身。"""
def verify_process_identity(pid: int, expect: ProcessFingerprint) -> IdentityReport:
    """P4：停止前校验目标进程身份（exe 路径、命令行指纹、启动时间窗）。"""
def safe_stop(pid: int, expect: ProcessFingerprint,
              grace_s: float = 5.0, force_after_grace: bool = False) -> StopResult:
    """安全停止：先 verify_process_identity，通过后优雅终止；
    超时且 force_after_grace=True 才升级为强制终止。"""
```

参数说明：`expect` 为停止前登记的目标进程指纹；`grace_s` 为优雅终止等待时长；
`force_after_grace` 控制是否允许升级为强制终止（默认 False，宁可失败不可误杀）。

不变量 / 约束：

- 任何停止动作前必须完成身份校验；校验失败时不得发送任何终止信号，
  必须返回带原因与指引的 StopResult（P4/P5）；
- 只对「用户实际使用的启动入口」启动的进程执行停止（P2）；
- 不假设目标进程与当前用户同权限；权限不足时报告而非提权重试。

映射原则：P4（停止前校验身份）、P2（测试真实启动入口）、P5（失败须给指引）。

V0.2 补充（输入输出 / 错误处理 / 安全约束）：
- 输入输出：查询类输入为可执行名 / 命令行关键字，输出 ProcessInfo 列表；
  停止类输入为 pid + ProcessFingerprint，输出 IdentityReport / StopResult；
- 错误形态：权限不足、进程已退出、指纹不匹配、平台 API 缺失 → 一律返回
  StopResult(stopped=False)，reason 写明具体环节，guidance 给出下一步（如
  「以管理员复核 PID 后重试」），并经 env-diagnose 渲染为三段式（P5）；
- 错误处理：校验不通过绝不发送终止信号；优雅等待中进程自行退出视为成功；
  超时且 force_after_grace=False → 返回「需人工确认」而非升级强杀；
- 安全约束（无关进程保护）：禁止按进程名盲杀；系统进程、用户日常应用、
  同名其他项目进程、父进程链一律禁止触碰；force_after_grace 默认 False（P4）。

状态与代码来源：planned（V0.1 无实现）。
候选代码来源：候选，待调研：见 research/reference-projects-index.md
（该文件由并行任务产出，可能尚未存在）。

### 4.2 data-guard —— 测试隔离、备份与恢复守卫

用途：保证自动化测试与实验性操作不触碰正式数据；任何写操作前有快照、
出错后可恢复。支撑 safe-data-management。

```python
class Snapshot:        # snapshot_id, created_at, paths, manifest_path, checksum
class RestoreReport:   # restored: list[str], skipped: list[str], reason: str

def snapshot(paths: list[str], backup_root: str, label: str = "") -> Snapshot:
    """对目标文件 / 目录做写前备份快照，产出清单与校验和（P3）。"""
def restore(snapshot_id: str, backup_root: str, target_root: str | None = None) -> RestoreReport:
    """按快照恢复；默认恢复到原路径，target_root 非空则恢复到隔离位置。"""
def isolated_workspace(purpose: str, base_dir: str | None = None) -> "ContextManager[pathlib.Path]":
    """创建一次性隔离工作区（基于 tempfile），退出时清理；L1 测试的默认选择（P3/P6）。"""
def guard_database(conn_url: str, mode: str) -> "GuardResult":
    """mode ∈ {readonly, offline}：readonly 校验连接确实只读；offline 直接拒绝连接（P3）。"""
```

参数说明：`backup_root` 必须是正式数据目录之外的绝对路径；`label` 用于人工辨识。

不变量 / 约束：

- 先备份、后写入：没有成功 Snapshot 就不允许对正式数据执行写操作（P3）；
- restore 必须幂等；重复恢复不产生二次副作用；
- isolated_workspace 退出时必须清理，清理失败要报告而不是静默残留；
- 模拟数据 / 隔离副本中的测试结果不得记为真实数据验证（P6）。

映射原则：P3（不污染正式数据库）、P6（模拟 ≠ 真实）、P5（失败给指引）。

V0.2 补充（输入输出 / 错误处理 / 安全约束）：
- 输入输出：snapshot 输入绝对路径列表 + 项目外 backup_root，输出含清单与
  校验和的 Snapshot；restore 输入 snapshot_id，输出 RestoreReport（逐文件
  restored / skipped）；isolated_workspace 输出临时目录路径的上下文管理器；
- 错误形态：空间不足、源路径不存在、恢复校验不一致 → 结构化错误 + 指引；
  guard_database 对指向正式库的连接直接拒绝，指引写明改接测试库的步骤（P3）；
- 错误处理：备份成功以「校验和落盘」为准；恢复幂等，重复恢复无二次副作用；
- 安全约束：backup_root 强制校验在正式数据目录之外；清理临时区前列清单确认；
  备份与日志脱敏；快照记录即落盘依据，服务中断恢复（P12）。

状态与代码来源：planned（V0.1 无实现）。
候选代码来源：候选，待调研：见 research/reference-projects-index.md。

### 4.3 env-diagnose —— 环境诊断与结构化异常报告

用途：采集运行环境事实（OS、Python 版本、编码环境、PATH / 端口 / 磁盘等），
把异常翻译成 docs/acceptance-spec.md 第 10 节定义的
「现象 / 具体原因 / 后续操作指引」三段式报告。所有 Skill 通用。
V0.2.1（R03）：结论须携带「证据档位 + 来源环境」；扫描超时先分诊再归因，
不得直接写成「无边界递归」（V02-87）。【待实现】

```python
EVIDENCE_STAGES = ("clue", "installed", "identity", "runnable", "functional")
# 发现线索 → 确认安装 → 确认身份 → 确认可运行 → 确认功能可用；仅 functional 可写「可用」

class EnvironmentReport:      # os_name, python_version, locale, path_tools: dict, notes
class DiagnosticReport:       # phenomenon, root_cause, next_actions: list[str], context: dict
class ScanLimits:             # roots, max_depth=3, per_dir_timeout_s=30, total_timeout_s=120,
                              # follow_links=False, stop_conditions: list[str]  【待实现】

def collect_environment(targets: list[str] | None = None,
                        limits: ScanLimits | None = None) -> EnvironmentReport:
    """采集环境事实；targets 可为关心的工具名，limits 为可配置扫描边界（有默认值）。"""
def diagnose_exception(err: BaseException, context: dict | None = None) -> DiagnosticReport:
    """P5：把异常翻译为三段式报告；context 含证据档位与来源环境字段。"""
def triage_timeout(scan_log: dict) -> DiagnosticReport:
    """V02-87：按路径/深度/网络/权限/错误/耗时分诊；证据不足写「原因未确认」。【待实现】"""
def format_report(report: DiagnosticReport, style: str = "markdown") -> str:
    """渲染为 markdown / 纯文本，便于直接写入验收报告。"""
```

参数说明：`targets` 为可空的可选列表；`style` 目前规划 markdown 与 plain 两种；
`limits` 为空时使用上述默认值并在报告中留痕【待实现】。

不变量 / 约束：

- 每份 DiagnosticReport 的 next_actions 必须非空且可直接执行（P5）；
- 报告不得包含密钥、token、cookie 等敏感值（自动脱敏）；
- 禁止只输出异常类名或堆栈而不解释（P5）；
- 采集到的环境信息仅写入项目内报告，不上传、不外发；
- 每条工具结论必须带「证据档位 + 来源环境」；模拟结果不得写为真实可用（P6/P7）【待实现】；
- 扫描记录必须含目录 / 深度 / 超时 / 权限 / 停止条件；深度受限须显式披露，
  「未扫到」不得写成「未安装」（P5）【待实现】；
- 超时原因必须来自分诊数据，证据不足写「原因未确认 + 分诊数据 + 下一步」（V02-87）【待实现】；
- Linux / macOS 路径与命令差异为规范描述，本机仅 Windows，未验证。【待验证】

映射原则：P5（原因 + 指引）、P6（模拟 ≠ 真实）。支撑 Skill：全部（验收与交接场景都依赖）。

V0.2 补充（输入输出 / 错误处理 / 安全约束）：
- 输入输出：collect_environment 输入可选 targets 工具名列表，输出
  EnvironmentReport；diagnose_exception 输入异常对象 + 场景 context，输出
  DiagnosticReport（phenomenon / root_cause / next_actions / context）；
- 错误形态：单项采集失败只把该条标记「采集失败 + 原因」，不中断整体报告；
  报告渲染失败时降级输出纯文本版（P5）；
- 安全约束：自动脱敏密钥 / token / 连接串；采集结果只写入项目内报告，不外发；
- 落盘（P12）：DiagnosticReport 即标准落盘单元，直接写入阶段报告与交接文件。

状态与代码来源：planned（V0.1 无实现；V0.2.1 R03 仅规范，未实现）。
候选代码来源：候选，待调研：见 research/reference-projects-index.md。

### 4.4 tool-registry —— 外部工具发现与登记

用途：在 PATH 与可配置目录中渐进发现外部工具，按五档证据登记，
并对已登记工具做真实性验证。支撑 external-tool-discovery。
V0.2.1（R03）：不维护固定软件名称清单；未知项进人工候选；只有「功能可用」可写可用。【待实现】

```python
class ToolRecord:      # tool_id, name, version, exe_path, source, verified, last_verified_at,
                       # evidence_stage, origin_environment, scan_limits  【待实现：后 3 字段】
class VerifyResult:    # tool_id, verified: bool, evidence: str, reason: str,
                       # evidence_stage, scenario: str  【待实现：后 2 字段】

def discover_tool(name: str, extra_paths: list[str] | None = None,
                  limits: ScanLimits | None = None) -> ToolRecord | None:
    """跨平台 which/where；先线索后确认，未知项返回候选而非丢弃。"""
def collect_clues(sources: list[str] | None = None) -> list[dict]:
    """注册表卸载键 / .lnk / Appx / shim / .desktop / /Applications / 用户目录线索。【待实现】"""
def verify(tool_id: str, registry_file: str, real_run: bool = True) -> VerifyResult:
    """P6/P7：真实调用验证；real_run=False 不得置 verified=True；
    CLI --version 仅到 runnable 档，GUI 需启动与功能场景，不设 --version 门槛。【待实现】"""
def register(record: ToolRecord, registry_file: str) -> "RegistrationResult":
    """登记到项目内注册表（JSON 文件）；不修改全局环境变量。"""
def load_registry(registry_file: str) -> list[ToolRecord]:
    """读取注册表；文件缺失时返回空列表并给出指引而非抛错（P5）。"""
```

参数说明：`registry_file` 为项目内 JSON 路径（绝对路径）；
`real_run=False` 仅允许在明确标注「模拟」的场景使用；`limits` 为空时用 4.3 的默认值。

不变量 / 约束：

- `verified=True` 必须有真实运行证据；模拟验证永远不得置为 True（P6/P7）；
- 仅 EVIDENCE_STAGES 的 `functional`（确认功能可用）允许登记为「可用」；
  clue / installed / identity / runnable 只能写对应档位结论，不得越级（V02-19）【待实现】；
- GUI 程序无 CLI 版本入口不构成失败；`--version` 不作为所有工具的必要条件（V02-20）；
- 发现来源至少覆盖：PATH、注册表卸载键（Windows）、快捷方式 `.lnk`（Windows）、
  MSIX / Store 应用包（Windows）、scoop/chocolatey/winget shim、用户自定义目录；
  Linux 的 `.desktop` 与 macOS 的 `/Applications` 为规范描述，未在本机验证（V02-24）【待实现】；
- 扫描边界（目录 / 深度 / 超时 / 权限 / 停止条件）可配置且有默认值，逐次留痕（V02-22）【待实现】；
- 扫描超时先分诊后归因，禁止直接写「无边界递归」（V02-87）【待实现】；
- 注册表只写在项目目录内，禁止改写用户全局 PATH / 环境变量；
- 版本读取失败时记录「版本未知」而不是猜测。

映射原则：P6（模拟 ≠ 真实）、P7（未验证不得标通过）、P5。支撑 Skill：external-tool-discovery。

V0.2 补充（输入输出 / 错误处理 / 安全约束）：
- 输入输出：discover_tool 输入工具名 + 可选 extra_paths，输出 ToolRecord 或
  None；register / verify / load 均以项目内 JSON 注册表为介质，输出结构化结果；
- 错误形态：工具缺失 → 返回 None 并附「探测命令 + 建议动作」；版本读取失败 →
  version 记「未知」不猜测；注册表损坏 → 返回空表 + 修复指引，不抛异常中断；
- 安全约束：只写项目内注册表；禁止修改全局 PATH / 环境变量；快捷方式、
  历史配置等弱证据不得置 verified=True（与 Skill 的五档证据分级一致，P6/P7）；
- 落盘（P12）：登记 / 验证结果即写即存，供跨会话与跨客户端比对。

状态与代码来源：planned（V0.1 无实现；V0.2.1 R03 仅规范，未实现）。
候选代码来源：候选，待调研：见 research/reference-projects-index.md。

### 4.5 token-budget —— 多代理算力预算与三模式

用途：为多代理协作提供节能 / 均衡 / 高吞吐三种模式（默认节能），
并做预算估算、闸门控制与并发容量管理。预算上限包含安全收尾额度，
主代理与子代理分别记账，额度类型与供应商容量分开记录，避免假设用户
拥有充足 Token、无限免费额度或无限并发容量。支撑 multi-agent-development。

```python
MODES = ("eco", "balanced", "high-throughput")  # 节能 / 均衡 / 高吞吐；默认 eco（P9）
ALLOWANCE_KINDS = ("free", "paid", "subscription")  # 免费 / 付费 / 订阅额度
CALL_KINDS = ("load", "normal", "stream", "tool", "subagent")  # 验证状态分别记录

class BudgetPlan:      # total_limit, warn_at, halt_at, closeout_reserve,
                       # max_parallel_agents, deadline, allowance_kind,
                       # supplier_capacity, preauthorization
class Consumption:     # agent_id, role ∈ {main, sub}, model_route, allowance_kind,
                       # used_tokens, used_cost, elapsed, evidence_at
class BudgetDecision:  # action ∈ {proceed, warn, halt, closeout}, reason,
                       # guidance: list[str]
class ErrorClass:      # kind ∈ {deterministic, recoverable, local_scheduling},
                       # reason, retryable: bool, evidence: dict

def set_mode(mode: str) -> None: ...
def get_mode() -> str:
    """返回当前模式；未设置时返回 'eco'（默认节能，P9）。"""
def estimate_task_budget(task_desc: str, steps: int, mode: str | None = None) -> "BudgetEstimate":
    """P10：按模式估算任务 token / 费用区间；无额度信息时按最坏情况估计。"""
def check_and_gate(plan: BudgetPlan, consumed: list[Consumption]) -> BudgetDecision:
    """预警线 / 执行停止线 / 安全收尾额度三分支闸门，不允许静默继续（P10）。"""
def classify_error(err: dict) -> ErrorClass:
    """确定性参数错误不重试；可恢复错误只在预授权范围内退避 / 排队 / 接力。"""
def probe_capacity(route: str, probe_budget: BudgetPlan) -> dict:
    """最小安全请求探测并发能力；显式授权前默认关闭，未测项写「未知」。"""
def release_agent_slot(agent_id: str) -> dict:
    """回收已结束代理占用的槽位，供动态并发上限重新计算（P14）。"""
```

参数说明：`mode=None` 时沿用当前全局模式；`steps` 为预估任务步数。
`total_limit` 是用户授权上限，包含 `closeout_reserve`；`halt_at` 之后仅允许
`closeout` 动作（停止任务、落盘、写阶段报告、必要汇报），不得继续推进任务。
不使用与 `halt_at` 冲突的固定超支系数；若用户另授权额外额度，须更新
`total_limit` 与 `preauthorization` 并留痕。

不变量 / 约束：

- 默认模式必须是 eco；新模式必须显式设置（P9）；
- 任何多代理并行计划必须声明模式、预算上限、额度类型、安全收尾额度与
  无人值守预授权后才可启动（P9/P10/P14）；
- halt 决策不可被任务参数覆盖为「静默继续」；halt 时必须给出
  剩余工作量与可选降级方案（P10/P5）；closeout 不得用于推进任务；
- 主代理与子代理消耗分别记账，汇总值只用于总闸门，不能替代分账；
- 免费 / 付费 / 订阅额度与供应商容量分开记录，未知值标「未知」，
  不用其他路由的数字填补（P6/P7/P10）；
- 确定性错误（参数 / 模型 / 推理级别 / 权限）不可重试；可恢复错误
  （限流 / 传输 / 超时）须遵守 Retry-After 与预授权边界；本地调度错误
  （槽位 / 重复字段 / 协议转换）先回收槽位、核对最终参数再决策；
- 多代理同时失败不得直接判定供应商故障，须逐条核对错误类别、路由、
  推理级别与额度状态（case-012）；
- 已结束代理占用的槽位须先回收再评估并发；并发上限按探测结果动态调整；
- 三模式只影响并行度与调用频率，不降低安全边界（P11 优先级更高）。

映射原则：P9（三模式，默认节能）、P10（预算闸门）、P11（能力限制披露）、
P14（受控并行闸门、槽位回收）。

V0.2.1 补充（输入输出 / 错误处理 / 安全约束）：
- 输入输出：set_mode / get_mode 管理全局模式；estimate_task_budget 输出区间
  估计；check_and_gate 输入 BudgetPlan + 按代理分列的 Consumption 列表，
  输出 proceed / warn / halt / closeout + guidance；classify_error 输出
  ErrorClass；probe_capacity / release_agent_slot 返回结构化结果与证据；
- 错误形态：未知模式值 → 拒绝并回退 eco + 指引；额度信息缺失 → 按最坏情况
  估计并标注「保守估计」；确定性参数错误 → retryable=False，禁止重试；
  可恢复错误 → 遵守 Retry-After 与有限退避；本地调度错误 → 先回收槽位
  与核对参数（P5/P10）；
- 安全约束：默认 eco；halt 不可被参数覆盖为静默继续；closeout 只能用于
  安全收尾；主 / 子分账、额度类型与供应商容量分列；三模式只调节并行度与
  调用频率，不降低安全边界（P11 优先）；跨模型审计不可用时须降级并披露，
  不得标「审计通过」（P7/P11）；
- P14 落点：并行派发前必须先过本模块闸门——声明模式、预算上限、读写边界、
  技术隔离方式与各代理白名单；故障按确定性 / 可恢复 / 本地调度分类后
  降并发，只接力未完成部分，不重复已完成工作；
- 证据纪律：配置声明值、实际生效值、证据来源与时间分别记录；区分官方 API
  与第三方网关、模型加载 / 普通 / 流式 / 工具 / 子代理调用的验证状态；
  具体供应商参数与故障证据保留在 case-012，不写入通用接口常量；
- 待实现 / 待验证：本模块仍为 planned，上述签名均为草案，探测、分账、
  分诊与槽位回收能力均未实现、未验收【待实现】【待验证】。

状态与代码来源：planned（V0.1 无实现）。
候选代码来源：候选，待调研：见 research/reference-projects-index.md。

### 4.6 evidence-pack —— 发布 / 交付证据打包

用途：把 L0~L3 各级验收证据（命令输出、测试汇总、报告、哈希清单）
收集为可核查的证据包。支撑 release-readiness 与 software-acceptance。

```python
class EvidenceItem:    # claim, level ∈ {L0,L1,L2,L3}, source_path, executed_at, verified: bool
class PackResult:      # pack_path, items: list[EvidenceItem], manifest_sha256
class PackVerifyResult:  # ok: bool, unverified: list[str], problems: list[str]

def collect(items: list[EvidenceItem]) -> "EvidencePack": ...
def build_pack(root: str, level: str, out_dir: str | None = None) -> PackResult:
    """按验收等级收集证据并打包（清单 + 原始输出 + 哈希）。"""
def verify_pack(pack_path: str) -> PackVerifyResult:
    """P7：逐条核对证据来源与执行时间；无法核实的条目列入 unverified。"""
```

参数说明：`level` 决定收集深度（L0 仅骨架输出；L3 含全部报告与哈希）。

不变量 / 约束：

- 每条证据必须带来源路径与时间戳；claim 与证据不符的条目拒绝入包（P7）；
- 打包只读源文件、写入 out_dir，不得修改被打包内容；
- 版本冻结后旧证据包只读，新证据进入新版本包（P8）。

映射原则：P7（未验证不得标通过）、P8（版本冻结）、P13（阶段报告即证据）。

V0.2 补充（输入输出 / 错误处理 / 安全约束）：
- 输入输出：collect 输入 EvidenceItem 列表（claim / level / source_path /
  executed_at / verified），build_pack 输出 PackResult（包路径 + 清单哈希），
  verify_pack 输出 PackVerifyResult（ok / unverified / problems）；
- 错误形态：来源文件缺失、哈希不符、claim 与证据不一致 → 拒绝该条入包并
  写入 problems，其余条目继续（不整体中断）；
- 安全约束：只读源文件、只写 out_dir；入包前脱敏；冻结后旧证据包只读（P8）；
- P13 落点：阶段报告（templates/phase-report-template.md）是证据包的固定
  组成部分——随阶段落盘的阶段报告直接进入对应版本证据包。

状态与代码来源：planned（V0.1 无实现）。
候选代码来源：候选，待调研：见 research/reference-projects-index.md。

### 4.7 handoff-context —— 交接上下文序列化与恢复

用途：把「已完成 / 进行中 / 待确认项 / 下一步 / 关键文件路径 / 恢复方法」
序列化为标准交接文件，并在新会话中恢复。支撑 project-handoff，
服务无人值守与中断场景（对应 templates/handoff-note-template.md）。

```python
class HandoffState:    # done: list, in_progress: list, pending_confirmations: list,
                       # next_steps: list, key_paths: list, recovery: list[str]
def serialize(state: HandoffState, out_path: str, fmt: str = "markdown") -> None:
    """把交接状态写成 handoff-note 模板结构的文件。"""
def load(path: str) -> HandoffState:
    """恢复交接状态；缺失字段按「待确认项」处理而非报错中断（P5）。"""
def merge(base: HandoffState, update: HandoffState) -> HandoffState:
    """多代理 / 多轮交接合并；冲突字段转入 pending_confirmations。"""
```

参数说明：`fmt` 目前规划 markdown 一种；`merge` 以 update 为准但保留冲突记录。

不变量 / 约束：

- pending_confirmations 不允许空占位——确无事项时必须显式写「无」；
- recovery 必须是可直接复制执行的命令或步骤（P5）；
- key_paths 一律绝对路径；
- 序列化文件写入项目内，恢复失败时给出具体原因与指引（P5）。

映射原则：P5（可执行的恢复方法）、P12（逐步落盘的技术底座）。

V0.2 补充（输入输出 / 错误处理 / 安全约束）：
- 输入输出：serialize 输入 HandoffState + out_path，输出 markdown 交接文件
  （与 templates/handoff-note-template.md 同构）；load 反向恢复；
  merge 合并多代理 / 多轮状态，冲突字段转入 pending_confirmations；
- 错误形态：字段缺失 → 按「待确认项」处理并继续，不报错中断；文件不可读 →
  输出重建步骤（从检查点模板逐段补齐）而非放弃（P5 / P12）；
- 安全约束：敏感信息只列变量名不列值；key_paths 一律绝对路径；
- P12 落点：每个独立步骤完成后调用 serialize 即完成一次「落盘检查点」，
  与 templates/checkpoint-template.md 配合使用。

状态与代码来源：planned（V0.1 无实现）。
候选代码来源：候选，待调研：见 research/reference-projects-index.md。

## 5. 已考虑但暂不纳入的候选模块

| 候选 | 暂不纳入的理由 |
|---|---|
| ui-automation-guard（GUI 自动化守卫） | V0.1 无 GUI 场景；等 local-app-lifecycle 出现真实 GUI 需求再立项 |
| cloud-sync（跨设备同步） | 引入账号与凭据管理，与 P3（数据隔离）、P11（不隐藏安全风险）冲突面大，收益低 |
| llm-provider-adapter（供应商适配层） | 供应商差异与 P6（模拟≠真实）边界复杂；先由 tool-registry 记录工具事实，推迟到有真实供应商接入需求时规划 |
| skill-runtime（Skill 执行引擎） | 属客户端职责，工具包只提供规范与验收，不越界接管执行 |

## 6. 模块与验收体系的关系

### 6.0 模块间依赖关系（V0.2 新增）

- **env-diagnose 是公共被依赖方**：process-guard、data-guard、tool-registry
  的失败报告经其 format_report 渲染为三段式（单向依赖）；
- **evidence-pack 只消费产物**：读取各模块产出的证据文件（报告、快照清单、
  测试汇总），不反向调用各模块；
- **token-budget 是编排层闸门**：多代理派发逻辑先过闸门（模式 / 预算上限 /
  安全收尾额度 / 无人值守预授权 / 主子分账 / 读写边界与技术隔离声明），
  再调用其他能力模块；确定性错误不重试、可恢复错误按预授权退避、已结束
  代理槽位回收后才可重新评估并发（见 §4.5，case-012/case-013）；
- **写入隔离不依赖提示词白名单**：优先独立工作目录、Git worktree、权限限制
  等技术隔离；不具备能力时由 Skill 如实披露「任务约束 + 操作记录」边界，
  白名单同时包含读边界与写边界。技术隔离与越权恢复纪律在 Skill 层落实，
  token-budget 只消费闸门所需声明，不实现文件系统权限（P11/P14）；
- **handoff-context 通过文件耦合**：只读写 markdown 交接 / 检查点文件；
- 依赖方向自上而下单向：Skill → token-budget（编排）→ 各能力模块 →
  env-diagnose；禁止循环依赖，新增依赖须先修订本文档（P8）。

### 6.1 与验收等级的关系

- 当前：modules/ 目录无实现，验收只覆盖骨架与文档（acceptance-spec 的 L0/L1）；
- V0.2+：每个模块实现后，按 acceptance-spec 走 L1（纯标准库单测）→
  L2（真实环境）→ L3（证据打包）；任何模块未走完流程不得标「已验收」（P1/P7）；
- 模块实现顺序建议：env-diagnose → data-guard → process-guard →
  tool-registry → handoff-context → evidence-pack → token-budget
  （先诊断与数据安全，再进程与工具，最后是聚合与预算）。

## 7. 变更管理与待确认项

- 变更管理（P8）：V0.2 增强已入版本；后续修改进入新版本规划文档。
- 建议记入 docs/pending-confirmations.md 的待确认事项：
  1. process-guard 的「强制终止」默认关闭是否复核（涉及 P4 边界）；
  2. token-budget 三模式的并行度上限具体数值（涉及 P9/P10/P14）；
  3. tool-registry 注册表文件的存放位置与命名（涉及跨客户端同步方式）；
  4. 模块实现顺序是否采纳第 6 节建议；
  5. research/reference-projects-index.md 调研结论是否改变候选代码来源清单。

## V0.41 内部使用限制

M01 检查临时视图，保留原件。M05 精确路径，M07 校验目标及两项账本写入，M03 固定时窗，M04 顺序与证据，M06 排他审计，M02 固定写入。执行顺序见 execution_entry.execute。拒绝返回 BLOCKED，意图落盘后异常返回 STOPPED_UNKNOWN，停止并独立核查。
