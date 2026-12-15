import express from 'express';
import cors from 'cors';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import type { DatabaseSync } from 'node:sqlite';
import { diffLines } from 'diff';
import { z } from 'zod';
import { PromptRepository } from './repository.ts';
import { renderTemplate } from './templateEngine.ts';
import { lintPrompt } from './lintEngine.ts';
import { commitImport, exportPromptsToFormat, previewImport } from './importExport.ts';
import {
  checkIntegrity,
  countUsableBackups,
  createBackup,
  deleteBackupFiles,
  getDefaultBackupDir,
  getDefaultDbPath,
  isRestoreInUse,
  listBackups,
  markRestoreInUse,
  resolveDeletableBackupPath,
  restoreDatabaseFile,
  validateBackupFile,
} from './db.ts';

export interface AppOptions {
  dbPath?: string;
  backupDir?: string;
  distDir?: string;
  /** Local-only graceful shutdown callback injected by server/index.ts. */
  shutdownApp?: () => void;
  /** Opens (or reuses) this project's dedicated Edge app window. */
  showAppWindow?: () => { opened: boolean; already_open: boolean; error?: string };
}

const PromptCreateSchema = z.object({
  kind: z.enum(['prompt', 'template']).optional(),
  title: z.string().min(1, '标题不能为空').max(300),
  content: z.string(),
  summary: z.string().optional(),
  category_id: z.string().nullable().optional(),
  subcategory_id: z.string().nullable().optional(),
  tags: z.array(z.string()).optional(),
  target_models: z.array(z.string()).optional(),
  target_clients: z.array(z.string()).optional(),
  current_version: z.string().optional(),
  version_status: z.enum(['draft', 'published']).optional(),
  is_stable: z.boolean().optional(),
  is_favorite: z.boolean().optional(),
  is_archived: z.boolean().optional(),
  needs_improvement: z.boolean().optional(),
  manual_rating: z.number().min(1).max(5).nullable().optional(),
  effectiveness_note: z.string().optional(),
  known_limitations: z.string().optional(),
  related_project: z.string().optional(),
  notes: z.string().optional(),
  variables: z
    .array(
      z.object({
        name: z.string().min(1),
        label: z.string(),
        type: z.enum(['text', 'textarea', 'number', 'date', 'boolean', 'select']),
        required: z.boolean(),
        default_value: z.string(),
        options: z.array(z.string()).optional(),
        description: z.string().optional(),
      })
    )
    .optional(),
});

const PromptUpdateSchema = PromptCreateSchema.partial();

const BackupDeleteSchema = z.object({
  filenames: z.array(z.string().min(1)).min(1).max(200),
});

const ExportSchema = z.object({
  ids: z.array(z.string()).optional(),
  format: z.enum(['json', 'markdown', 'txt', 'csv']).default('json'),
  include_all: z.boolean().optional(),
  allow_truncated: z.boolean().optional(),
});

const VersionSnapshotSchema = z.object({
  version_number: z.string().max(50).optional(),
  changelog: z.string().max(500).optional(),
  status: z.enum(['draft', 'published']).optional(),
  is_stable: z.boolean().optional(),
});

const AdaptationSchema = z.object({
  prompt_id: z.string().min(1),
  model_id: z.string().min(1),
  model_name: z.string().min(1),
  adapted_content: z.string(),
  adjustment_notes: z.string().optional(),
  performance_notes: z.string().optional(),
});

const EvaluationSchema = z.object({
  prompt_id: z.string().min(1),
  used_at: z.string().optional(),
  model_name: z.string(),
  version_number: z.string(),
  project_name: z.string(),
  task_completed: z.boolean(),
  instruction_following: z.enum(['excellent', 'good', 'fair', 'poor']),
  output_quality: z.enum(['excellent', 'good', 'fair', 'poor']),
  needs_rework: z.boolean(),
  rating: z.number().min(1).max(5),
  review_notes: z.string(),
  improvement_suggestions: z.string(),
});

const ImportCommitSchema = z.object({
  items: z.array(
    z.object({
      title: z.string().min(1),
      kind: z.enum(['prompt', 'template']),
      content: z.string(),
      summary: z.string().default(''),
      tags: z.array(z.string()).default([]),
      variables: PromptCreateSchema.shape.variables.unwrap().default([]),
      category_id: z.string().nullable().default(null),
      related_project: z.string().default(''),
      conflict_with_id: z.string().nullable().default(null),
      conflict_reason: z.string().nullable().default(null),
    })
  ),
  conflict_strategy: z.enum(['skip', 'overwrite', 'keep_both']).default('skip'),
});

