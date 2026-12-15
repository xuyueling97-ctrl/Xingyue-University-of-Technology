# 四鱼同考 · 同一个工具，四种任务写法

[English](README_EN.md) · [数据表](Results.md) · [独立验收摘要](Independent-Review.md) · [研究限制](Limitations.md) · [使用权限](RIGHTS.md)

2026 年 12 月 15 日，四组各开发一次能在本地浏览器直接打开的中文提示词管理工具。四份交付都通过了本轮共同功能检查。99 与 100 分之间的一分，取决于数据逻辑能否单独加载验证。去掉这一项，四组同分。

## 从需求到指令

先读[发给千问的前置元提示词](prompts/00_Meta-Prompt.txt)，再比较四份实际任务。文件保留原字节和换行。[SHA-256 校验清单](data/prompts.sha256)中的路径以本目录为基准。

|组别|阅读重点|
|---|---|
|[A](prompts/01_Prompt-A.txt)|千问生成后直接使用。前置问题已经指定功能和约束。|
|[B](prompts/02_Prompt-B.txt)|逐项列明功能、执行边界、验证和交付要求。|
|[C](prompts/03_Prompt-C.txt)|围绕实际使用说明目标，给实现方式留出选择。|
|[D](prompts/04_Prompt-D.txt)|以编号模块组织需求、实施和验收。|

这里比较的四个静态应用与[独立工程项目 AI Prompt Manager](../../projects/AI-Prompt-Manager/README.zh-CN.md)不同。后者使用本地服务与 SQLite。此处仅收录实验指令、数据和公开摘要。
