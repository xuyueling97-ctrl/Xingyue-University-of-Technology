# _test_workspace — 隔离执行测试工作区

本目录供 `tests/test_integration.py` 中 Fix01MemoryTests 等隔离执行用例使用；`R2-AET-01/test_cases/` 必须在检出后存在，测试会在其下创建临时 case 目录并在用例结束时清理，不写入正式工程资产，也不访问真实环境。

公开版不随包分发原始验收输入夹具；`.gitkeep` 仅用于保留所需目录结构。
