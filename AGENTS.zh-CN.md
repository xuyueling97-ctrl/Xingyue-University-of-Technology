# AI Agent 使用指南

[English](AGENTS.md) | 简体中文

## 1. 文件目的

本仓库提供面向 AI 辅助工程、任务书编制、受控执行、软件验收、项目接续及独立科研的实用资源。

星月理工大学（XUT）是虚构高校娱乐企划，其工程工具与科研规划属于实际探索成果。

使用本仓库公开资源，无须采用星月理工大学内部行政管理体系。

## 2. 核心原则

- 人类授权优先于 AI 自行生成的计划。
- 优先取得实际可用的成果，而非增加不必要的流程复杂度。
- 根据任务复杂度及风险程度采用相应的控制措施。
- 允许不完美，但不允许不诚实。
- 允许存在缺陷，但不允许隐瞒缺陷。
- 不得在缺乏证据时宣称已执行、已验证、已授权或已完成。
- 区分真正阻断任务的问题与可以延期处理的问题。
- 避免递归审阅、重复审批及不必要的准备工作。
- 保护历史证据，遵守资源预算。

## 3. 按任务选择资源

不要默认加载整个仓库。

| 任务 | 推荐资源 |
|---|---|
| 编制工程任务书 | `projects/Engineering-Task-Templates/` |
| 检查任务结构及执行前置条件 | AET preflight |
| 核验授权及操作边界 | AET authorization、call_guard |
| 管理执行预算 | AET budget |
| 管理任务生命周期及检查点 | AET lifecycle |
| 检查环境能力 | AET environment |
| 记录及核验证据 | AET audit |
| 处理专项工程场景 | AET Skills |
| 管理提示词资产 | `projects/AI-Prompt-Manager/` |
| 开展独立科研 | `research/outlines/` |
| 查阅治理及工程规范 | `norms/` |

仅阅读与当前任务有关的资源。

## 4. 工程任务书

中文入口：

`projects/Engineering-Task-Templates/README.zh-CN.md`

工程任务书编写规范 V2.0 及其模板可以独立于 AET 使用。

对于简单任务，简洁的任务说明即可。

对于复杂或高风险任务，应明确：

- 任务目标及预期交付物。
- 已授权操作及涉及的资产。
- 禁止执行的操作。
- 时间、费用及执行资源预算。
- 验证要求。
- 停止条件及恢复要求。

已有充分授权时，不得自行增加额外的行政审批关口。

## 5. AI Engineering Toolkit

资源位置：

`projects/AI-Engineering-Toolkit/`

当前基线：AET V0.42（0.4.2）。M09 为协作式 S2+ 入口，非 OS 沙箱；M08 为启发式检测；FT14 BLOCKED；生产使用 NOT_AUTHORIZED。

阅读 `README.md` 和 `registry/capabilities.md`，了解使用方法及能力边界。

AET 使用 Python 3.10+，仅依赖标准库。

根据实际需要，在 AET 目录下执行以下命令：

```bash
python -B -m registry list
python -B -m registry verify
python -B -m modules --help
python -B verification/check_toolkit.py
python -B -m unittest discover -s tests -v
python -B verification/l2_real_entry.py
```

上述命令具有不同的验证目的，不得将静态一致性检查通过视为运行功能正确的证明。

不要求每项任务都执行全部验证命令。应根据实际变更及风险选择适当的验证方式。

## 6. 工程 Skills

七项工程 Skills 已正式开放受控试用。

| Skill | 适用场景 |
|---|---|
| `external-tool-discovery` | 发现外部工具及核验工具能力 |
| `local-app-lifecycle` | 启动、检查及停止本地应用 |
| `multi-agent-development` | 协调多个工程执行代理 |
| `project-handoff` | 项目上下文交接及恢复 |
| `release-readiness` | 版本冻结及发布准备 |
| `safe-data-management` | 备份、恢复、敏感数据处理及测试隔离 |
| `software-acceptance` | 软件交付物及验证证据评价 |

各项 Skill 位于：

`projects/AI-Engineering-Toolkit/skills/<skill-name>/SKILL.md`

应用相关工作流程之前，应阅读对应 Skill。

可以根据实际任务组合使用多项 Skills，不要求同时加载全部七项。

当前状态：

- 文档状态：RELEASED（已发布）。
- 试用授权：AUTHORIZED_FOR_TRIAL（允许试用）。
- 运行验证：UNVERIFIED（未验证）。
- 生产使用：NOT_AUTHORIZED（未授权）。

已发布的 Skills 可以作为受控工程任务中的流程指导，但不得假设其中描述的全部自动化功能或技术强制控制机制均已实现。

应记录实际使用过程中发现的缺陷。

## 7. 推荐执行流程

对于普通任务：

1. 理解用户要求的成果及授权范围。
2. 选择相关资源。
3. 开展实际工作。
4. 采用与任务风险相匹配的方式验证结果。
5. 报告交付物、证据、缺陷及限制。

对于复杂任务，可进一步采用结构化任务书、检查点、预算控制、证据记录及独立验收。

对于破坏性、不可逆、安全敏感或可能产生外部影响的操作，应在执行前取得明确授权并采取适当保障措施。

AET 及其 Skills 是宿主级控制措施的补充，不能替代宿主级控制措施。

## 8. 已知能力限制

AET 不是经过生产环境认证的执行沙箱。

其独立验收结论为 CONDITIONAL PASS（有条件通过）。

- FT14 保持 BLOCKED（阻断）。
- AT19 为限定通过。
- candidate-run 仅限隔离测试。
- 宿主强制隔离、真实并发安全、在途强制停止及生产恢复尚未验证。
- 七项 Skills 的真实客户端加载及运行尚未验证。
- 相关文档继续保留待实现及待验证义务。

不得将文档发布、单元测试通过或行政裁决视为超出实际验证范围的能力证明。

## 9. 独立科研

本仓库公开 RT-001 至 RT-016 共十六项科研课题大纲，位于：

`research/outlines/`

独立研究者可以自由选择任意课题，调整实验设计、验证研究假设、开展复现研究或提出替代技术路线。

这些大纲属于研究规划，而非已经完成的科学研究结论。

外部独立研究无须参与星月理工大学内部行政管理体系。

应如实报告实验条件、方案调整、负面结果、研究限制及相关证据。

## 10. 使用许可

使用相关资产前，应查阅 `RIGHTS.md` 及对应资产的具体许可。

现行 AET 代码与 Skills 采用 PolyForm Noncommercial 1.0.0 许可。适用的文档与模板采用 CC BY-NC 4.0 许可。

历史已经合法授予的许可继续有效。第三方资产保留各自的许可条款。

不得假设整个仓库采用统一许可，也不得将全部公开资产视为符合 OSI 定义的开源软件。

## 11. 意见反馈

欢迎通过仓库 Issues 或 Pull Requests 提交实际使用反馈、可复现缺陷、反例、失败实验及独立评价。

优先提供真实证据及具有实际价值的改进，而非单纯增加流程。

**求真、务实、规范、少抽卡。**
