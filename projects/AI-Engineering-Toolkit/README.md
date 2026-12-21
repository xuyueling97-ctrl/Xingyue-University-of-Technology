# AI Engineering Toolkit · 有限公开版（AET V0.41）

[English](README_EN.md) · [版本记录](CHANGELOG.md) · [九份工程与交付模板](templates/README.md) · [能力索引](registry/capabilities.md)

星月理工大学内部工程基础设施的公开子集：7 个本地 Python 模块（M01—M07）、七项工程 Skills（集合 V0.4，内部 0.4.0，文档有限生效，`status: draft`）、九份工程与交付模板、能力索引与公开验证脚本。仅使用 Python 标准库（3.10+，本机实测 3.13.14）。

> **重要限制（不得写成已验证）**：AET V0.41 为 EFFECTIVE（J-CLOSE-01—06，2026-12-21，限校内按已验证能力使用），独立验收 **CONDITIONAL PASS**，专项 CLOSED_WITH_LIMITATIONS。FT14 **BLOCKED**（缺独立可信尾锚）；AT19 限定通过；candidate-run 仅供隔离测试、禁止生产写入；宿主强制隔离、真实并发竞争、在途强制停止及生产恢复 **UNVERIFIED**。Skills 真实客户端加载及运行 **UNVERIFIED**，生产运行 **NOT_AUTHORIZED**，frontmatter 保持 `draft`。历史 17 项承接义务、24 项历史审阅义务、32 项本轮意见、10 项审阅意见、29 项正向记录及 80 处【待实现】/87 处【待验证】均保留。本版不得宣称生产可用。

## 快速使用

在本目录（`projects/AI-Engineering-Toolkit`）运行：

```sh
python -B -m registry verify
python -B verification/verify_public.py
python -B -m modules environment --python-min 3.10
python -B -m modules preflight ../Engineering-Task-Templates/Taskbook-Templates/examples/t1-general.json --root ../Engineering-Task-Templates
python -B -m modules authorization <record.json> --anchor <anchor.json> --now <epoch>
```

任务书规范 V2.0 与八类模板 V2.0 统一维护于相邻的 [Engineering-Task-Templates](../Engineering-Task-Templates/README.zh-CN.md)（单一公开源）。

## 目录

| 路径 | 内容 |
|---|---|
| `modules/` | M01 preflight、M02 call_guard、M03 budget、M04 lifecycle、M05 environment、M06 audit、M07 authorization（只读核验）；CLI `python -B -m modules` |
| `skills/` | 七项 Skill（V0.4/0.4.0，`status: draft`，六必备章节，`skill-index.json` 已按 V0.4 重建） |
| `templates/` | 九份工程与交付模板（0.3.2 版） |
| `docs/` | 工程原则 V0.41、验收规范 V0.41、Skill 编写规范（继承）及公开说明 |
| `registry/` | 公开子集能力索引（19 条：7 模块 + 7 Skills + 3 规范 + 1 模板集 + 1 索引）与查询/校验 CLI |
| `verification/` | `verify_public.py` 公开验证脚本（只读，不写文件） |
| `case-studies/` | 历史案例要点（公开摘要） |

## 许可（新旧区分）

- **本次新增/更新的 V0.41 文件**：可执行代码与 Skills 采用 **PolyForm Noncommercial 1.0.0**（[LICENSE](LICENSE)）；文档、模板与说明采用 **CC BY-NC 4.0**（[LICENSE-CC-BY-NC-4.0.md](LICENSE-CC-BY-NC-4.0.md)）。个人非商业使用免费，商业使用须另行授权。这是 source-available 许可，不是严格意义上的开源软件许可。
- **历史已公开版本（V0.2.3 公开快照）**：原 MIT 与 CC BY 4.0 授权继续有效、不追溯撤销，分别见 [LICENSE-MIT-historical](LICENSE-MIT-historical) 与 [LICENSE-CC-BY-4.0](LICENSE-CC-BY-4.0)。既有许可仅覆盖其原发布版本。
- 引用的外部资料不重新授权；学校品牌及视觉资产适用 [assets/RIGHTS.md](../../assets/RIGHTS.md)。
