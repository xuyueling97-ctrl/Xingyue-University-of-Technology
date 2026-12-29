# 星月理工大学 · Xingyue University of Technology（XUT）
简体中文 | [English](README_EN.md)
<img src="assets/crest/校徽-V1.1.png" alt="星月理工大学正式校徽 V1.1" width="180">

> **星月理工大学为虚构高校娱乐企划，AI 工程研究为实际探索。**
>
> 企划没有现实高校资质，不开展真实招生、收费、学籍管理或学历授予。请勿提交报名资料或付款。虚构教师名称不代表相关厂商参与、授权或背书。

成立于 **2026年12月4日**。校训是 **求真、务实、规范、少抽卡。**

> **公开展示范围**：本仓库集中公开学校现行核心工程工具、公共规范、科研体系（研究规划）及学校形象资产。2026-12-21 增量更新（任务 XUT-PUB-V1-01，授权 J-PUB-V1-01）。各对象版本、效力与限制以本页及对应文件为准；历史版本保留在 Git 提交历史中，不另设旧版本目录。
## 公开资源快速入口

星月理工大学欢迎个人、开发者、研究者及 AI Agent 使用公开工程成果、开展独立研究并提供实际使用反馈。

### AI Agent 使用指南

如果您正在使用 AI 辅助工程，可以直接将本仓库的 AI 使用指南提供给 AI，或让具备仓库访问能力的 AI 自行读取。

- [AI Agent 使用指南（简体中文）](AGENTS.zh-CN.md)
- [AI Agent Usage Guide（English）](AGENTS.md)

无须加载整个仓库，也无须采用本校内部行政管理体系。根据实际任务选择所需资源即可。

### 工程工具与规范

| 公开成果 | 主要用途 |
|---|---|
| [工程任务书规范及模板 V2.1](projects/Engineering-Task-Templates/README.zh-CN.md) | 编制结构化工程任务书，明确任务目标、授权、预算及验收要求 |
| [AI Engineering Toolkit V0.43](projects/AI-Engineering-Toolkit/) | 提供任务预检、授权核验（含审批文本/HMAC 绑定）、不可信内容注入检测、单一受控执行入口、预算控制、生命周期管理及证据核验能力 |
| [七项工程 Skills](projects/AI-Engineering-Toolkit/skills/) | 为 AI 提供专项工程工作流程指导，现已正式开放受控试用 |
| [AI Prompt Manager](projects/AI-Prompt-Manager/) | 提示词资产管理 |
| [公共规范与工程标准](norms/) | 查阅科研、文档、工程治理及生命周期管理规范 |

上述资源可以按需独立使用或组合使用，不要求全部采用。

### AET 安全评估入口 · Security evaluation entry

Call Guard（M02）: [modules/call_guard.py](projects/AI-Engineering-Toolkit/modules/call_guard.py). See the [English project overview](projects/AI-Engineering-Toolkit/README_EN.md) for scope and limitations. This is a cooperative in-process policy guard, not an OS sandbox.

### AET 验证与复现

AET V0.43 已公开单元测试、验证脚本、示例及相关工程案例。

在 AET 项目目录下，可使用 Python 3.10 及以上版本执行：

```bash
python -B verification/check_toolkit.py
python -B -m unittest discover -s tests -v
python -B verification/l2_real_entry.py
```

AET V0.43 公开发行版验证记录（Windows，Python 3.13.12；公开载荷含独立合成夹具补正）：

| 验证项目 | 结果 |
|---|---|
| L0 静态一致性检查 | 13/13 通过 |
| L1 单元测试 | 145 项运行，OK（skipped=1） |
| L2 真实入口验证 | 23/23 通过 |
| 能力索引与公开入口自检 | 25 项能力，0 项失败；`verify_public.py` ok=true |

以上结果仅适用于对应验证范围及环境，不代表全部技术能力已经实现或通过生产环境验证。

AET V0.43（0.4.3）与工程任务书体系 V2.1、七项 Skills 0.4.1 现已正式公开发行；独立验收结论仍为 CONDITIONAL PASS（有条件通过），执行方不自称独立验收通过。Skills 原生加载及真实客户端运行仍 UNVERIFIED，生产使用仍 NOT_AUTHORIZED。

入门与入口：[快速开始](projects/AI-Engineering-Toolkit/examples/quickstart.md) · [安装与示例](projects/AI-Engineering-Toolkit/examples/README.md) · [任务书独立入口（T1 简版）](projects/Engineering-Task-Templates/Taskbook-Templates/00-t1-light.md) · [Skills 使用说明](projects/AI-Engineering-Toolkit/skills/README.md) · [实验成果展示（非稳定版预览）](experiments/XUT-EXP-SKILL-001-PREVIEW/README.md) · [许可与权利](RIGHTS.md)

详细能力边界及已知限制请参阅 [AET 项目说明](projects/AI-Engineering-Toolkit/README.md)。

### 开放研究邀请

本校已公开六个研究方向下的十六项科研课题大纲（RT-001—RT-016）。

