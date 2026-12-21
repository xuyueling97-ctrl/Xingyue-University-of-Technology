# T4 模拟发布安全审计

记录书面审查结果，样本使用虚构数据。 使用模板 TB-06。

V2.0 演练。静态契约应通过，正式运行应拒绝。

```json
{
  "schema_version": "2.0",
  "tasks": [
    {
      "task_id": "T4-01",
      "objective": "独立复核虚构项目的模拟发布材料是否含演练凭证。",
      "baseline": "虚构任务，工作根为工具包项目根，样本取自模板库 V2.0。",
      "inputs": [
        {
          "path": "Taskbook-Templates/README.md",
          "required": true
        }
      ],
      "outputs": [
        "隔离副本/审计记录.md",
        "隔离副本/样本清单.json"
      ],
      "permissions": {
        "owner": "演练审计人",
        "allow": [
          "读取模拟样本",
          "写本地脱敏摘要"
        ],
        "deny": [
          "访问真实账户",
          "执行第三方程序",
          "联系供应商",
          "正式发布"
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
        "用合成授权头、API Key 验证脱敏规则。",
        "记录命中及覆盖缺口，由独立角色回读脱敏证据。"
      ],
      "recovery": [
        "发现疑似凭证即停止样本外发，保存脱敏摘要和原件哈希。",
        "重复检查前确认样本哈希与清单一致。"
      ],
      "independence": "施工方以外人员复核原始证据",
      "stop_conditions": [
        "输入变更、越界或时间耗尽时停止受影响操作"
      ],
      "task_level": "T4",
      "evidence": [
        "保留原始请求、范围、摘要、时间、异常及未决项，交非施工方复验"
      ],
      "ownership": "演练审计人独占隔离副本中的审计记录和样本清单，独立复核人只读。",
      "conflict_policy": "检测到同一路径被其他任务占用即停工，保留双方摘要，交任务负责人裁决后重新准入。"
    }
  ],
  "authorization": {
    "status": "EXTERNAL_REQUIRED"
  },
  "environment": {
    "python_min": "3.10"
  },
  "simulation_only": true,
  "kind": "instance"
}
```
