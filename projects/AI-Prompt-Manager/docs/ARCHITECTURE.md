# 技术架构与选型说明（V0.1.0）

## 一、技术栈选型及理由

| 层级 | 选型 | 选型理由 |
| --- | --- | --- |
| 运行时 | **Node.js v26** (`--experimental-strip-types`) | 本地已就绪，原生支持 TypeScript 类型剥离运行，无需额外全局依赖或复杂构建链。 |
| 本地数据库 | **SQLite (`node:sqlite` Built-in)** | Node.js 原生内置 SQLite 引擎，零 C++ 原生编译风险（规避 Windows `node-gyp` 环境问题），开启 WAL 模式后读写性能优异，千条级提示词检索 < 2ms。 |
| 后端服务 | **Express 4 + Zod + diff** | 轻量稳定、REST API 结构清晰，同时天然作为未来生态联动接口（4.12）的本地 HTTP 服务端点。 |
| 前端框架 | **React 19 + TypeScript + Vite + Tailwind CSS v4** | 响应迅速、组件模块化程度高，支持深/浅双色主题与现代化桌面管理平台布局。 |
| Markdown 与安全 | **marked + DOMPurify** | 支持 GFM 语法与表格渲染，并通过 DOMPurify 严格过滤 XSS 风险。 |
| 测试框架 | **Vitest** | 统一覆盖单元测试、HTTP 集成测试与独立数据库千级数据性能压测。 |

## 二、模块划分

- `shared/types.ts`：前后端共享的强类型数据契约。
- `server/db.ts`：SQLite 连接、Schema 版本迁移（`PRAGMA user_version`）、WAL 刷盘、完整性校验及安全备份恢复。
- `server/repository.ts`：提示词、模板、分类、模块、版本、模型适配与评估记录的数据访问层。
- `server/templateEngine.ts`：纯文本模板变量解析、未闭合标记检测与安全替换引擎。
- `server/lintEngine.ts`：本地规则安全与工程质量检查引擎。
- `server/importExport.ts`：JSON / CSV / Markdown / TXT 导入预览、冲突检测与导出序列化。
- `server/seedData.ts`：15 个分类、14 个模型/客户端、12 个模块、15 个原创预置模板的幂等初始化。
- `server/app.ts` & `server/index.ts`：HTTP API 路由与静态资源托管入口。
- `src/pages/*`：十大核心功能页面。
