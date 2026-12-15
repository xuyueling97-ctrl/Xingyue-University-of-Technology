import { randomUUID } from 'node:crypto';
import type { DatabaseSync } from 'node:sqlite';
import type {
  AiModelProfile,
  Category,
  DashboardStats,
  PromptEvaluation,
  PromptModelAdaptation,
  PromptModule,
  PromptRecord,
  PromptVersion,
  TemplateVariable,
} from '../shared/types.ts';

function safeJsonParse<T>(raw: string | null | undefined, fallback: T): T {
  if (!raw) return fallback;
  try {
    return JSON.parse(raw) as T;
  } catch {
    return fallback;
  }
}

function mapPromptRow(row: Record<string, unknown>): PromptRecord {
  return {
    id: String(row.id),
    kind: (row.kind as 'prompt' | 'template') ?? 'prompt',
    is_preset: Boolean(row.is_preset),
    title: String(row.title ?? ''),
    content: String(row.content ?? ''),
    summary: String(row.summary ?? ''),
    category_id: row.category_id ? String(row.category_id) : null,
    subcategory_id: row.subcategory_id ? String(row.subcategory_id) : null,
    tags: safeJsonParse<string[]>(row.tags_json as string, []),
    target_models: safeJsonParse<string[]>(row.target_models_json as string, []),
    target_clients: safeJsonParse<string[]>(row.target_clients_json as string, []),
    current_version: String(row.current_version ?? 'v0.1.0'),
    version_status: (row.version_status as 'draft' | 'published') ?? 'draft',
    is_stable: Boolean(row.is_stable),
    is_favorite: Boolean(row.is_favorite),
    is_archived: Boolean(row.is_archived),
    needs_improvement: Boolean(row.needs_improvement),
    usage_count: Number(row.usage_count ?? 0),
    last_used_at: row.last_used_at ? String(row.last_used_at) : null,
    manual_rating: row.manual_rating !== null && row.manual_rating !== undefined ? Number(row.manual_rating) : null,
    effectiveness_note: String(row.effectiveness_note ?? ''),
    known_limitations: String(row.known_limitations ?? ''),
    related_project: String(row.related_project ?? ''),
    notes: String(row.notes ?? ''),
    variables: safeJsonParse<TemplateVariable[]>(row.variables_json as string, []),
    deleted_at: row.deleted_at ? String(row.deleted_at) : null,
    created_at: String(row.created_at),
    updated_at: String(row.updated_at),
  };
}

function mapVersionRow(row: Record<string, unknown>): PromptVersion {
  return {
    id: String(row.id),
    prompt_id: String(row.prompt_id),
    version_number: String(row.version_number),
    title: String(row.title),
    content: String(row.content),
    variables: safeJsonParse<TemplateVariable[]>(row.variables_json as string, []),
    changelog: String(row.changelog ?? ''),
    status: (row.status as 'draft' | 'published') ?? 'draft',
    is_stable: Boolean(row.is_stable),
    created_at: String(row.created_at),
  };
}

export interface ListPromptsFilter {
  kind?: 'prompt' | 'template' | 'all';
  category_id?: string;
  search?: string;
  tag?: string;
  model?: string;
  favorite?: boolean;
  archived?: boolean;
  deleted?: boolean;
  needs_improvement?: boolean;
  limit?: number;
  offset?: number;
}

export class PromptRepository {
  db: DatabaseSync;

  constructor(db: DatabaseSync) {
    this.db = db;
  }

  withTransaction<T>(fn: () => T): T {
    this.db.exec('BEGIN IMMEDIATE TRANSACTION');
    try {
      const result = fn();
      this.db.exec('COMMIT');
      return result;
    } catch (err) {
      this.db.exec('ROLLBACK');
      throw err;
    }
  }

