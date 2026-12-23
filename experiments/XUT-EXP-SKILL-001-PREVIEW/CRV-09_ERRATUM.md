# CRV-09 附加勘误：ST-14 状态字段矛盾

- **对象**：`XUT-AET-V043-CLOSE-01/evidence/st_security/st_security_results.json` 与 `st_security_results.txt`、`logs/st_security_close01.log` 中 ST-14（FRV-05 原子创建失败失败关闭）记录。
- **事实**：`st_security_results.json` 中 ST-14 同时出现 `status: "PASS"` 与 `pass: false`；文本证据显示 `### ST-14 ... [PASS] pass=False sentinel_unchanged=True`，而 `logs/st_security_close01.log` 记为 `ST-14 PASS FRV-05 原子创建失败失败关闭`。
- **处理**：仅作附加勘误登记，**原始日志与原始证据一律不修改**；不宣称本次对 ST-14 做了独立复测通过，也不将状态字段矛盾解释为新增安全缺陷或解除既有安全限制。
- **接续**：该字段矛盾留待后续独立评审解释与处置；FRV-05/06 既有补正与 ST-01—16 原始结论（15 PASS + 1 ENV_LIMITED）按 CLOSE-01 原始证据保留。