export function createApp(db: DatabaseSync, options: AppOptions = {}) {
  const app = express();
  let currentDb = db;
  let repo = new PromptRepository(currentDb);
  const dbPath = options.dbPath ?? getDefaultDbPath();
  const backupDir = options.backupDir ?? getDefaultBackupDir();
  const moduleDir = path.dirname(fileURLToPath(import.meta.url));
  const distDir = options.distDir ?? path.resolve(moduleDir, '..', 'dist');

  app.use(cors());
  app.use(express.json({ limit: '15mb' }));

  // ---------- Health & Ecosystem Integration Manifest (4.12) ----------
  app.get('/api/health', (_req, res) => {
    res.json({ ok: true, app: 'AI Prompt Manager', version: '0.1.0', timestamp: new Date().toISOString() });
  });

  app.get('/api/ecosystem/manifest', (_req, res) => {
    res.json({
      service: 'ai-prompt-manager',
      version: '0.1.0',
      api_version: 'v1',
      local_only: true,
      supported_clients: ['AI Workspace Manager', '全自动小游戏测试器', 'Codex 自动续接工具', 'CC Switch'],
      endpoints: {
        list_prompts: 'GET /api/prompts',
        get_prompt: 'GET /api/prompts/:id',
        render_template: 'POST /api/templates/render',
        record_usage: 'POST /api/prompts/:id/use',
        record_evaluation: 'POST /api/evaluations',
        export_bundle: 'POST /api/export',
      },
    });
  });

  // ---------- Dashboard ----------
  app.get('/api/dashboard', (_req, res) => {
    res.json(repo.getDashboardStats());
  });

  // ---------- Prompts & Templates ----------
  app.get('/api/prompts', (req, res) => {
    const kind = (req.query.kind as 'prompt' | 'template' | 'all') || 'all';
    const result = repo.listPrompts({
      kind,
      category_id: req.query.category_id ? String(req.query.category_id) : undefined,
      search: req.query.search ? String(req.query.search) : undefined,
      tag: req.query.tag ? String(req.query.tag) : undefined,
      model: req.query.model ? String(req.query.model) : undefined,
      favorite: req.query.favorite === 'true' ? true : undefined,
      archived: req.query.archived === 'true' ? true : req.query.archived === 'false' ? false : undefined,
      deleted: req.query.deleted === 'true',
      needs_improvement: req.query.needs_improvement === 'true' ? true : undefined,
      limit: req.query.limit ? Number(req.query.limit) : undefined,
      offset: req.query.offset ? Number(req.query.offset) : undefined,
    });
    res.json(result);
  });

  app.get('/api/prompts/:id', (req, res) => {
    const item = repo.getPromptById(req.params.id);
    if (!item) return res.status(404).json({ error: '未找到指定提示词' });
    res.json(item);
  });

  app.post('/api/prompts', (req, res) => {
    const parsed = PromptCreateSchema.safeParse(req.body);
    if (!parsed.success) {
      return res.status(400).json({ error: parsed.error.issues[0]?.message || '请求参数校验失败' });
    }
    const created = repo.createPrompt(parsed.data);
    res.status(201).json(created);
  });

  app.put('/api/prompts/:id', (req, res) => {
    const parsed = PromptUpdateSchema.safeParse(req.body);
    if (!parsed.success) {
      return res.status(400).json({ error: parsed.error.issues[0]?.message || '请求参数校验失败' });
    }
    const updated = repo.updatePrompt(req.params.id, parsed.data);
    if (!updated) return res.status(404).json({ error: '未找到指定提示词' });
    res.json(updated);
  });

  app.post('/api/prompts/:id/duplicate', (req, res) => {
    const copy = repo.duplicatePrompt(req.params.id);
    if (!copy) return res.status(404).json({ error: '未找到指定提示词' });
    res.status(201).json(copy);
  });

  app.post('/api/prompts/:id/use', (req, res) => {
    const updated = repo.recordUsage(req.params.id);
    if (!updated) return res.status(404).json({ error: '未找到指定提示词' });
    res.json(updated);
  });

  app.delete('/api/prompts/:id', (req, res) => {
    const target = repo.getPromptById(req.params.id);
    if (!target) return res.status(404).json({ error: '未找到指定提示词或已在回收站' });
    if (target.is_preset) {
      return res.status(409).json({ error: '预置模板不可删除，请仅删除自定义提示词/模板' });
    }
    const ok = repo.softDeletePrompt(req.params.id);
    if (!ok) return res.status(404).json({ error: '未找到指定提示词或已在回收站' });
    res.json({ ok: true });
  });

  app.post('/api/prompts/:id/restore', (req, res) => {
    const ok = repo.restoreDeletedPrompt(req.params.id);
    if (!ok) return res.status(404).json({ error: '未在回收站中找到该提示词' });
    res.json({ ok: true });
  });

  app.delete('/api/prompts/:id/permanent', (req, res) => {
    const target = repo.getPromptById(req.params.id);
    if (!target) return res.status(404).json({ error: '未找到指定提示词' });
    if (!target.deleted_at) {
      return res.status(409).json({ error: '只能彻底删除回收站中的记录，请先将提示词/模板移至回收站' });
    }
    const ok = repo.hardDeletePrompt(req.params.id);
    if (!ok) return res.status(404).json({ error: '未找到指定提示词或已在回收站' });
    res.json({ ok: true });
  });

  // ---------- Versions ----------
  app.get('/api/prompts/:id/versions', (req, res) => {
    res.json(repo.listVersions(req.params.id));
  });

  app.post('/api/prompts/:id/versions', (req, res) => {
    const parsed = VersionSnapshotSchema.safeParse(req.body ?? {});
    if (!parsed.success) {
      return res.status(400).json({ error: parsed.error.issues[0]?.message || '版本参数校验失败' });
    }
    const ver = repo.createVersionSnapshot(req.params.id, parsed.data);
    if (!ver) return res.status(404).json({ error: '未找到指定提示词' });
    res.status(201).json(ver);
  });

  app.post('/api/prompts/:id/versions/:versionId/restore', (req, res) => {
    const result = repo.restoreVersion(req.params.id, req.params.versionId);
    if (!result) return res.status(404).json({ error: '未找到目标版本' });
    res.json(result);
  });

  app.get('/api/prompts/:id/versions/diff', (req, res) => {
    const fromId = String(req.query.from || '');
    const toId = String(req.query.to || '');
    const versions = repo.listVersions(req.params.id);
    const vFrom = versions.find((v) => v.id === fromId);
    const vTo = versions.find((v) => v.id === toId);
    if (!vFrom || !vTo) {
      return res.status(404).json({ error: '对比版本不存在' });
    }
    const changes = diffLines(vFrom.content, vTo.content);
    res.json({ from: vFrom, to: vTo, changes });
  });

  // ---------- Template Render & Lint ----------
  app.post('/api/templates/render', (req, res) => {
    const { content = '', values = {}, variables = [] } = req.body ?? {};
    const result = renderTemplate(String(content), values, variables);
    const lint = lintPrompt({
      content: String(content),
      variables,
      variableValues: values,
    });
    res.json({ ...result, lint });
  });

  app.post('/api/lint', (req, res) => {
    const { content = '', title = '', variables = [], variableValues, categoryName = '' } = req.body ?? {};
    const issues = lintPrompt({
      content: String(content),
      title: String(title),
      variables,
      variableValues,
      categoryName: String(categoryName),
    });
    res.json({ issues });
  });

  // ---------- Categories ----------
  app.get('/api/categories', (_req, res) => {
    res.json(repo.listCategories());
  });

  app.post('/api/categories', (req, res) => {
    if (!req.body?.name?.trim()) return res.status(400).json({ error: '分类名称不能为空' });
    res.status(201).json(repo.createCategory(req.body));
  });

  app.put('/api/categories/:id', (req, res) => {
    const updated = repo.updateCategory(req.params.id, req.body);
    if (!updated) return res.status(404).json({ error: '分类不存在' });
    res.json(updated);
  });

  app.delete('/api/categories/:id', (req, res) => {
    const ok = repo.deleteCategory(req.params.id);
    if (!ok) return res.status(404).json({ error: '分类不存在' });
    res.json({ ok: true });
  });

  // ---------- Modules ----------
  app.get('/api/modules', (_req, res) => {
    res.json(repo.listModules());
  });

  app.post('/api/modules', (req, res) => {
    if (!req.body?.name?.trim() || !req.body?.module_type?.trim()) {
      return res.status(400).json({ error: '模块名称和类型不能为空' });
    }
    res.status(201).json(repo.createModule(req.body));
  });

  app.put('/api/modules/:id', (req, res) => {
    const target = repo.listModules().find((m) => m.id === req.params.id);
    if (!target) return res.status(404).json({ error: '模块不存在' });
    if (target.is_preset) {
      return res.status(409).json({ error: '预置共享模块不可修改，请仅编辑自定义模块' });
    }
    const updated = repo.updateModule(req.params.id, req.body);
    if (!updated) return res.status(404).json({ error: '模块不存在' });
    res.json(updated);
  });

  app.delete('/api/modules/:id', (req, res) => {
    const target = repo.listModules().find((m) => m.id === req.params.id);
    if (!target) return res.status(404).json({ error: '模块不存在' });
    if (target.is_preset) {
      return res.status(409).json({ error: '预置共享模块不可删除，请仅删除自定义模块' });
    }
    const ok = repo.deleteModule(target.id);
    if (!ok) return res.status(404).json({ error: '模块不存在' });
    res.json({ ok: true });
  });

  // ---------- Models & Adaptations ----------
  app.get('/api/models', (_req, res) => {
    res.json(repo.listModels());
  });

  app.post('/api/models', (req, res) => {
    if (!req.body?.name?.trim()) return res.status(400).json({ error: '模型或客户端名称不能为空' });
    res.json(repo.upsertModel({ ...req.body, kind: req.body.kind || 'model' }));
  });

  app.get('/api/adaptations', (req, res) => {
    const promptId = req.query.prompt_id ? String(req.query.prompt_id) : undefined;
    res.json(repo.listAdaptations(promptId));
  });

  app.post('/api/adaptations', (req, res) => {
    const parsed = AdaptationSchema.safeParse(req.body ?? {});
    if (!parsed.success) {
      return res.status(400).json({ error: parsed.error.issues[0]?.message || '适配参数校验失败' });
    }
    res.json(repo.upsertAdaptation(parsed.data));
  });

  // ---------- Evaluations ----------
  app.get('/api/evaluations', (req, res) => {
    const promptId = req.query.prompt_id ? String(req.query.prompt_id) : undefined;
    res.json(repo.listEvaluations(promptId));
  });

  app.post('/api/evaluations', (req, res) => {
    const parsed = EvaluationSchema.safeParse(req.body ?? {});
    if (!parsed.success) {
      return res.status(400).json({ error: parsed.error.issues[0]?.message || '评估参数校验失败' });
    }
    res.status(201).json(
      repo.createEvaluation({
        ...parsed.data,
        used_at: parsed.data.used_at || new Date().toISOString(),
      })
    );
  });

  // ---------- Import / Export ----------
  app.post('/api/export', (req, res) => {
    const parsed = ExportSchema.safeParse(req.body ?? {});
    if (!parsed.success) {
      return res.status(400).json({ error: '不支持的导出格式或参数' });
    }
    const { ids, format, include_all, allow_truncated } = parsed.data;
    const EXPORT_LIMIT = 2000;
    let items;
    let total = 0;
    if (include_all || !(Array.isArray(ids) && ids.length > 0)) {
      const listed = repo.listPrompts({ kind: 'all', limit: EXPORT_LIMIT });
      items = listed.items;
      total = listed.total;
    } else {
      items = ids.map((id: string) => repo.getPromptById(id)).filter((x): x is NonNullable<typeof x> => Boolean(x));
      total = items.length;
    }
    if (total > items.length && !allow_truncated) {
      return res.status(409).json({
        error: `当前记录 ${total} 条超过单次导出上限 ${EXPORT_LIMIT} 条；请分批导出或显式确认仅导出前 ${EXPORT_LIMIT} 条（allow_truncated=true）`,
        total,
        exported: items.length,
        truncated: true,
      });
    }
    const result = exportPromptsToFormat(items, format);
    res.json({ ...result, total, exported: items.length, truncated: total > items.length });
  });

  app.post('/api/import/preview', (req, res) => {
    const { content = '', format = 'json', filename } = req.body ?? {};
    const result = previewImport(repo, String(content), format, filename);
    res.json(result);
  });

  app.post('/api/import/commit', (req, res) => {
    const parsed = ImportCommitSchema.safeParse(req.body ?? {});
    if (!parsed.success) {
      return res.status(400).json({ error: parsed.error.issues[0]?.message || '导入数据格式校验失败' });
    }
    // commitImport owns the transaction: repository methods open their own
    // transactions, so an outer BEGIN would nest and fail with 500.
    const summary = commitImport(repo, parsed.data.items, parsed.data.conflict_strategy);
    res.json(summary);
  });

  // ---------- System: Integrity, Backups, Settings ----------
  // Local-only graceful stop used by stop.bat. The callback is injected only
  // by the real server entry point; isolated test apps do not expose it.
  app.post('/api/system/shutdown', (_req, res) => {
    if (typeof options.shutdownApp !== 'function') {
      return res.status(404).json({ error: '当前实例未启用停止接口' });
    }
    res.json({ ok: true, shuttingDown: true });
    setTimeout(() => options.shutdownApp?.(), 200);
  });

  // Re-open / activate the dedicated Edge app window without starting a second
  // service. Used when the user closes the window but leaves the service up.
  app.post('/api/system/window', (_req, res) => {
    if (typeof options.showAppWindow !== 'function') {
      return res.status(404).json({ error: '当前实例未启用应用窗口接口' });
    }
    try {
      const result = options.showAppWindow();
      if (result.error && !result.opened && !result.already_open) {
        return res.status(500).json({ ok: false, ...result });
      }
      res.json({ ok: true, ...result });
    } catch (err) {
      res.status(500).json({ ok: false, error: err instanceof Error ? err.message : '打开应用窗口失败' });
    }
  });

  app.get('/api/system/integrity', (_req, res) => {
    res.json(checkIntegrity(currentDb));
  });

  app.get('/api/system/backups', (_req, res) => {
    const backups = listBackups(backupDir);
    res.json(
      backups.map((b) => ({
        ...b,
        usable: validateBackupFile(b.path).valid,
        usable_count: backups.filter((x) => validateBackupFile(x.path).valid).length,
        restore_in_use: isRestoreInUse(b.filename),
      }))
    );
  });

  app.post('/api/system/backups', (req, res) => {
    try {
      const label = req.body?.label ? String(req.body.label) : 'manual';
      const info = createBackup(currentDb, dbPath, backupDir, label);
      res.status(201).json(info);
    } catch (err) {
      res.status(400).json({ error: err instanceof Error ? err.message : '备份失败' });
    }
  });

  app.delete('/api/system/backups', (req, res) => {
    const parsed = BackupDeleteSchema.safeParse(req.body ?? {});
    if (!parsed.success) {
      return res.status(400).json({ error: '请求参数无效，filenames 必须为 1～200 个非空文件名' });
    }
    // Batch semantics: verify every target first, then delete only if all are valid.
    try {
      for (const filename of parsed.data.filenames) {
        resolveDeletableBackupPath(filename, backupDir, dbPath);
      }
    } catch (err) {
      return res.status(400).json({ error: err instanceof Error ? err.message : '备份文件校验失败' });
    }
    const result = deleteBackupFiles(parsed.data.filenames, backupDir, dbPath);
    const remaining = countUsableBackups(backupDir);
    if (result.failed.length > 0) {
      return res.status(207).json({ ...result, remaining_usable: remaining });
    }
    res.json({ ...result, remaining_usable: remaining });
  });

  app.post('/api/system/backups/restore', (req, res) => {
    const release = markRestoreInUse(String(req.body?.filename || ''));
    try {
      if (dbPath === ':memory:') {
        return res.status(400).json({ error: '内存数据库不支持文件恢复' });
      }
      const filename = String(req.body?.filename || '');
      const result = restoreDatabaseFile(currentDb, dbPath, filename, backupDir);
      currentDb = result.db;
      repo = new PromptRepository(currentDb);
      if (!result.ok) {
        return res.status(400).json({ error: result.error ?? '恢复失败' });
      }
      res.json({ ok: true, message: '备份已验证并安全恢复，数据库已重新挂载。' });
    } catch (err) {
      res.status(400).json({ error: err instanceof Error ? err.message : '恢复失败' });
    } finally {
      release();
    }
  });

  app.get('/api/settings', (_req, res) => {
    res.json(repo.getSettings());
  });

  app.put('/api/settings', (req, res) => {
    const entries = Object.entries(req.body ?? {});
    for (const [k, v] of entries) {
      if (typeof k === 'string' && typeof v === 'string') {
        repo.setSetting(k, v);
      }
    }
    res.json(repo.getSettings());
  });

  // Serve built frontend in production if dist/ exists
  if (fs.existsSync(distDir)) {
    app.use(express.static(distDir));
    app.get('*', (req, res, next) => {
      if (req.path.startsWith('/api/')) return next();
      res.sendFile(path.join(distDir, 'index.html'));
    });
  }

  // Centralized JSON error handler
  app.use((err: unknown, _req: express.Request, res: express.Response, _next: express.NextFunction) => {
    if (err instanceof SyntaxError && 'body' in err) {
      return res.status(400).json({ error: '无效的 JSON 请求体' });
    }
    const message = err instanceof Error ? err.message : '服务器内部错误';
    res.status(500).json({ error: message });
  });

  return app;
}