  // ---------- Dashboard ----------
  getDashboardStats(): DashboardStats {
    const totalPrompts = (
      this.db.prepare("SELECT COUNT(*) AS c FROM prompts WHERE kind = 'prompt' AND deleted_at IS NULL").get() as { c: number }
    ).c;
    const totalTemplates = (
      this.db.prepare("SELECT COUNT(*) AS c FROM prompts WHERE kind = 'template' AND deleted_at IS NULL").get() as { c: number }
    ).c;
    const totalVersions = (this.db.prepare('SELECT COUNT(*) AS c FROM prompt_versions').get() as { c: number }).c;
    const totalEvaluations = (this.db.prepare('SELECT COUNT(*) AS c FROM prompt_evaluations').get() as { c: number }).c;

    const catRows = this.db
      .prepare(`
        SELECT p.category_id, COALESCE(c.name, '未分类') AS category_name, COUNT(*) AS count
        FROM prompts p
        LEFT JOIN categories c ON p.category_id = c.id
        WHERE p.deleted_at IS NULL
        GROUP BY p.category_id, category_name
        ORDER BY count DESC
      `)
      .all() as Array<{ category_id: string | null; category_name: string; count: number }>;

    const recentEdited = (
      this.db
        .prepare('SELECT * FROM prompts WHERE deleted_at IS NULL ORDER BY updated_at DESC LIMIT 8')
        .all() as Record<string, unknown>[]
    ).map(mapPromptRow);

    const recentUsed = (
      this.db
        .prepare('SELECT * FROM prompts WHERE deleted_at IS NULL AND last_used_at IS NOT NULL ORDER BY last_used_at DESC LIMIT 8')
        .all() as Record<string, unknown>[]
    ).map(mapPromptRow);

    const favoritePrompts = (
      this.db
        .prepare('SELECT * FROM prompts WHERE deleted_at IS NULL AND is_favorite = 1 ORDER BY updated_at DESC LIMIT 8')
        .all() as Record<string, unknown>[]
    ).map(mapPromptRow);

    const topTemplates = (
      this.db
        .prepare("SELECT * FROM prompts WHERE kind = 'template' AND deleted_at IS NULL AND usage_count > 0 ORDER BY usage_count DESC, updated_at DESC LIMIT 8")
        .all() as Record<string, unknown>[]
    ).map(mapPromptRow);

    const needsImprovement = (
      this.db
        .prepare('SELECT * FROM prompts WHERE deleted_at IS NULL AND needs_improvement = 1 ORDER BY updated_at DESC LIMIT 8')
        .all() as Record<string, unknown>[]
    ).map(mapPromptRow);

    return {
      total_prompts: totalPrompts,
      total_templates: totalTemplates,
      total_versions: totalVersions,
      total_evaluations: totalEvaluations,
      category_stats: catRows,
      recent_edited: recentEdited,
      recent_used: recentUsed,
      favorite_prompts: favoritePrompts,
      top_templates: topTemplates,
      needs_improvement_prompts: needsImprovement,
    };
  }

