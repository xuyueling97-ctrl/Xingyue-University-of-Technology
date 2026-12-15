# 数据结构与生态联动接口说明（V0.1.0）

## 一、核心数据表（SQLite Schema v1）

- `categories`：分类与子分类（`id`, `name`, `parent_id`, `is_preset`, `sort_order`, `description`）。
- `prompts`：提示词与模板主表（`id` UUID, `kind`, `is_preset`, `title`, `content`, `summary`, `category_id`, `subcategory_id`, `tags_json`, `target_models_json`, `target_clients_json`, `current_version`, `version_status`, `is_stable`, `is_favorite`, `is_archived`, `needs_improvement`, `usage_count`, `last_used_at`, `manual_rating`, `variables_json`, `deleted_at`, `created_at`, `updated_at`）。
- `prompt_versions`：版本快照表（`id`, `prompt_id`, `version_number`, `title`, `content`, `variables_json`, `changelog`, `status`, `is_stable`, `created_at`）。
- `prompt_modules`：可复用提示词模块库。
- `ai_models`：AI 模型与编程客户端档案表。
- `prompt_model_adaptations`：提示词针对特定模型的专属适配版本表。
- `prompt_evaluations`：提示词真实使用效果评估记录表。
- `app_settings`：本地应用配置与初始化标记。

## 二、生态联动接口规范（预留 V1）

本地服务默认监听 `http://127.0.0.1:3721`，供 **AI Workspace Manager**、**全自动小游戏测试器**、**Codex 自动续接工具**、**CC Switch** 等本地工具通过标准 HTTP+JSON 调用：

- `GET /api/ecosystem/manifest`：获取服务能力清单与受支持的接口端点。
- `GET /api/prompts?kind=all&search=...`：按关键字、分类、标签检索提示词与模板（返回稳定 UUID）。
- `GET /api/prompts/:id`：获取单条提示词/模板完整正文与变量定义。
- `POST /api/templates/render`：传入模板正文与变量字典，返回纯文本渲染结果及缺失变量检查。
- `POST /api/prompts/:id/use`：外部工具实际使用某条提示词后回传计数。
- `POST /api/evaluations`：外部工具或自动化测试完成后回传真实评估记录。
- `POST /api/export`：导出标准 `ai-prompt-manager-json` 数据交换包（含 `schema_version: 1`）。

## 三、删除语义与保护规则（BUG-004 修复后）

删除接口严格区分“删除实体”与“移除引用”，并区分预置共享数据与用户自定义数据：

| 操作 | 接口 | 语义 | 影响范围 |
| --- | --- | --- | --- |
| 删除提示词/模板（回收站） | `DELETE /api/prompts/:id` | 软删除：写入 `prompts.deleted_at`，列表默认不再返回，回收站可见、可恢复；**预置记录（`is_preset=1`）返回 409 不可删除** | 仅目标记录本身，不删除模块、分类、其他提示词/模板 |
| 从回收站恢复 | `POST /api/prompts/:id/restore` | 清空 `deleted_at` | 仅目标记录 |
| 彻底删除 | `DELETE /api/prompts/:id/permanent` | 硬删除并级联清除该记录的版本、模型适配、评估记录；**仅允许删除已在回收站中的记录，活动记录返回 409** | 仅目标记录及其从属数据，不可恢复 |
| 删除自定义模块 | `DELETE /api/modules/:id` | 硬删除模块库中的自定义模块（`is_preset = 0`） | 仅模块实体；已在组装区的引用、已保存提示词/模板正文不受影响 |
| 删除/修改预置模块 | `DELETE/PUT /api/modules/:id`（`is_preset = 1`） | **拒绝**：删除返回 `409` 与“预置共享模块不可删除，请仅删除自定义模块”；修改返回 `409` 与“预置共享模块不可修改，请仅编辑自定义模块” | 无变更 |
| 组装区移除模块引用 | 前端本地操作 | 仅从当前组装顺序中移除该块，不调用删除接口 | 不影响模块库 |

补充约定：

- 预置模板与预置模块均为共享基础设施，前后端双重保护，不可删除；预置模块同时禁止修改。已删除的自定义记录可在回收站恢复。
- 彻底删除必须先进入回收站；直接对活动记录调用永久删除返回 409。
- `DELETE /api/prompts/:id` 对已删除记录返回 `404`，避免重复删除被误判为成功。
- 所有删除操作在 UI 侧均需二次确认；失败时以 toast 展示后端错误信息，不静默吞掉异常。

已知限制（本轮未改动的既有行为）：

- 导入提交已改为单事务批量提交，失败整体回滚；导入覆盖会生成“导入覆盖前自动快照”。
- 备份恢复已改为原子替换/失败可恢复流程（见 TEST_REPORT 第二轮章节）。
- 回收站分页、回收站记录写入限制、LIKE 转义与导出截断记录为后续版本事项。

## 四、导入与备份恢复语义（第二轮修复后）

### 4.1 导入

| 接口 | 语义 |
| --- | --- |
| `POST /api/import/preview` | 解析并校验导入内容，返回条目、冲突与错误；不写库 |
| `POST /api/import/commit` | **单事务**批量写入：全部条目成功才提交，任一失败整体回滚并返回 500；事务由 `commitImport` 持有，路由层不再开事务 |

冲突策略：

- `skip`：跳过已存在同名记录，`skipped` 计数 +1，不写库。
- `overwrite`：覆盖前自动写入版本快照（`changelog = 导入覆盖前自动快照`），再更新正文/摘要/标签/变量；回收站中的同名记录会被跳过。
- `keep_both`：新建标题带 `（导入）` 后缀的副本。

