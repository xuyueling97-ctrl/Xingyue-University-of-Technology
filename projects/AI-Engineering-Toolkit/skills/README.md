# skills/ — 工程 Skills（集合 V0.4.1 候选 · 文档状态 RELEASED（V0.4.0 生效基线） · 试用授权 AUTHORIZED_FOR_TRIAL · 运行验证 UNVERIFIED）

## 用途

把反复出现的工程场景沉淀为「适用范围 → 触发条件 → 执行流程 → 安全边界 → 验收标准」的标准化工作流，供各 AI 编程客户端按需加载。

## 组织规范

- **一个 Skill 一个目录**：`skills/<slug>/SKILL.md`，slug 使用小写连字符；
- `SKILL.md` 必须包含六个必备章节（标题逐字一致，供 L0 自检）：`## 适用范围`、`## 触发条件`、`## 执行流程`、`## 安全边界`、`## 验收标准`、`## 参考资料`；
- frontmatter 必填 `name`（与目录名一致）、`description`、`version`、`status`；
- 编写规范见 [../docs/skill-authoring-spec.md](../docs/skill-authoring-spec.md)（继承自 V0.2.3，模板见 [../templates/skill-template/SKILL.md](../templates/skill-template/SKILL.md)）；
- 每项 Skill 在能力索引中有对应条目 `SKILL-01`…`SKILL-07`，可用 `python -B -m registry show SKILL-01` 查看。

## 当前内容

七项 Skill 在候选副本中为 `version: 0.4.1`（现行 V0.42 仍为 `0.4.0`）、`status: released`、`trial_authorization: AUTHORIZED_FOR_TRIAL`，已按 XUT-AET-SKILL-01 与 XUT-AET-SKILL-01-CLOSE-01 完成 V0.4 更新及 T01—T06 有限补正；2026-12-22 经 J-AET-SKILL-TRIAL-01 由草案阶段转入正式开放试用。每项保留六节正文、V0.4 执行契约与工具索引及变更记录；正文中历史继承的 `【待实现】`／`【待验证】` 标记原样保留，不表示已实现或已通过真实运行验证。

| slug | 名称 | 关联索引 | 版本 | 文档/运行状态 |
|---|---|---|---|---|
| [external-tool-discovery](./external-tool-discovery/SKILL.md) | 外部工具发现与环境诊断 | SKILL-01 | 0.4.0 → 0.4.1 候选 | 文档 RELEASED；试用 AUTHORIZED_FOR_TRIAL；运行 UNVERIFIED；生产 NOT_AUTHORIZED |
| [local-app-lifecycle](./local-app-lifecycle/SKILL.md) | 应用启动、停止、单实例和进程管理 | SKILL-02 | 0.4.0 → 0.4.1 候选 | 文档 RELEASED；试用 AUTHORIZED_FOR_TRIAL；运行 UNVERIFIED；生产 NOT_AUTHORIZED |
| [multi-agent-development](./multi-agent-development/SKILL.md) | 多代理协作与算力预算 | SKILL-03 | 0.4.0 → 0.4.1 候选 | 文档 RELEASED；试用 AUTHORIZED_FOR_TRIAL；运行 UNVERIFIED；生产 NOT_AUTHORIZED |
| [project-handoff](./project-handoff/SKILL.md) | 上下文恢复与项目交接 | SKILL-04 | 0.4.0 → 0.4.1 候选 | 文档 RELEASED；试用 AUTHORIZED_FOR_TRIAL；运行 UNVERIFIED；生产 NOT_AUTHORIZED |
| [release-readiness](./release-readiness/SKILL.md) | 版本冻结、发布检查及交付证据 | SKILL-05 | 0.4.0 → 0.4.1 候选 | 文档 RELEASED；试用 AUTHORIZED_FOR_TRIAL；运行 UNVERIFIED；生产 NOT_AUTHORIZED |
| [safe-data-management](./safe-data-management/SKILL.md) | 数据安全、备份恢复及测试隔离 | SKILL-06 | 0.4.0 → 0.4.1 候选 | 文档 RELEASED；试用 AUTHORIZED_FOR_TRIAL；运行 UNVERIFIED；生产 NOT_AUTHORIZED |
| [software-acceptance](./software-acceptance/SKILL.md) | 软件质量与真实环境验收 | SKILL-07 | 0.4.0 → 0.4.1 候选 | 文档 RELEASED；试用 AUTHORIZED_FOR_TRIAL；运行 UNVERIFIED；生产 NOT_AUTHORIZED |

