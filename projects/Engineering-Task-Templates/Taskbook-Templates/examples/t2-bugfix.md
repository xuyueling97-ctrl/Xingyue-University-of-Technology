# T2 修复中文路径读取

用临时目录中的合成文件验证真实文件系统行为。 使用模板 TB-04。

V2.0 演练。静态契约应通过，正式运行应拒绝。

```json
{
  "schema_version": "2.0",
  "tasks": [
    {
      "task_id": "T2-01",
      "objective": "修复示例脚本使用终端显示文本重建路径的问题。",
      "baseline": "虚构任务，工作根为工具包项目根，样本取自模板库 V2.0。",
      "inputs": [
        {
          "path": "Taskbook-Templates/README.md",
          "required": true
        }
      ],
      "outputs": [
        "隔离副本/reader.py",
        "隔离副本/回归日志.txt"
      ],
      "permissions": {
        "owner": "演练主代理",
        "allow": [
          "读取指定本地输入",
          "在隔离副本记录交付物"
        ],
        "deny": [
          "修改正式数据",
          "提交或发布"
        ]
      },
      "constraints": [
        {
          "scope": "local.sandbox",
          "key": "production_writes",
          "operator": "==",
          "value": false
        }
      ],
      "dependencies": [],
      "budget": {
        "tokens": "UNKNOWN",
        "cost_usd": "UNKNOWN",
        "duration_minutes": 15,
        "closing_minutes": 3
      },
      "acceptance": [
        "在临时目录用 Path 枚举并读取“中文 数据.txt”，核对文件内容。",
        "传入损坏路径时返回明确错误，保存退出码。"
      ],
      "recovery": [
        "落盘已核对输入、状态和待测项。",
        "新会话回读检查点及输出后恢复待测项。"
      ],
      "reproduction": "修复前以错误解码的文本拼接路径并记录失败，修复后复用目录枚举返回的 Path 对象。",
      "stop_conditions": [
        "输入变更、越界或时间耗尽时停止受影响操作"
      ],
      "task_level": "T2"
    }
  ],
  "kind": "instance",
  "simulation_only": true,
  "authorization": {
    "status": "EXTERNAL_REQUIRED"
  },
  "environment": {
    "python_min": "3.10"
  }
}
```