  // ---------- Prompts & Templates ----------
  listPrompts(filter: ListPromptsFilter = {}): { items: PromptRecord[]; total: number } {
    const conditions: string[] = [];
    const params: Array<string | number> = [];

    if (filter.deleted) {
      conditions.push('deleted_at IS NOT NULL');
    } else {
      conditions.push('deleted_at IS NULL');
    }

    if (filter.kind && filter.kind !== 'all') {
      conditions.push('kind = ?');
      params.push(filter.kind);
    }

    if (filter.category_id) {
      conditions.push('(category_id = ? OR subcategory_id = ?)');
      params.push(filter.category_id, filter.category_id);
    }

    if (filter.favorite !== undefined) {
      conditions.push('is_favorite = ?');
      params.push(filter.favorite ? 1 : 0);
    }

    if (filter.archived !== undefined) {
      conditions.push('is_archived = ?');
      params.push(filter.archived ? 1 : 0);
    }

    if (filter.needs_improvement !== undefined) {
      conditions.push('needs_improvement = ?');
      params.push(filter.needs_improvement ? 1 : 0);
    }

    if (filter.search && filter.search.trim()) {
      const q = `%${filter.search.trim()}%`;
      conditions.push('(title LIKE ? OR summary LIKE ? OR content LIKE ? OR tags_json LIKE ? OR related_project LIKE ?)');
      params.push(q, q, q, q, q);
    }

    if (filter.tag && filter.tag.trim()) {
      conditions.push('tags_json LIKE ?');
      params.push(`%"${filter.tag.trim()}"%`);
    }

    if (filter.model && filter.model.trim()) {
      conditions.push('(target_models_json LIKE ? OR target_clients_json LIKE ?)');
      const m = `%"${filter.model.trim()}"%`;
      params.push(m, m);
    }

    const whereClause = conditions.length > 0 ? `WHERE ${conditions.join(' AND ')}` : '';
    const totalRow = this.db
      .prepare(`SELECT COUNT(*) AS c FROM prompts ${whereClause}`)
      .get(...params) as { c: number };

    const limit = Math.min(Math.max(filter.limit ?? 200, 1), 2000);
    const offset = Math.max(filter.offset ?? 0, 0);

    const rows = this.db
      .prepare(`SELECT * FROM prompts ${whereClause} ORDER BY is_favorite DESC, updated_at DESC LIMIT ? OFFSET ?`)
      .all(...params, limit, offset) as Record<string, unknown>[];

    return {
      items: rows.map(mapPromptRow),
      total: totalRow.c,
    };
  }

  getPromptById(id: string): PromptRecord | null {
    const row = this.db.prepare('SELECT * FROM prompts WHERE id = ?').get(id) as Record<string, unknown> | undefined;
    return row ? mapPromptRow(row) : null;
  }

  createPrompt(input: Partial<PromptRecord> & { title: string; content: string }): PromptRecord {
    return this.withTransaction(() => this.createPromptInTransaction(input));
  }

  /** Internal helper: caller owns the surrounding transaction. */
  createPromptInTransaction(input: Partial<PromptRecord> & { title: string; content: string }): PromptRecord {
    const now = new Date().toISOString();
    const id = input.id || randomUUID();
    const version = input.current_version || 'v0.1.0';
    const versionStatus = input.version_status || 'draft';
    const variablesJson = JSON.stringify(input.variables ?? []);
    this.db
      .prepare(`
          INSERT INTO prompts (
            id, kind, is_preset, title, content, summary, category_id, subcategory_id,
            tags_json, target_models_json, target_clients_json, current_version,
            version_status, is_stable, is_favorite, is_archived, needs_improvement,
            usage_count, last_used_at, manual_rating, effectiveness_note, known_limitations,
            related_project, notes, variables_json, deleted_at, created_at, updated_at
          ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)
        `)
        .run(
          id,
          input.kind ?? 'prompt',
          input.is_preset ? 1 : 0,
          input.title,
          input.content,
          input.summary ?? '',
          input.category_id ?? null,
          input.subcategory_id ?? null,
          JSON.stringify(input.tags ?? []),
          JSON.stringify(input.target_models ?? []),
          JSON.stringify(input.target_clients ?? []),
          version,
          versionStatus,
          input.is_stable ? 1 : 0,
          input.is_favorite ? 1 : 0,
          input.is_archived ? 1 : 0,
          input.needs_improvement ? 1 : 0,
          input.usage_count ?? 0,
          input.last_used_at ?? null,
          input.manual_rating ?? null,
          input.effectiveness_note ?? '',
          input.known_limitations ?? '',
          input.related_project ?? '',
          input.notes ?? '',
          variablesJson,
          now,
          now
        );

      this.db
        .prepare(`
          INSERT INTO prompt_versions (
            id, prompt_id, version_number, title, content, variables_json, changelog, status, is_stable, created_at
          ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        `)
        .run(
          randomUUID(),
          id,
          version,
          input.title,
          input.content,
          variablesJson,
          '初始创建版本',
          versionStatus,
          input.is_stable ? 1 : 0,
          now
        );

    return this.getPromptById(id)!;
  }