欢迎个人、团队及 AI Agent 自由选择任意课题开展独立研究，包括实验、复现、反证、方法改进及跨课题探索。

- [开放研究邀请（简体中文）](research/RESEARCH-INVITATION.zh-CN.md)
- [Open Research Invitation（English）](research/RESEARCH-INVITATION.md)
- [全部科研课题大纲](research/outlines/)

现有科研大纲属于研究规划，而非已经完成的科学研究成果。

### 使用许可与反馈

不同公开资产适用不同许可，具体请参阅 [权利及许可说明](RIGHTS.md) 和各项目对应的许可文件。

欢迎通过 Issues 或 Pull Requests 分享实际使用经验、可复现缺陷、独立评价及研究成果。

**允许不完美，但不允许不诚实；允许存在缺陷，但不允许隐瞒缺陷。**
## 学校管理人员

| 校长 · 许月绫 | 副校长 · 许星铃 |
| --- | --- |
| <img src="assets/president/许月绫-V1.0.png" alt="许月绫正式头像 V1.0" width="180"> | <img src="assets/vice-president/许星铃-V1.0.png" alt="许星铃正式头像 V1.0" width="180"> |
| 创校校长。角色主题为「月夜旅者」。 | 角色主题为「星光旅者」。[查看任命书](publications/appointments/副校长许星铃任命书.md)。 |

## 校园宣传海报

<img src="assets/campus/双角色校园宣传海报-V1.0.png" alt="星月理工大学双角色校园宣传海报 V1.0" width="620">

## 招生简章

- [2027 年招生简章 V1.0](admissions/2027/招生简章.md)
- [B2 原始生成提示词与使用许可](admissions/2027/prompts/README.md)

提示词工程是企划设定中的本科专业，课程围绕需求拆解、结构化输出、上下文管理、提示词评测、多模态设计及人机协同展开。「少抽卡方法论」是设定中的必修课。

## 公共规范 · Norms

现行五份公共规范公开版位于 [norms/](norms/README.md)，均于 2026-12-21 生效（EFFECTIVE）：

| 规范 | 版本 | 状态与说明 |
|---|---|---|
| [工程资产治理及版本标准](norms/工程资产治理及版本标准.md) | V0.4 | EFFECTIVE（J-GOV-01—04） |
| [公共研究规范](norms/公共研究规范.md) | V0.4 | EFFECTIVE（J-DOC-01—05；原始裁决证据限制保留 PARTIAL/UNKNOWN） |
| [公共文档规范](norms/公共文档规范.md) | V1.0 | EFFECTIVE（J-DOC-01—05） |
| [AI工程任务全生命周期管理规范](norms/AI工程任务全生命周期管理规范.md) | V1.0 | EFFECTIVE（J-LC-01—05） |
| [统一架构与综合台账管理规范](norms/统一架构与综合台账管理规范.md) | V1.0 | EFFECTIVE（J-UAL-RV-01—07；独立验收 CONDITIONAL PASS） |

公开版已清除内部路径、台账位置与内部归档索引，技术规则与证据限制未改变。公共接口 V0.4 因生效依据待核对，本次不公开；科研储备内部台账不公开。

## 科研课题 · Research programme

[查看科研课题总纲（科研体系 V0.4）](research/科研课题总纲.md) · [十六项研究大纲](research/outlines/)

现行版本为科研体系 **V0.4（FIX-01 补正版）**，2026-12-21 生效（EFFECTIVE，独立验收 CONDITIONAL PASS，CLOSED_WITH_LIMITATIONS）。十六项课题保持原有身份；**大纲为研究规划，不代表研究已完成**：行政立项 4/16（RT-003、RT-011、RT-014、RT-015），实际研究启动 0/16，研究执行 **NOT_AUTHORIZED**。历史 O、U、N 系列义务与证据限制全部保留（外部文献全文核验为 0）。大纲 CC BY-NC 4.0 许可见 [research/outlines/RIGHTS.md](research/outlines/RIGHTS.md)。

## 工程与实验 · Projects and experiments

| 公开成果 | 入口 | 版本 | 适用范围与许可 |
|---|---|---|---|
| 工程任务书规范与模板 | [中文](projects/Engineering-Task-Templates/README.zh-CN.md) · [English](projects/Engineering-Task-Templates/README.md) | V2.1 | CC BY-NC 4.0（商业使用另行授权） |
| AI Engineering Toolkit 有限公开版 | [中文](projects/AI-Engineering-Toolkit/README.md) · [English](projects/AI-Engineering-Toolkit/README_EN.md) | V0.43（0.4.3） | 代码/Skills：PolyForm Noncommercial 1.0.0；文档/模板：CC BY-NC 4.0 |
| AI Prompt Manager | [中文](projects/AI-Prompt-Manager/README.zh-CN.md) · [English](projects/AI-Prompt-Manager/README.md) | 0.1.0 | MIT（历史既有许可，继续有效） |
| 四鱼同考 · 提示词对比 001 | [中文](experiments/Prompt-Comparison-001/README.md) | 001 | [专项说明](experiments/Prompt-Comparison-001/RIGHTS.md)（不另授开放许可） |

