# AET V0.42 · 0.4.2 · EFFECTIVE（公开版）

> 公开版发布基线：AET V0.42（0.4.2）EFFECTIVE，J-AET-V042-CLOSE-01（2026-12-22）；前版 V0.41 已归档，历史基线 0.3.2。许可：PolyForm Noncommercial 1.0.0（个人允许，商业另授权；历史 MIT/CC BY 4.0 授权不追溯撤销）。
>
> **保留限制**：FT14 BLOCKED；M09 为 S2+ 非 OS 级强制隔离；M08 为启发式检测；M07 兼容模式继承限制、严格模式依赖可信宿主；Skills 运行 UNVERIFIED；生产 NOT_AUTHORIZED；跨模型 UNKNOWN；L1 继承 2 项错误、L2 继承 3 项失败；自动版本恢复能力存在已知缺陷；前序独立验收证据限制继续保留。正式发布不代表全面安全认证。

---

# AET V0.41 · 0.4.1 · EFFECTIVE

> （注：`历史版本/` 目录已统一归入 `99_归档中心/AI-Engineering-Toolkit/`；AET 内冻结 JSON 中的旧相对路径不改写，按映射解释）

| 登记项 | 裁决 |
|---|---|
| 行政批准 | APPROVED · 校长许月绫 · J-CLOSE-01—06 |
| 专项 | XUT-INFRA-P0-R2-AET-01-FIX-01 · CLOSED_WITH_LIMITATIONS |
| 独立验收综合结论 | CONDITIONAL PASS |
| 生效日期 | 2026-12-21（北京时间） |
| 前版 | V0.3.2 转历史基线。0.4.1rc1 为生效前冻结证据 |

本版限校内按已验证能力使用。FT14 保持 BLOCKED，缺少独立可信尾锚。未验证宿主强制隔离、真实并发路径竞争安全、在途强制停止和生产恢复。AT19 限定通过。candidate-run 仅供隔离测试，禁止生产写入。七项 Skills（集合 V0.4，0.4.0）文档有限生效（独立验收 CONDITIONAL PASS，行政裁决 APPROVED）；2026-12-22 经 J-AET-SKILL-TRIAL-01 调整文档状态为 RELEASED、试用授权 AUTHORIZED_FOR_TRIAL（正式开放试用），允许在日常工程任务中按需加载和受控试用；运行验证仍 UNVERIFIED、真实客户端加载及运行未验证，生产使用仍 NOT_AUTHORIZED，不得宣称生产可用。原始失败、17 项承接义务、24 项历史审阅义务及 32 项本轮意见均保留。本裁决不授权发布、推送或 UAL 施工。

原始交付、收口清单与冻结快照：校内过程档案（未随公开版发布）。

---

## 公开版补充说明（2026-12-22）

XUT-AET-PUB-SUP-01 补充公开完整测试、验证脚本、任务书规范/模板、文档、示例及脱敏案例；未变更版本、能力状态或任何限制。公开测试验证结果见仓库公开报告。

---

## 历史状态原文（不再作为现行指令）

# AET V0.41 候选 · 0.4.1rc1 · 禁止正式调用

XUT-INFRA-P0-R2-AET-01-FIX-01 经 J-FIX01-EXEC-01 限定自举，正式有效版仍为 V0.3.2。根目录含候选代码，禁止其他任务加载、发布、推送或自行生效。V0.4.0rc1 历史冻结结果保留于历史版本/AET_V0.4.zip 和原 D01—D08。候选仅供独立验收，行政 G2 待决。

本轮交付见校内档案（未随公开版发布）。外部尾锚和系统隔离须独立验证。既有可信控制副本只读，生产恢复须另行授权。

---

# V0.4.0 候选 · 禁止正式调用

XUT-INFRA-P0-R2-AET-01 单任务有限自举。原目录施工，其他任务不得加载候选。现行有效版仍为 V0.3.2。M01 BLOCKED，独立复验与校长 G2 前禁止生效、发布。控制副本只读。

---

# STATE — AET V0.3 当前状态

| 项 | 值 |
|---|---|
| 工程 | 星月理工大学 AI Engineering Toolkit（AET） |
| 版本 | 0.3.2 |
| 状态 | `EFFECTIVE`（学校现行工程工具基线） |
| 正式生效 | 2026-12-20 · 许月绫 · XUT-AET-V032-CLOSE-01 · J-FINAL-01—12 |
| 施工任务书 | XUT-AET-V03-R1-FIX-02（V1.0，已批准） |
| 施工授权 | XUT-AET-V03-R1-FIX-02 第十一条（EFFECTIVE，2026-12-20） |
| 当前阶段 | 总体验收 CONDITIONAL PASS，FIX-RV-T001—T004 正式解除。裁决及保留限制：校内档案（未随公开版发布） |
| 工程路径 | `[校内路径]` |
| 运行时 | Python 3.11.9（最低要求 3.10），仅标准库；新增付费 0 元 |
| 版本声明一致 | `modules.__version__` = STATE = README = 0.3.2 |

## 能力状态（如实登记）

| 组件 | 状态 | 说明 |
|---|---|---|
| M01 preflight、M02 call_guard、M03 budget、M04 lifecycle、M05 environment、M06 audit、M07 authorization | 已执行 L0/L1/L2，L1 有跳过项 | 见 `registry/capabilities.md` 与校内施工证据（未随公开版发布） |
| 工具及能力索引（23 条） | 已验证 | `python -B -m registry verify` 通过 |
| 7 项 Skills（V0.4.0，集合 V0.4） | 文档 RELEASED；试用授权 AUTHORIZED_FOR_TRIAL（2026-12-22） | **未做真实 AI 客户端加载验证（UNVERIFIED）；生产使用 NOT_AUTHORIZED** |
| 工程原则、验收规范、任务书规范及模板 | 随 V0.3.2 内部使用 | 仅适用于 AET，保留继承材料原状态 |
| L0 / L1 / L2 | 见校内施工证据与本次公开验证报告，跳过项不计通过 | L0 不代表功能；L2 为本机真实 CLI 子进程 |
| L3 多客户端真实 Agent | 未执行（UNVERIFIED） | 本轮非强制项 |
| 历史资产 | 只读保护，未修改 | 旧版 AET 基线清单为校内档案（未随公开版发布） |

## 暂缓 / 未纳入本轮

- WP01/REC04 迁移与运行时链继承、AET-MIN 六模块运行时整合（F25/F26）。
- 历史原件删除、GitHub 清理与发布、其他学校项目改动（均 NOT_AUTHORIZED）。
- 真实数据库备份恢复演练、L3 真实客户端测试。
- V1.1 任务书规范的 Word 版同步生成。