  updatePrompt(id: string, patch: Partial<PromptRecord>): PromptRecord | null {
    const existing = this.getPromptById(id);
    if (!existing) return null;

    const now = new Date().toISOString();
    const updated: PromptRecord = {
      ...existing,
      ...patch,
      id: existing.id,
      created_at: existing.created_at,
      updated_at: now,
    };

    this.db
      .prepare(`
        UPDATE prompts SET
          kind = ?, title = ?, content = ?, summary = ?, category_id = ?, subcategory_id = ?,
          tags_json = ?, target_models_json = ?, target_clients_json = ?,
          current_version = ?, version_status = ?, is_stable = ?,
          is_favorite = ?, is_archived = ?, needs_improvement = ?,
          usage_count = ?, last_used_at = ?, manual_rating = ?,
          effectiveness_note = ?, known_limitations = ?, related_project = ?,
          notes = ?, variables_json = ?, updated_at = ?
        WHERE id = ?
      `)
      .run(
        updated.kind,
        updated.title,
        updated.content,
        updated.summary,
        updated.category_id,
        updated.subcategory_id,
        JSON.stringify(updated.tags),
        JSON.stringify(updated.target_models),
        JSON.stringify(updated.target_clients),
        updated.current_version,
        updated.version_status,
        updated.is_stable ? 1 : 0,
        updated.is_favorite ? 1 : 0,
        updated.is_archived ? 1 : 0,
        updated.needs_improvement ? 1 : 0,
        updated.usage_count,
        updated.last_used_at,
        updated.manual_rating,
        updated.effectiveness_note,
        updated.known_limitations,
        updated.related_project,
        updated.notes,
        JSON.stringify(updated.variables),
        now,
        id
      );

    return this.getPromptById(id);
  }

  duplicatePrompt(id: string): PromptRecord | null {
    const existing = this.getPromptById(id);
    if (!existing) return null;
    return this.createPrompt({
      ...existing,
      id: undefined,
      is_preset: false,
      title: `${existing.title}（副本）`,
      usage_count: 0,
      last_used_at: null,
      manual_rating: null,
      effectiveness_note: '',
      current_version: 'v0.1.0',
      version_status: 'draft',
      is_stable: false,
    });
  }

  softDeletePrompt(id: string): boolean {
    const now = new Date().toISOString();
    const info = this.db.prepare('UPDATE prompts SET deleted_at = ?, updated_at = ? WHERE id = ? AND deleted_at IS NULL AND is_preset = 0').run(now, now, id);
    return info.changes > 0;
  }

  restoreDeletedPrompt(id: string): boolean {
    const now = new Date().toISOString();
    const info = this.db.prepare('UPDATE prompts SET deleted_at = NULL, updated_at = ? WHERE id = ? AND deleted_at IS NOT NULL').run(now, id);
    return info.changes > 0;
  }

  hardDeletePrompt(id: string): boolean {
    const info = this.db.prepare('DELETE FROM prompts WHERE id = ? AND deleted_at IS NOT NULL').run(id);
    return info.changes > 0;
  }

  recordUsage(id: string): PromptRecord | null {
    const now = new Date().toISOString();
    this.db
      .prepare('UPDATE prompts SET usage_count = usage_count + 1, last_used_at = ?, updated_at = ? WHERE id = ?')
      .run(now, now, id);
    return this.getPromptById(id);
  }

  // ---------- Versions ----------
  listVersions(promptId: string): PromptVersion[] {
    const rows = this.db
      .prepare('SELECT * FROM prompt_versions WHERE prompt_id = ? ORDER BY created_at DESC')
      .all(promptId) as Record<string, unknown>[];
    return rows.map(mapVersionRow);
  }