[工程快照与版本来源](projects/README.md)。AI Toolchain Manager 处于暂停状态，不纳入本次公开发布。

### AI Engineering Toolkit · 有限公开版

[中文指南](projects/AI-Engineering-Toolkit/README.md) · [English](projects/AI-Engineering-Toolkit/README_EN.md) · [七项流程索引](projects/AI-Engineering-Toolkit/skills/skill-index.json) · [能力索引](projects/AI-Engineering-Toolkit/registry/capabilities.md)

含 9 个标准库 Python 模块（M01—M09；M08 `injection_guard` 启发式注入检测、M09 `enforced_entry` 单一受控执行入口、M07 审批文本/HMAC 绑定与严格模式）、七项工程 Skills（集合 V0.4.1，内部 0.4.1，`status: released`，文档 RELEASED / 试用授权 `AUTHORIZED_FOR_TRIAL`）、九份工程与交付模板、能力索引（25 条目）及公开验证脚本（含 `verification/checkpoint_hash.py` 安全补正版）。任务书规范与模板统一维护于相邻的 Engineering-Task-Templates。

**重要限制（请勿写成已验证）**：AET V0.43（0.4.3）EFFECTIVE（CONDITIONAL PASS，2026-12-23；前版 V0.42 已归档，任务书体系 V2.1、Skills 0.4.1）。FT14 **BLOCKED**；**M09 非 OS 级强制隔离（S2+，非沙箱）**；**M08 为启发式检测，不保证覆盖全部不可信输入**；M07 兼容模式保留继承限制、严格模式依赖可信宿主；candidate-run 仅限隔离测试、禁止生产写入；宿主强制隔离、真实并发竞争、在途强制停止、生产恢复 **UNVERIFIED**；自动版本恢复能力存在已知缺陷。Skills 已正式公开发行（文档 RELEASED，试用授权 AUTHORIZED_FOR_TRIAL），但原生加载、自动触发与真实客户端运行 **UNVERIFIED**，工程效能提升 **尚未验证**，生产使用 **NOT_AUTHORIZED**；跨模型适用性 **UNKNOWN**；公开版 L0/L1/L2 与 `verify_public.py` 均退出码 0；CRV-01/02 独立合成夹具补正见 [公开夹具说明](projects/AI-Engineering-Toolkit/tests/PUBLIC_FIXTURE_NOTE.md)，历史失败原始记录保留在校内证据中；历史 17+24+32 项及 10 项审阅意见/29 项正向记录、80 处【待实现】、87 处【待验证】均保留。本版代码为 source-available（非严格开源），不得宣称生产可用或全面安全认证。

## 独立研究 · Independent research

[AI Prompt Manager 独立研究](https://github.com/xuyueling97-ctrl/AI-Prompt-Manager-Research) 单独维护。

[001-enadorry](https://github.com/xuyueling97-ctrl/AI-Prompt-Manager-Research/blob/main/cases/001-enadorry/README.md) 在固定的 Qwen Image 2.1 Turbo 文生图流程中比较原文、精简和重构提示词的生成效果。原始角色插画提示词作者为 enadorry。研究资料按原作者许可公开，商业使用及第三方再授权须另获许可。

[中文报告](https://github.com/xuyueling97-ctrl/AI-Prompt-Manager-Research/blob/main/cases/001-enadorry/reports/report-zh.pdf) · [日本語レポート](https://github.com/xuyueling97-ctrl/AI-Prompt-Manager-Research/blob/main/cases/001-enadorry/reports/report-ja.pdf) · [署名与授权](https://github.com/xuyueling97-ctrl/AI-Prompt-Manager-Research/blob/main/cases/001-enadorry/CREDITS.md) · [SHA-256](https://github.com/xuyueling97-ctrl/AI-Prompt-Manager-Research/blob/main/cases/001-enadorry/manifest.sha256)

## 资料使用与联系

- [分类使用权限](RIGHTS.md) · [公开成果索引](publications/README.md) · [公开素材索引](assets/README.md)
- 许可原则：个人非商业使用免费；商业使用须事先取得权利人另行授权。学校名称、校徽、角色形象及官方视觉资产仅授权浏览与分享官方页面链接，不纳入软件或文档开放许可。
- 新旧版本许可分别适用：历史已合法授予的 MIT、CC BY 4.0 及其他既有许可继续有效，不追溯撤销；新版内容适用各目录声明的新许可。第三方资料按原作者许可执行，不统一重新授权。

通过仓库 [Issues](https://github.com/xuyueling97-ctrl/Xingyue-University-of-Technology/issues) 联系项目负责人，可提交更正建议或申请使用授权。

### 外部跨平台复现（报告记录）

2026-12-22 千问 AI 外部独立调查报告记载：Linux / Python 3.13.14，L0 13/13 通过；L1 共130项，126项通过、4项跳过（报告无失败）；L2 22/22 通过。跳过数量可能因平台而异。此为外部报告证据，非官方 CI 结果，原始运行日志未独立回读，不代表生产能力已验证。
