# skills/ — 工程 Skills（集合 V0.4 · 文档有限生效；运行 UNVERIFIED）

## 用途

把反复出现的工程场景沉淀为「适用范围 → 触发条件 → 执行流程 → 安全边界 → 验收标准」的标准化工作流，供各 AI 编程客户端按需加载。

## 组织规范

- **一个 Skill 一个目录**：`skills/<slug>/SKILL.md`，slug 使用小写连字符；
- `SKILL.md` 必须包含六个必备章节（标题逐字一致，供 L0 自检）：`## 适用范围`、`## 触发条件`、`## 执行流程`、`## 安全边界`、`## 验收标准`、`## 参考资料`；
- frontmatter 必填 `name`（与目录名一致）、`description`、`version`、`status`；
- 编写规范见 [../docs/skill-authoring-spec.md](../docs/skill-authoring-spec.md)（继承自 V0.2.3，模板见 [../templates/skill-template/SKILL.md](../templates/skill-template/SKILL.md)）；
- 每项 Skill 在能力索引中有对应条目 `SKILL-01`…`SKILL-07`，可用 `python -B -m registry show SKILL-01` 查看。

## 当前内容

七项 Skill 均为 `version: 0.4.0`、`status: draft`（运行加载状态），已按 XUT-AET-SKILL-01 与 XUT-AET-SKILL-01-CLOSE-01 完成 V0.4 更新及 T01—T06 有限补正。每项保留六节正文、V0.4 执行契约与工具索引及变更记录；正文中历史继承的 `【待实现】`／`【待验证】` 标记原样保留，不表示已实现或已通过真实运行验证。

| slug | 名称 | 关联索引 | 版本 | 文档/运行状态 |
|---|---|---|---|---|
| external-tool-discovery | 外部工具发现与环境诊断 | SKILL-01 | 0.4.0 | 文档有限生效；status draft，运行 UNVERIFIED |
| local-app-lifecycle | 应用启动、停止、单实例和进程管理 | SKILL-02 | 0.4.0 | 文档有限生效；status draft，运行 UNVERIFIED |
| multi-agent-development | 多代理协作与算力预算 | SKILL-03 | 0.4.0 | 文档有限生效；status draft，运行 UNVERIFIED |
| project-handoff | 上下文恢复与项目交接 | SKILL-04 | 0.4.0 | 文档有限生效；status draft，运行 UNVERIFIED |
| release-readiness | 版本冻结、发布检查及交付证据 | SKILL-05 | 0.4.0 | 文档有限生效；status draft，运行 UNVERIFIED |
| safe-data-management | 数据安全、备份恢复及测试隔离 | SKILL-06 | 0.4.0 | 文档有限生效；status draft，运行 UNVERIFIED |
| software-acceptance | 软件质量与真实环境验收 | SKILL-07 | 0.4.0 | 文档有限生效；status draft，运行 UNVERIFIED |

## 效力与状态分层

| 维度 | 登记值 |
|---|---|
| Skill 集合版本 | **V0.4** |
| Skill 内部版本 | **0.4.0** |
| 文档集合效力 | **EFFECTIVE**（2026-12-21 有限生效） |
| 独立验收 | **CONDITIONAL PASS** |
| 行政裁决 | **APPROVED**（J-SKILL-RV-01—06） |
| 真实客户端加载与运行 | **UNVERIFIED** |
| 生产运行 | **NOT_AUTHORIZED**（不得宣称已验证） |

文档集合生效不等于自动化能力或生产运行通过验收；`status: draft` 仅表示运行加载状态尚未验收，不改为 `validated`。历史验收保留（10 项独立审阅意见、29 项正向记录、施工方 N2-01—04、N1-01、U-01—07）；独立验收 `CONDITIONAL PASS` 已承接原 `PENDING`，不删除原历史记录。

## 扩展说明

- **新增 Skill**：复制 `templates/skill-template/SKILL.md` → 按规范填写 → `status` 保持 `draft` → 通过 `python -B verification/check_toolkit.py` 并登记到 `registry/capabilities.json`；
- **晋升路径**：draft → review → validated → production，晋升条件见 [验收规范](../docs/acceptance-spec.md)；本轮不自动晋升任何 Skill，也不代表真实客户端运行已验证；
- 本目录不修改学校 `06_公共规范与模板/`；全部条目仍为工程内资产，未获公开发布授权。