  private nextVersionNumber(promptId: string): string {
    const rows = this.db
      .prepare('SELECT version_number FROM prompt_versions WHERE prompt_id = ?')
      .all(promptId) as Array<{ version_number: string }>;
    const existing = new Set(rows.map((r) => r.version_number));
    let n = rows.length + 1;
    while (existing.has(`v0.${n}.0`)) {
      n++;
    }
    return `v0.${n}.0`;
  }

  createVersionSnapshot(
    promptId: string,
    opts: { version_number?: string; changelog?: string; status?: 'draft' | 'published'; is_stable?: boolean }
  ): PromptVersion | null {
    const prompt = this.getPromptById(promptId);
    if (!prompt) return null;

    const versionNumber = opts.version_number?.trim() || this.nextVersionNumber(promptId);
    const status = opts.status ?? prompt.version_status;
    const isStable = opts.is_stable ?? false;
    const now = new Date().toISOString();
    const verId = randomUUID();

    this.db.exec('BEGIN TRANSACTION');
    try {
      this.db
        .prepare(`
          INSERT INTO prompt_versions (
            id, prompt_id, version_number, title, content, variables_json, changelog, status, is_stable, created_at
          ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        `)
        .run(
          verId,
          promptId,
          versionNumber,
          prompt.title,
          prompt.content,
          JSON.stringify(prompt.variables),
          opts.changelog ?? '手动创建版本快照',
          status,
          isStable ? 1 : 0,
          now
        );

      this.db
        .prepare('UPDATE prompts SET current_version = ?, version_status = ?, is_stable = ?, updated_at = ? WHERE id = ?')
        .run(versionNumber, status, isStable ? 1 : 0, now, promptId);

      this.db.exec('COMMIT');
    } catch (err) {
      this.db.exec('ROLLBACK');
      throw err;
    }

    const row = this.db.prepare('SELECT * FROM prompt_versions WHERE id = ?').get(verId) as Record<string, unknown>;
    return mapVersionRow(row);
  }

  restoreVersion(promptId: string, versionId: string): { prompt: PromptRecord; newVersion: PromptVersion } | null {
    const prompt = this.getPromptById(promptId);
    if (!prompt || prompt.deleted_at) return null;

    const verRow = this.db
      .prepare('SELECT * FROM prompt_versions WHERE id = ? AND prompt_id = ?')
      .get(versionId, promptId) as Record<string, unknown> | undefined;
    if (!verRow) return null;

    const targetVer = mapVersionRow(verRow);
    const newVersionNumber = this.nextVersionNumber(promptId);
    const now = new Date().toISOString();
    const newVerId = randomUUID();

    // Non-destructive restore: updates current prompt AND inserts a brand-new version record
    this.db.exec('BEGIN TRANSACTION');
    try {
      this.db
        .prepare(`
          UPDATE prompts SET
            title = ?, content = ?, variables_json = ?,
            current_version = ?, version_status = ?, is_stable = ?, updated_at = ?
          WHERE id = ?
        `)
        .run(
          targetVer.title,
          targetVer.content,
          JSON.stringify(targetVer.variables),
          newVersionNumber,
          targetVer.status,
          targetVer.is_stable ? 1 : 0,
          now,
          promptId
        );

      this.db
        .prepare(`
          INSERT INTO prompt_versions (
            id, prompt_id, version_number, title, content, variables_json, changelog, status, is_stable, created_at
          ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        `)
        .run(
          newVerId,
          promptId,
          newVersionNumber,
          targetVer.title,
          targetVer.content,
          JSON.stringify(targetVer.variables),
          `从历史版本 ${targetVer.version_number} 恢复生成`,
          targetVer.status,
          targetVer.is_stable ? 1 : 0,
          now
        );

      this.db.exec('COMMIT');
    } catch (err) {
      this.db.exec('ROLLBACK');
      throw err;
    }

    const newVerRow = this.db.prepare('SELECT * FROM prompt_versions WHERE id = ?').get(newVerId) as Record<string, unknown>;
    return {
      prompt: this.getPromptById(promptId)!,
      newVersion: mapVersionRow(newVerRow),
    };
  }

