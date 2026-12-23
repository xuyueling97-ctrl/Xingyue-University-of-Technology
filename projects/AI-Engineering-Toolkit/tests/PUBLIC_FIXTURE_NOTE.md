# 公开测试夹具补正说明（CRV-01 / CRV-02）

- 原始公开 L1 失败记录完整保留（145 项，9 失败 / 4 错误 / 1 跳过），未改写或删除。
- 根因一（独立夹具缺失）：公开白名单不包含校内私有历史归档及内部管理夹具；`tests/archive_fixture.py` 仅提供 `legacy_archive()`，缺少 `legacy_zip()` 契约，导致 2 项 `ImportError`。
- 根因二（复制介质硬链接）：本机文件系统在 `shutil.copytree` / `copy2` 阶段对部分文件产生 `st_nlink > 1` 的硬链接；`modules/environment.exact_path()` 与 `file_identity()` 要求 `st_nlink == 1`，导致 9 项测试失败与 2 项 `ValueError`。
- 补正方式：①以纯标准库在内存中按当前公开示例独立合成 schema 1.0 历史格式文档，生成临时 ZIP 供 `legacy_zip()` 使用；②对公开载荷逐文件物化为独立单链接副本（`st_nlink == 1`）。不读取、不复制任何私有管理原件或历史归档包，不修改测试断言，不删除任何测试。
- 该夹具仅用于公开版回归，不宣称等价于校内私有历史归档；校内现行权威 L1 与原始失败记录继续分别保留。
