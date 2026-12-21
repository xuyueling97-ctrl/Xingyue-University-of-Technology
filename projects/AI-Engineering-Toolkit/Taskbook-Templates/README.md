# Taskbook-Templates（运行依赖副本）

本目录仅保留 `taskbook.schema.json`，原因是公开版 `modules/preflight.py` 在运行时按相对路径 `Taskbook-Templates/taskbook.schema.json` 读取 Schema（第 560 行），删除会破坏 AET 实际预检功能。

- 单一公开维护源：`../../Engineering-Task-Templates/Taskbook-Templates/`（规范 V2.0、八类模板、示例与 Schema 完整维护于该目录）。
- 同步关系：本文件为 `Engineering-Task-Templates/Taskbook-Templates/taskbook.schema.json` 的同字节副本（V2.0，2026-12-21）。更新 Schema 时须同步此副本并核对 SHA-256；本目录不维护其他模板或旧版本。