  // ---------- Categories ----------
  listCategories(): Category[] {
    const rows = this.db.prepare('SELECT * FROM categories ORDER BY sort_order ASC, name ASC').all() as Record<string, unknown>[];
    return rows.map((r) => ({
      id: String(r.id),
      name: String(r.name),
      parent_id: r.parent_id ? String(r.parent_id) : null,
      is_preset: Boolean(r.is_preset),
      sort_order: Number(r.sort_order ?? 0),
      description: String(r.description ?? ''),
    }));
  }

  createCategory(input: { name: string; parent_id?: string | null; description?: string }): Category {
    const id = `cat-${randomUUID().slice(0, 8)}`;
    const maxOrder = (this.db.prepare('SELECT COALESCE(MAX(sort_order), 0) AS m FROM categories').get() as { m: number }).m;
    this.db
      .prepare('INSERT INTO categories (id, name, parent_id, is_preset, sort_order, description) VALUES (?, ?, ?, 0, ?, ?)')
      .run(id, input.name, input.parent_id ?? null, maxOrder + 1, input.description ?? '');
    return this.listCategories().find((c) => c.id === id)!;
  }

  updateCategory(id: string, patch: { name?: string; parent_id?: string | null; description?: string }): Category | null {
    const existing = this.listCategories().find((c) => c.id === id);
    if (!existing) return null;
    this.db
      .prepare('UPDATE categories SET name = ?, parent_id = ?, description = ? WHERE id = ?')
      .run(patch.name ?? existing.name, patch.parent_id !== undefined ? patch.parent_id : existing.parent_id, patch.description ?? existing.description, id);
    return this.listCategories().find((c) => c.id === id) ?? null;
  }

  deleteCategory(id: string): boolean {
    const info = this.db.prepare('DELETE FROM categories WHERE id = ?').run(id);
    return info.changes > 0;
  }

  // ---------- Modules ----------
  listModules(): PromptModule[] {
    const rows = this.db.prepare('SELECT * FROM prompt_modules ORDER BY sort_order ASC, name ASC').all() as Record<string, unknown>[];
    return rows.map((r) => ({
      id: String(r.id),
      name: String(r.name),
      module_type: String(r.module_type),
      content: String(r.content),
      description: String(r.description ?? ''),
      is_preset: Boolean(r.is_preset),
      sort_order: Number(r.sort_order ?? 0),
      created_at: String(r.created_at),
      updated_at: String(r.updated_at),
    }));
  }

  createModule(input: { name: string; module_type: string; content: string; description?: string }): PromptModule {
    const id = `mod-${randomUUID().slice(0, 8)}`;
    const now = new Date().toISOString();
    const maxOrder = (this.db.prepare('SELECT COALESCE(MAX(sort_order), 0) AS m FROM prompt_modules').get() as { m: number }).m;
    this.db
      .prepare(
        'INSERT INTO prompt_modules (id, name, module_type, content, description, is_preset, sort_order, created_at, updated_at) VALUES (?, ?, ?, ?, ?, 0, ?, ?, ?)'
      )
      .run(id, input.name, input.module_type, input.content, input.description ?? '', maxOrder + 1, now, now);
    return this.listModules().find((m) => m.id === id)!;
  }

  updateModule(id: string, patch: Partial<PromptModule>): PromptModule | null {
    const existing = this.listModules().find((m) => m.id === id);
    if (!existing) return null;
    const now = new Date().toISOString();
    this.db
      .prepare('UPDATE prompt_modules SET name = ?, module_type = ?, content = ?, description = ?, updated_at = ? WHERE id = ?')
      .run(
        patch.name ?? existing.name,
        patch.module_type ?? existing.module_type,
        patch.content ?? existing.content,
        patch.description ?? existing.description,
        now,
        id
      );
    return this.listModules().find((m) => m.id === id) ?? null;
  }

