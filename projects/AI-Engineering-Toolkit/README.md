# AI Engineering Toolkit · 有限公开版

[English](README_EN.md) · [版本记录](CHANGELOG.md) · [九份工程与交付模板](templates/README.md)

用七份工程流程说明和六个本地 Python 模块，练习如何限定权限、记录证据和交接未完成任务。**Skill V0.2.1 均为草案，未经验收，禁止生产使用。** 这里公开的是 V0.2.3 工作区中的部分资产。完整工具包未取得最终验收，公开不改变历史结论。

## 从一个交接任务开始

保留本仓库 projects 下本目录与 [Engineering-Task-Templates](../Engineering-Task-Templates/README.zh-CN.md) 的相邻结构。进入 projects/AI-Engineering-Toolkit，用 Python 3.11 运行下列命令，无需安装第三方包。命令依次检查公开包结构、执行七个离线示例、预检相邻项目的模拟任务书。

```sh
python -B verification/check_public.py
python -B verification/examples.py
python -B -m modules preflight ../Engineering-Task-Templates/Taskbook-Templates/examples/t3-multi-agent.json --root ../Engineering-Task-Templates
```

|Skill|模块 Modules|演练与判断|
|---|---|---|
|[工具发现](skills/external-tool-discovery/SKILL.md)|M05 M02|给定一个离线样本，解码并限制重复检查。仅找到路径时只登记线索。|
|[应用生命周期](skills/local-app-lifecycle/SKILL.md)|M05 M03|提供模拟进程快照和预算。创建时间不同就拒绝匹配，不停止进程。|
|[多代理协作](skills/multi-agent-development/SKILL.md)|M03 M02|把任务分配给模拟执行者，登记用量并在单次调用策略下拦截重复派发。|
|[项目交接](skills/project-handoff/SKILL.md)|M01 M04|用样本文件预检任务，保存检查点并核对重载结果。|
|[发布就绪检查](skills/release-readiness/SKILL.md)|M06|记录证据摘要，修改测试副本后必须拒绝旧摘要。|
|[数据保护](skills/safe-data-management/SKILL.md)|M06|只改测试副本并回读原样本摘要，交付时再走发布检查。|
|[软件验收](skills/software-acceptance/SKILL.md)|M06|登记一次跳过并检查统计，禁止计为通过。|

## 加载与组合

手动使用时按表打开一个 SKILL.md，把它作为只读流程交给有权访问测试副本的执行者。提供目标、允许目录、禁区、预算和验收条件。不要自动执行文中的命令。客户端若支持项目技能目录，可按其说明选择对应子目录，并保留相邻文件结构；无法保留引用时请手动加载。示例只需临时目录。不要全局安装或授予额外权限。

可以单独阅读每个流程。调用模块时保留完整 modules 包。M01、M02 依赖 M05，其余通过显式传参组合。M06 记录事件，不自动审核权限。交接可串联验收与发布检查，数据交付还需复核发布边界。输入或授权不足时停下相关步骤，记录缺口、证据和下一步。公开包检查预期 FAIL=0，示例预期 7 项 OK，预检退出码 0 只说明静态检查通过，仍须读 runtime_admission。

[模块接口](modules/README.md) · [机器索引](skills/skill-index.json) · [任务书规范](../Engineering-Task-Templates/Taskbook-Standard/README.md) · [任务书模板](../Engineering-Task-Templates/Taskbook-Templates/README.md)

## 验证与许可

Windows、Python 3.11.9 下验证本地接口、结构和合成示例。未验证真实 Agent 自动发现或执行、其他平台、生产数据保护、真实供应商、进程操作及完整 L2/L3。M02 默认连续上限为 4，示例另演示上限为 1 的策略。未包含内部审计、原始案例、后续研究或完整工具包验收环境。[限制](docs/limitations.md)

[MIT](LICENSE) 适用于 skills、modules 和 verification。[CC BY 4.0](LICENSE-CC-BY-4.0) 适用于其余原创说明、案例要点与模板（含模板骨架）。署名许月绫（xuyueling97-ctrl），注明来源和修改。第三方引用保留原权利。

[Issues](https://github.com/xuyueling97-ctrl/Xingyue-University-of-Technology/issues)