### 4.2 备份与恢复

| 接口 | 语义 |
| --- | --- |
| `GET /api/system/backups` | 列出备份文件名、创建时间、大小、备份类型（`auto`/`manual`/`pre-restore`）、`usable`、`usable_count`、`restore_in_use` |
| `POST /api/system/backups` | 先 `wal_checkpoint(TRUNCATE)` 再复制库文件，生成 `apm-backup-<label>-<时间戳>.db` |
| `DELETE /api/system/backups` | 单项/批量删除备份（body: `{ filenames: string[] }`）。先对全部目标做真实路径校验（basename、合法前缀、目录 containment、`lstat` 排除符号链接、`realpath` 防绕、排除当前库、排除恢复中备份），全部合法才执行删除；逐项结果写入 `data/backups/backup-operations.log` |
| `POST /api/system/backups/restore` | 校验备份（存在性、路径合法性、`user_version = 1`、`integrity_check = ok`、必需表、外键孤儿）→ 自动创建 `pre-restore` 备份 → 复制到同目录暂存文件并二次校验 → 关闭连接、清理 `-wal/-shm` → 原子 `rename` 替换 → 重新打开连接。**任一步失败都会回滚原库文件并重开连接，返回 400 且原数据完整可用**；恢复期间该备份被标记为 `restore_in_use`，不可删除 |

恢复拒绝场景：备份文件不存在、路径穿越、备份文件等于当前库（自覆盖）、非 SQLite 文件、版本不符、完整性/外键校验失败、正在恢复的备份。

批量删除返回：`{ deleted: string[], failed: {filename,error}[], remaining_usable: number }`；全部成功 200，部分失败 207，预校验失败 400。删除操作不触碰 `data/prompt_manager.db`。

### 4.3 导出限制（明确提示，禁止静默截断）

- `POST /api/export` 单次最多导出 2,000 条；超过上限时默认返回 **409** 和 `{ total, exported, truncated: true }`，并提示用户分批导出或显式确认。
- 仅在请求显式带 `allow_truncated: true` 时，才导出前 2,000 条并在响应中标记 `truncated: true`，前端必须显示明确提示，不能静默截断。
- 当前前端“导出全量”不传 `allow_truncated`，因此超限时直接展示 409 的真实原因，不会下载不完整文件并误称“全量”。

## 五、本地启动/停止生命周期

- `start.bat` 通过 `scripts/start-hidden.vbs` 隐藏调用 `scripts/launch.mjs`，不产生 CMD 窗口残留。启动器先健康检查已有实例：若服务已在运行，调用 `POST /api/system/window` 激活已有应用窗口；窗口已被用户关闭时重新打开窗口，均不创建第二个服务或窗口；若端口被其他程序占用则报错并停止。
- 服务入口 `server/index.ts` 使用项目专属 `.browser/` 作为 Edge `user-data-dir`，通过 `--app=<url>` 打开无地址栏/标签栏的独立应用窗口；`data/app.pid` 记录 node PID、edge PID、端口、脚本路径与 `browser_profile`。
- `stop.bat` 调用 `scripts/stop.mjs`：读取 `data/app.pid` 并验证 node 进程身份（本项目 `server/index.ts`）与端口归属，请求 `POST /api/system/shutdown` 优雅停止；兜底强制结束前再次验证身份，绝不对 `node.exe` / `msedge.exe` 按进程名批量 kill。
- 专属窗口关闭同样按 `browser_profile` 匹配并逐 PID 验证命令行，普通 Edge 浏览器与其他项目的应用窗口不受影响。
- 服务停止流程：关闭专属 Edge 窗口 → 如有未完成事务先 `ROLLBACK` → `PRAGMA wal_checkpoint(TRUNCATE)` → `db.close()` → 关闭 HTTP 端口并释放监听 → 删除 PID 文件。
- 停止结果明确区分“优雅停止 / 强制停止 / 未停止”，逐项报告 `service / port / window / pid_file` 状态；任一项失败返回非 0，不虚报全部关闭。
- 重复启动：已运行实例存在时退出码 0 并提示“already running”；重复停止：无 PID 文件时退出码 0 并提示“No running instance found”。
- `npm run verify:window` 执行真实 BAT + 真实 Edge 应用窗口验收（不设置 `APM_NO_BROWSER`），使用临时数据库副本与临时 profile，覆盖三轮启停、重复启动、关窗恢复、重复停止、端口释放、无关进程保护与重启后完整性。

## 六、公开发布检查要点

- 运行时只监听 `127.0.0.1`，无外部 API 调用、无遥测、无账号/凭证配置。
- 源码中无硬编码密钥或真实 Token；`server/lintEngine.ts` 中的正则仅为敏感信息检测规则，不是凭证。
- 文档中的 `127.0.0.1:3721` 与隔离测试端口为本地回环地址，属于开发/验收说明，不是生产环境地址；`docs/HANDOVER_BUG004.md` 中的本机工作目录与临时证据路径属于开发过程记录，公开发布时可移除非发布交接文档。
- 第三方依赖许可证：运行依赖 `cors`/`express`/`marked`/`react`/`react-dom`/`zod` 为 MIT，`diff` 为 BSD-3-Clause，`lucide-react` 为 ISC，`dompurify` 为 MPL-2.0/Apache-2.0 双许可；开发依赖主要为 MIT、Apache-2.0。无 AGPL/GPL 等强传染性许可。
- 项目包 `package.json` 当前 `"private": true`，在正式开源发布前需由维护者决定移除该字段并补齐 LICENSE 文件；本轮未改动版本号与发布配置。
