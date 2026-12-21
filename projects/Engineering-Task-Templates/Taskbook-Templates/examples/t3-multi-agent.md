# T3 受控协作演练

使用模拟云端代理，主代理核查文件归属及整合输出。 使用模板 TB-05。

V2.0 演练。静态契约应通过，正式运行应拒绝。

```json
{
  "schema_version": "2.0",
  "tasks": [
    {
      "task_id": "T3-A",
      "objective": "用隔离数据验证输入检查。",
      "baseline": "虚构任务，工作根为工具包项目根，样本取自模板库 V2.0。",
      "inputs": [
        {
          "path": "Taskbook-Templates/README.md",
          "required": true
        }
      ],
      "outputs": [
        "sandbox/a/result.json"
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
          "scope": "cloud.agent",
          "key": "parallel",
          "operator": "<=",
          "value": 2
        },
        {
          "scope": "local.model",
          "key": "loaded",
          "operator": "<=",
          "value": 1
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
        "校验有效输入和缺失输入的状态，记录命令及退出码。"
      ],
      "recovery": [
        "落盘已核对输入、状态和待测项。",
        "新会话回读检查点及输出后恢复待测项。"
      ],
      "assignments": "模拟代理 A 只写 sandbox/a。用时 5 分钟，交状态及日志。",
      "stop_conditions": [
        "输入变更、越界或时间耗尽时停止受影响操作"
      ],
      "task_level": "T3",
      "evidence": [
        "保留原始请求、范围、摘要、时间、异常及未决项，交非施工方复验"
      ],
      "ownership": "模拟代理 A 仅负责 sandbox/a/result.json。B 和整合卡不在此实例授权内。",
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
  "kind": "instance",
  "reference_plan": [
    {
      "task_id": "T3-B",
      "objective": "用合成事件验证审计汇总。",
      "baseline": "虚构任务，工作根为工具包项目根，样本取自模板库 V1.1。",
      "inputs": [
        {
          "path": "Taskbook-Templates/README.md",
          "required": true
        }
      ],
      "outputs": [
        "sandbox/b/result.json"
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
        "核对两个合成事件的状态和计数，保存输入来源。"
      ],
      "recovery": [
        "落盘已核对输入、状态和待测项。",
        "新会话回读检查点及输出后恢复待测项。"
      ],
      "assignments": "模拟代理 B 只写 sandbox/b。用时 5 分钟，交状态及样本。",
      "stop_conditions": [
        "输入变更、越界或时间耗尽时停止受影响操作"
      ]
    },
    {
      "task_id": "T3-I",
      "objective": "复核模拟产物和阶段状态。",
      "baseline": "虚构任务，工作根为工具包项目根，样本取自模板库 V1.1。",
      "inputs": [
        {
          "path": "Taskbook-Templates/README.md",
          "required": true
        }
      ],
      "outputs": [
        "sandbox/integration.md"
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
      "dependencies": [
        "T3-A",
        "T3-B"
      ],
      "budget": {
        "tokens": "UNKNOWN",
        "cost_usd": "UNKNOWN",
        "duration_minutes": 15,
        "closing_minutes": 3
      },
      "acceptance": [
        "回读 A 和 B 的输出，再本地运行整合测试。"
      ],
      "recovery": [
        "落盘已核对输入、状态和待测项。",
        "新会话回读检查点及输出后恢复待测项。"
      ],
      "assignments": "主代理独占 sandbox/integration.md。若一支失败，记录集成受阻并保留另一支独立验证。",
      "stop_conditions": [
        "输入变更、越界或时间耗尽时停止受影响操作"
      ]
    }
  ],
  "plan_note": "仅实例化 A 的任务卡。B 和整合任务保留为不可执行的依赖说明，须另行授权。"
}
```