  deleteModule(id: string): boolean {
    const info = this.db.prepare('DELETE FROM prompt_modules WHERE id = ? AND is_preset = 0').run(id);
    return info.changes > 0;
  }

  // ---------- AI Models & Adaptations ----------
  listModels(): AiModelProfile[] {
    const rows = this.db.prepare('SELECT * FROM ai_models ORDER BY is_preset DESC, kind ASC, name ASC').all() as Record<string, unknown>[];
    return rows.map((r) => ({
      id: String(r.id),
      name: String(r.name),
      kind: (r.kind as 'model' | 'client') ?? 'model',
      characteristics: String(r.characteristics ?? ''),
      suitable_tasks: String(r.suitable_tasks ?? ''),
      prompt_tips: String(r.prompt_tips ?? ''),
      actual_performance: String(r.actual_performance ?? ''),
      is_preset: Boolean(r.is_preset),
      created_at: String(r.created_at),
      updated_at: String(r.updated_at),
    }));
  }

  upsertModel(input: Partial<AiModelProfile> & { name: string; kind: 'model' | 'client' }): AiModelProfile {
    const now = new Date().toISOString();
    const id = input.id || `m-${randomUUID().slice(0, 8)}`;
    const existing = input.id ? this.listModels().find((m) => m.id === input.id) : this.listModels().find((m) => m.name === input.name);

    if (existing) {
      this.db
        .prepare(
          'UPDATE ai_models SET name = ?, kind = ?, characteristics = ?, suitable_tasks = ?, prompt_tips = ?, actual_performance = ?, updated_at = ? WHERE id = ?'
        )
        .run(
          input.name,
          input.kind,
          input.characteristics ?? existing.characteristics,
          input.suitable_tasks ?? existing.suitable_tasks,
          input.prompt_tips ?? existing.prompt_tips,
          input.actual_performance ?? existing.actual_performance,
          now,
          existing.id
        );
      return this.listModels().find((m) => m.id === existing.id)!;
    }

    this.db
      .prepare(
        'INSERT INTO ai_models (id, name, kind, characteristics, suitable_tasks, prompt_tips, actual_performance, is_preset, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)'
      )
      .run(
        id,
        input.name,
        input.kind,
        input.characteristics ?? '',
        input.suitable_tasks ?? '',
        input.prompt_tips ?? '',
        input.actual_performance ?? '',
        now,
        now
      );
    return this.listModels().find((m) => m.id === id)!;
  }

  listAdaptations(promptId?: string): PromptModelAdaptation[] {
    const rows = promptId
      ? (this.db.prepare('SELECT * FROM prompt_model_adaptations WHERE prompt_id = ? ORDER BY updated_at DESC').all(promptId) as Record<string, unknown>[])
      : (this.db.prepare('SELECT * FROM prompt_model_adaptations ORDER BY updated_at DESC').all() as Record<string, unknown>[]);
    return rows.map((r) => ({
      id: String(r.id),
      prompt_id: String(r.prompt_id),
      model_id: String(r.model_id),
      model_name: String(r.model_name),
      adapted_content: String(r.adapted_content ?? ''),
      adjustment_notes: String(r.adjustment_notes ?? ''),
      performance_notes: String(r.performance_notes ?? ''),
      updated_at: String(r.updated_at),
    }));
  }

  upsertAdaptation(input: {
    prompt_id: string;
    model_id: string;
    model_name: string;
    adapted_content: string;
    adjustment_notes?: string;
    performance_notes?: string;
  }): PromptModelAdaptation {
    const now = new Date().toISOString();
    const id = randomUUID();
    this.db
      .prepare(`
        INSERT INTO prompt_model_adaptations (id, prompt_id, model_id, model_name, adapted_content, adjustment_notes, performance_notes, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(prompt_id, model_id) DO UPDATE SET
          model_name = excluded.model_name,
          adapted_content = excluded.adapted_content,
          adjustment_notes = excluded.adjustment_notes,
          performance_notes = excluded.performance_notes,
          updated_at = excluded.updated_at
      `)
      .run(
        id,
        input.prompt_id,
        input.model_id,
        input.model_name,
        input.adapted_content,
        input.adjustment_notes ?? '',
        input.performance_notes ?? '',
        now
      );
    return this.listAdaptations(input.prompt_id).find((a) => a.model_id === input.model_id)!;
  }

