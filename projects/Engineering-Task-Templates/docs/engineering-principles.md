# 工程原则（Engineering Principles）

| | |
|---|---|
| 文档版本 | 1.1.0 |
| 状态 | 正式采纳（V0.1 起对工具包全部工作生效；V0.2 新增 P12–P14，2026-11-30） |
| 适用范围 | 本工具包的全部 Skills、模块、模板、验收工具，以及使用本工具包开展的一切工程工作 |
| 地位 | 工程原则的**唯一事实源（single source of truth）**。其他文档只能引用本文件的编号与原文，不得另行定义冲突原则 |

## 使用规则

1. **引用格式**：以 `P1`～`P11` 编号引用，引用时不得改写原则原文的含义。
2. **冲突优先级**：当原则之间出现表面冲突时，按以下优先级裁决——
   - 安全类（P3、P4、P11）最高；
   - 真实性类（P1、P6、P7）次之；
   - 资源类（P9、P10）再次；
   - 流程类（P5、P8、P12、P13、P14）随后；
   - 范围类（P2）作为以上原则的具体化约束生效。
3. **变更纪律**：修改或新增原则视为破坏性变更，必须升级本文件版本号，并同步检查所有引用处（Skills、验收规范、模块设计）。
4. **采纳义务**：本工具包新增的任何 Skill、模块、模板，必须在文档中显式声明遵循本文件。

## 原则总表

### P1 自动化测试通过不等于真实环境验收通过

- **操作含义**：自动化测试（单测、静态检查、CI 全绿）只能作为验收的必要条件，永远不是充分条件。任何"验收通过"的结论必须附加真实环境证据；只有自动化证据时，结论最多写"自动化通过"，不得写"验收通过"。
- **主要落实位置**：`skills/software-acceptance/SKILL.md`；`docs/acceptance-spec.md`（L0→L3 门槛规则）。

### P2 必须测试用户实际使用的启动入口

- **操作含义**：验收必须覆盖用户真实使用的启动方式（双击 bat、桌面快捷方式、开机自启、命令行等），而不是只测代理自己方便的入口（如 `--no-browser`、前台调试模式）。启动入口清单要在验收报告中显式列出。
- **主要落实位置**：`skills/software-acceptance/SKILL.md`、`skills/local-app-lifecycle/SKILL.md`。

### P3 自动化测试不得污染正式数据库

- **操作含义**：测试与验收必须在隔离环境（临时目录、隔离实例、独立数据库副本）中进行；任何写入正式数据库/正式数据的路径都必须被技术手段（而非仅靠约定）阻断；无法隔离时必须先做备份并记录恢复步骤。
- **主要落实位置**：`skills/safe-data-management/SKILL.md`；`modules` 规划中的 data-guard。

### P4 停止程序前必须校验进程身份

- **操作含义**：按名称、标题模糊匹配就 taskkill 的做法一律禁止。停止动作前必须校验进程身份（可执行文件路径、启动参数、父进程、工作目录等多重特征，至少两项一致），校验失败时拒绝停止并输出身份证据。宁可漏杀，不可误杀。
- **主要落实位置**：`skills/local-app-lifecycle/SKILL.md`；`modules` 规划中的 process-guard。

### P5 异常报告必须提供具体原因及后续操作指引

- **操作含义**：所有工具、Skill、模块在失败时的输出必须包含三段：现象（发生了什么，含关键证据）、具体原因（定位到可操作的层次，如"端口被 PID 1234 占用"而非"启动失败"）、后续操作指引（用户下一步能做什么）。堆栈和原始日志作为附注，不作为报告主体。
- **主要落实位置**：全部 Skills 的异常处理、M05 本地环境与错误分类接口、`docs/acceptance-spec.md` 异常报告格式。

### P6 不得将模拟测试等同于真实供应商或真实设备测试

- **操作含义**：mock、stub、模拟器、回放数据得出的结果，必须明确标注为"模拟测试"；涉及真实供应商 API、真实设备、真实部署环境的结论，只能来自真实环境运行。报告模板中"测试环境"字段强制区分"模拟/真实"。
- **主要落实位置**：`skills/software-acceptance/SKILL.md`、`skills/external-tool-discovery/SKILL.md`。

### P7 未经验证的功能不得标记为通过

- **操作含义**：状态标注（draft/review/validated/production、测试通过/未通过）必须与实际验证证据一一对应；没有证据就保持未验证状态并如实标注。禁止为了进度、演示或交付压力而"顺手标绿"。
- **主要落实位置**：全部 Skills 的验收标准；`skills/release-readiness/SKILL.md`；`docs/skill-authoring-spec.md` 状态纪律。

### P8 版本冻结后，后续功能修改进入新版本

- **操作含义**：一旦版本声明冻结（freeze），该版本只允许修复阻断性缺陷（且需在变更记录中注明）；任何功能修改、重构、接口变更一律进入新版本分支/新版本号。冻结状态与对应证据由 release-readiness 维护。
- **主要落实位置**：`skills/release-readiness/SKILL.md`。

### P9 多代理协作提供节能、均衡、高吞吐三种模式，默认节能

- **操作含义**：任何多代理并行方案必须实现为三种可选择的模式——节能（最少并行、最低成本）、均衡（默认折中）、高吞吐（最大并行）；默认值永远是节能。模式选择要在执行记录中可见。
- **主要落实位置**：`skills/multi-agent-development/SKILL.md` 和 M03 本地预算与租约接口。真实平台额度采集与调度仍待接入。

