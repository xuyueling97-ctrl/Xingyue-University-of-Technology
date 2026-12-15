# AI Agent 工程任务书模板库 V1.0

内部试用。先按任务风险和规模评估 T1～T4，再按任务类型选模板。通用要求见 [编写规范](../Taskbook-Standard/README.md)。

| 编号 | 模板 | 元数据 | 等级 |
|---|---|---|---|
| TB-01 | [通用任务书](01-general.md) | [JSON](01-general.json) | T1、T2、T3、T4 |
| TB-02 | [专项调查](02-investigation.md) | [JSON](02-investigation.json) | T2、T3、T4 |
| TB-03 | [软件开发](03-development.md) | [JSON](03-development.json) | T2、T3 |
| TB-04 | [Bug 修复](04-bugfix.md) | [JSON](04-bugfix.json) | T2、T3 |
| TB-05 | [多代理协作](05-multi-agent.md) | [JSON](05-multi-agent.json) | T3、T4 |
| TB-06 | [独立审计](06-audit.md) | [JSON](06-audit.json) | T2、T3、T4 |
| TB-07 | [测试与验收](07-acceptance.md) | [JSON](07-acceptance.json) | T2、T3、T4 |
| TB-08 | [中断恢复与接力](08-recovery.md) | [JSON](08-recovery.json) | T2、T3、T4 |

## 完整示例

- [T1 单文件修改](examples/t1-general.md) · [JSON](examples/t1-general.json)
- [T2 修复中文路径读取](examples/t2-bugfix.md) · [JSON](examples/t2-bugfix.json)
- [T3 受控协作演练](examples/t3-multi-agent.md) · [JSON](examples/t3-multi-agent.json)
- [T4 模拟发布安全审计](examples/t4-audit.md) · [JSON](examples/t4-audit.json)

## 格式与预检

元数据 schema_version 和 template_version 分别标记结构与正文版本。template_id 唯一。body_path 相对元数据文件。required_variables 与 optional_variables 每项提供 name、description、type。type 对应任务数据中的 string、list 或 object。双花括号字段和同名元数据一一对应。task_level 列适用等级，acceptance_requirements 列专项证据门槛。risk_level 为初始风险，variable 表示由现场确定。专项字段用于人工复核，预检可保留这些扩展数据。

任务数据格式见 M01 接口（外部工具包，本版未附）。相对路径根据明确的项目根解析。permissions 和 budget 登记授权与预算，运行方须独立核对并执行限制。预检示例：

```powershell
python -B -m modules preflight Taskbook-Templates/examples/t3-multi-agent.json --root .
```

AI Prompt Manager 兼容状态为 planned，尚未验证实际导入。