  // ---------- Evaluations ----------
  listEvaluations(promptId?: string): PromptEvaluation[] {
    const rows = promptId
      ? (this.db.prepare('SELECT * FROM prompt_evaluations WHERE prompt_id = ? ORDER BY used_at DESC').all(promptId) as Record<string, unknown>[])
      : (this.db.prepare('SELECT * FROM prompt_evaluations ORDER BY used_at DESC LIMIT 200').all() as Record<string, unknown>[]);
    return rows.map((r) => ({
      id: String(r.id),
      prompt_id: String(r.prompt_id),
      used_at: String(r.used_at),
      model_name: String(r.model_name ?? ''),
      version_number: String(r.version_number ?? ''),
      project_name: String(r.project_name ?? ''),
      task_completed: Boolean(r.task_completed),
      instruction_following: (r.instruction_following as PromptEvaluation['instruction_following']) ?? 'good',
      output_quality: (r.output_quality as PromptEvaluation['output_quality']) ?? 'good',
      needs_rework: Boolean(r.needs_rework),
      rating: Number(r.rating ?? 4),
      review_notes: String(r.review_notes ?? ''),
      improvement_suggestions: String(r.improvement_suggestions ?? ''),
      created_at: String(r.created_at),
    }));
  }

  createEvaluation(input: Omit<PromptEvaluation, 'id' | 'created_at'>): PromptEvaluation {
    const id = randomUUID();
    const now = new Date().toISOString();

    this.db.exec('BEGIN TRANSACTION');
    try {
      this.db
        .prepare(`
          INSERT INTO prompt_evaluations (
            id, prompt_id, used_at, model_name, version_number, project_name,
            task_completed, instruction_following, output_quality, needs_rework,
            rating, review_notes, improvement_suggestions, created_at
          ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        `)
        .run(
          id,
          input.prompt_id,
          input.used_at || now,
          input.model_name,
          input.version_number,
          input.project_name,
          input.task_completed ? 1 : 0,
          input.instruction_following,
          input.output_quality,
          input.needs_rework ? 1 : 0,
          input.rating,
          input.review_notes,
          input.improvement_suggestions,
          now
        );

      // Recalculate real average rating & increment usage_count for the prompt
      const avgRow = this.db
        .prepare('SELECT AVG(rating) AS avg_rating FROM prompt_evaluations WHERE prompt_id = ?')
        .get(input.prompt_id) as { avg_rating: number | null };

      this.db
        .prepare(`
          UPDATE prompts SET
            usage_count = usage_count + 1,
            last_used_at = ?,
            manual_rating = ?,
            updated_at = ?
          WHERE id = ?
        `)
        .run(input.used_at || now, avgRow?.avg_rating ? Number(avgRow.avg_rating.toFixed(1)) : input.rating, now, input.prompt_id);

      this.db.exec('COMMIT');
    } catch (err) {
      this.db.exec('ROLLBACK');
      throw err;
    }

    return this.listEvaluations(input.prompt_id).find((e) => e.id === id)!;
  }

  // ---------- Settings ----------
  getSettings(): Record<string, string> {
    const rows = this.db.prepare('SELECT key, value FROM app_settings').all() as Array<{ key: string; value: string }>;
    const out: Record<string, string> = {};
    for (const r of rows) {
      out[r.key] = r.value;
    }
    return out;
  }

  setSetting(key: string, value: string): void {
    this.db.prepare('INSERT OR REPLACE INTO app_settings (key, value) VALUES (?, ?)').run(key, value);
  }
}
