# T1 单文件修改

范围仅为隔离副本中的标题。 使用模板 TB-01。

V2.0 演练。静态契约应通过，正式运行应拒绝。

```json
{
  "schema_version": "2.0",
  "tasks": [
    {
      "task_id": "T1-01",
      "objective": "将隔离说明副本的主标题统一为“运行说明”。",
      "baseline": "虚构任务，工作根为工具包项目根，样本取自模板库 V2.0。",
      "inputs": [
        {
          "path": "Taskbook-Templates/README.md",
          "required": true
        }
      ],
      "outputs": [
        "隔离副本/README.md"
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
        "duration_minutes": 8,
        "closing_minutes": 2
      },
      "acceptance": [
        "在副本执行文本对比，只应出现一个标题差异，保存 diff。"
      ],
      "recovery": [
        "落盘已核对输入、状态和待测项。",
        "新会话回读检查点及输出后恢复待测项。"
      ],
      "boundary": "授权范围仅包含隔离副本中的一个标题。",
      "task_level": "T1"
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