### P10 不得假设用户拥有充足 Token 或无限免费额度

- **操作含义**：设计任何自动化流程时，必须把"预算耗尽/连接中断"当作正常路径而非异常路径：提供阶段性保存、接力说明、断点恢复；避免重复、无价值的重复劳动；大任务必须可拆分为可独立保存的小步骤。
- **主要落实位置**：`skills/multi-agent-development/SKILL.md`、`skills/project-handoff/SKILL.md`；`templates/handoff-note-template.md`。

### P11 免费功能不得故意隐藏严重安全风险

- **操作含义**：免费或开源部分若存在严重安全风险（数据丢失、进程误杀、凭据泄漏等），必须在文档显著位置如实披露，不得因商业考虑而沉默。付费功能不能建立在"免费版本明知有坑却不说"的基础上。
- **主要落实位置**：`skills/release-readiness/SKILL.md`；`docs/known-issues.md`（风险披露纪律）。

### P12 逐步落盘（V0.2 新增）

- **操作含义**：每完成一个独立工作步骤，立即把实际成果保存到磁盘；不得把大量未保存成果只留在模型上下文中。修改重要文件前保留必要的恢复依据（备份副本或可定位的原文摘录）。全程记录当前步骤、已完成事项、下一步及阻塞原因；主代理或子代理因供应商错误等原因中断后，新会话必须能够仅凭磁盘文件恢复工作。落盘不等于提交 Git，更不等于推送远程。
- **主要落实位置**：`skills/project-handoff/SKILL.md`、`skills/multi-agent-development/SKILL.md`；`templates/checkpoint-template.md`（每步落盘检查点）；`templates/handoff-note-template.md`（接力说明）。

### P13 阶段报告（V0.2 新增）

- **操作含义**：每个开发阶段结束后必须立即形成阶段报告，至少包含：阶段目标与实际完成内容；新增、修改的文件及其用途；测试命令与真实执行结果；未完成事项和已知问题；主代理与子代理分工；算力消耗（能够获取时）；下一阶段建议及接力入口。阶段报告不得等整个项目结束后才补写——报告随阶段进展逐步落盘更新（配合 P12）。
- **主要落实位置**：`templates/phase-report-template.md`（阶段报告模板）；`docs/phase-report-v0.1.md`、`docs/phase-report-v0.2.md`（实例）。

### P14 受控并行开发（V0.2 新增）

- **操作含义**：能够独立拆分的任务优先并行开发；每个子代理必须明确职责、读写权限、负责文件与交付要求；禁止多个代理无协调地修改同一文件（文件白名单制度）。主代理负责整合、冲突检查和最终回归。至少保留一个独立审计角色，条件允许时由不同模型承担。并发规模根据预算、供应商稳定性及任务复杂度决定，不盲目扩大；子代理失败时优先接力未完成部分，不重复已完成工作；小型任务允许串行执行，但应说明取舍。
- **主要落实位置**：`skills/multi-agent-development/SKILL.md`；`templates/multi-agent-assignment-template.md`（任务分工模板）、`templates/subagent-delivery-template.md`（子代理交付模板）；`docs/phase-report-v0.1.md` §2.2（文件白名单分工实例）。

### V0.2.2 实践补充（沿用 P1～P14）

- 执行前独立核对引用、授权和约束作用域。细分依赖，缺证据仅阻塞直接相关事项及其下游（P5、P7、P14）。
- 对重复调用先判断目标、参数和版本变化。按来源记录估算和实际用量，达到停止条件后优先保留检查点和证据。确定性错误须先纠正输入或配置（P5、P10、P12）。
- 基础审计保留原始来源与派生结论的关系。按统一单位报告采样口径和同期变动，导出材料另行脱敏回读（P6、P7、P11、P13）。

## 原则与产物的映射总览

| 原则 | 主要 Skill | 当前模块及规划边界 | 规范/模板 |
|---|---|---|---|
| P1 | software-acceptance | M06 证据登记与核对 | acceptance-spec |
| P2 | software-acceptance, local-app-lifecycle | M05 本机进程身份核对 | acceptance-report 模板 |
| P3 | safe-data-management | M01 输入边界、M06 证据脱敏；数据隔离守卫待实现 | acceptance-spec |
| P4 | local-app-lifecycle | M05 本机进程身份核对；主动停止待实现 | — |
| P5 | 全部（异常处理） | M01 预检、M02 调用防护、M05 错误分类 | acceptance-spec 异常格式 |
| P6 | software-acceptance, external-tool-discovery | M05 本机路径、编码与环境检查 | acceptance-report 模板（环境字段） |
| P7 | 全部（状态纪律） | M04 验收状态、M06 证据 | skill-authoring-spec |
| P8 | release-readiness | — | roadmap |
| P9 | multi-agent-development | M03 本地分账与预算 | — |
| P10 | multi-agent-development, project-handoff | M02 调用防护、M03 资源预算、M04 接力 | handoff-note 模板 |
| P11 | release-readiness | — | known-issues 披露纪律 |
| P12 | project-handoff, multi-agent-development | M03 收尾预留、M04 检查点 | checkpoint / handoff-note 模板 |
| P13 | 全部（阶段产出纪律） | M04 阶段记录、M06 证据；全量证据打包待实现 | phase-report 模板 |
| P14 | multi-agent-development | M01 依赖、M03 槽位；外部编排待接入 | multi-agent-assignment / subagent-delivery 模板 |