## 效力与状态分层

| 维度 | 登记值 |
|---|---|
| Skill 集合版本 | **V0.4** |
| Skill 内部版本 | **0.4.0**（现行生效）→ **0.4.1**（V0.43 授权建设候选，未生效） |
| 文档状态 | **RELEASED**（2026-12-22，J-AET-SKILL-TRIAL-01；取代原草案阶段） |
| 试用授权 | **AUTHORIZED_FOR_TRIAL**（允许在日常工程任务中按需加载与受控试用） |
| 文档集合效力 | **EFFECTIVE**（2026-12-21 有限生效；历史状态保留） |
| 独立验收 | **CONDITIONAL PASS** |
| 行政裁决 | **APPROVED**（J-SKILL-RV-01—06；试用调整依据 J-AET-SKILL-TRIAL-01） |
| 真实客户端加载与运行 | **UNVERIFIED**（保留实际验证状态，未因试用调整而改变） |
| 生产使用 | **NOT_AUTHORIZED**（保持原有授权限制，不得宣称已验证） |

文档状态 RELEASED / 试用授权 AUTHORIZED_FOR_TRIAL 不等于真实客户端加载或运行能力通过验收，也不代表全部功能已实现或生产环境使用获得授权。历史验收保留（10 项独立审阅意见、29 项正向记录、施工方 N2-01—04、N1-01、U-01—07）；独立验收 `CONDITIONAL PASS` 已承接原 `PENDING`，不删除原历史记录。

### 试用使用说明（2026-12-22 · J-AET-SKILL-TRIAL-01）

- 今后的实际工程任务中，执行代理可根据任务性质主动选择相关 Skill 按需加载并受控试用；调用时须遵守各 Skill 的适用范围、触发条件、安全边界与任务授权。
- 实际使用中发现的问题应记录（Skill 名、任务/环境、现象、证据位置、影响与建议），并如实区分【待实现】【待验证】与已验证能力。
- 本次状态调整不代表真实客户端加载验证通过、不代表全部功能已实现、不代表生产环境使用获得授权；运行验证仍 UNVERIFIED，生产使用仍 NOT_AUTHORIZED。

## 扩展说明

- **新增 Skill**：复制 `templates/skill-template/SKILL.md` → 按规范填写 → `status` 保持 `draft` → 通过 `python -B verification/check_toolkit.py` 并登记到 `registry/capabilities.json`；
- **状态路径**：新建 Skill 默认 `draft`；当前七项经 J-AET-SKILL-TRIAL-01 为 `released` / `AUTHORIZED_FOR_TRIAL`（正式开放试用）；`validated` / `production` 仍需完整验收与另行授权，本轮不自动晋升，也不代表真实客户端运行已验证；
- **权威维护与同步发布入口（J-V043-RV-01—08 / RC-F02 / F06-02）**：校内 AET 为唯一权威维护源；独立公开任务书项目为同步发布入口。本轮仅在校内授权目录生成可审阅公开同步候选（`public_sync/public_entry_candidate/`），**未直接修改或推送公开仓库**；公开授权状态以同步清单与校长后续授权为准，不再沿用「永久未获公开发布授权」的过时绝对表述。本目录不修改学校 `06_公共规范与模板/`。

### 文件方式使用与原生加载边界（F06-03 / RC-F07）

- **文件方式（已知可用）**：在任意支持本地文件阅读的客户端中，按 `skills/<slug>/SKILL.md` 路径读取并遵循六节流程；无需安装依赖或联网。
- **原生 Skill 加载（UNVERIFIED）**：支持原生 Skill 机制的客户端可按其客户端文档将 `skills/<slug>/SKILL.md` 加载为工作流说明；具体客户端机制与加载结果未在本轮实测，标记 **UNVERIFIED**，不虚构客户端实测。
- 两者均属文档/流程层能力；真实客户端加载与运行 **UNVERIFIED**、生产使用 **NOT_AUTHORIZED**、FT14 **BLOCKED**、M09 非 OS 沙箱、M08 启发式能力等既有限制如实继承（RC-F07）。
