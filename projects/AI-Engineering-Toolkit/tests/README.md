# tests/ — 工具包自身测试（L1）

## 用途

用纯标准库 `unittest` 验证模块、能力索引、L0 检查器与任务书模板/示例的一致性。所有测试使用临时目录，不修改工程资产；与外部项目的验收分别依据实际入口与环境判定。

## 当前内容

| 文件 | 用途 | 覆盖 |
|---|---|---|
| [test_preflight.py](test_preflight.py) | M01 字段、条件、依赖、约束和局部阻塞 | M01 |
| [test_preflight_v023.py](test_preflight_v023.py) | 路径边界、外部输入授权、Windows 目录联接/符号链接、分层报告与 CLI 回归 | M01 / M05 |
| [test_controls.py](test_controls.py) | M02～M04 调用防护、预算、并发和检查点 | M02 / M03 / M04 |
| [test_environment.py](test_environment.py) | M05 环境兼容、路径与进程身份 | M05 |
| [test_audit.py](test_audit.py) | M06 脱敏、文件摘要、证据、状态及采样对照 | M06 |
| [test_integration.py](test_integration.py) | 任务书规范与模板示例、Word 与 Markdown 对照、CLI 预检 | M01 / 模板 / 规范 |
| [test_call_guard_v023.py](test_call_guard_v023.py) | M02 合成效果计数、结果未知、审计异常及中断 | M02 |
| [test_budget_v023.py](test_budget_v023.py) | M03 并发租约回滚、结算及中断 | M03 |
| [test_lifecycle_v023.py](test_lifecycle_v023.py) | M04 授权撤销、持久历史、旧实例和复验 | M04 |
| [test_v03_modules.py](test_v03_modules.py) | V0.3 新增：M07 授权核验、M06 哈希链/清单、M02 ScopePolicy、M03 绝对截止时间、M04 四轴状态、M05 runtime_survey、M01 新层 | M01–M07 |
| [test_registry.py](test_registry.py) | 能力索引校验、查询与 Markdown 同步 | registry |
| [test_checker_v03.py](test_checker_v03.py) | L0 检查器 C01–C13 正向与负向用例（fixture 隔离） | verification |

## 用法

```bash
# L1 全量（公开版共 130 项；2026-12-22 Windows + Python 3.13.14 实测 127 通过、3 跳过）
python -B -m unittest discover -s tests -p "test_*.py" -v
# 指定模块
python -B -m unittest discover -s tests -p test_v03_modules.py -v
# L0 与 L2
python -B verification/check_toolkit.py
python -B verification/l2_real_entry.py
```

- 输出为 `unittest` 标准格式，末行 `OK (skipped=N)` 或 `FAILED`；退出码 0/1。
- 沙箱内目录联接与文件符号链接跳过，前者另测通过，后者权限错误 1314。跳过不计通过。
- 公开版跳过项：2 项依赖校内历史归档 `历史版本/AET_V0.321.zip`（未随公开版发布，显式 skip，不计 PASS）；1 项因本机文件符号链接权限不足（错误码 1314）。
- 测试框架仅用标准库，不引入 pytest；临时文件由 `tempfile` 创建并在用例结束时清理。

## 约定

- 新增模块测试放入 `test_*.py` 并在本 README 登记；L0 检查器的行为回归放在 `test_checker_v03.py`。
- 原始运行输出留档于 `校内历史档案（未随公开版发布）`。

## 公开版说明（2026-12-22）

- 测试仅依赖标准库与本目录公开文件，不依赖网络、真实账户、私有配置或内部绝对路径。
- 隔离执行用例需要存在空目录 `_test_workspace/R2-AET-01/test_cases/`（以 `.gitkeep` 保留），测试在该目录下创建临时用例并清理。
- 公开版仅在测试侧做了两处适配：对缺失的校内历史归档显式 skip；未修改核心模块或断言中的业务逻辑。

## V2.0 复验

在 tests 搜索路径下运行 unittest test_integration.CandidateV2Tests。隔离 CLI 结果与故障注入见 D04。日常测试使用的自动清理、删除和替换操作不继承本次有限授权。
