import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { openDatabase } from '../server/db.ts';
import { seedDatabaseIfNeeded } from '../server/seedData.ts';
import { PromptRepository } from '../server/repository.ts';

describe('Performance Benchmark (1000+ Prompts, 100+ Templates, 2000+ Versions)', () => {
  let tmpDir: string;
  let db: ReturnType<typeof openDatabase>;
  let repo: PromptRepository;

  beforeAll(() => {
    tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'apm-perf-'));
    const dbPath = path.join(tmpDir, 'perf.db');
    db = openDatabase(dbPath);
    seedDatabaseIfNeeded(db);
    repo = new PromptRepository(db);

    const now = new Date().toISOString();
    db.exec('BEGIN TRANSACTION');
    const insPrompt = db.prepare(`
      INSERT INTO prompts (
        id, kind, is_preset, title, content, summary, category_id, subcategory_id,
        tags_json, target_models_json, target_clients_json, current_version,
        version_status, is_stable, is_favorite, is_archived, needs_improvement,
        usage_count, last_used_at, manual_rating, effectiveness_note, known_limitations,
        related_project, notes, variables_json, deleted_at, created_at, updated_at
      ) VALUES (?, ?, 0, ?, ?, ?, 'cat-dev', NULL, '["压测","性能"]', '["Gemini"]', '["Google Antigravity"]',
        'v0.1.0', 'published', 1, 0, 0, 0, 0, NULL, NULL, '', '', 'PerfProject', '', '[]', NULL, ?, ?)
    `);
    const insVer = db.prepare(`
      INSERT INTO prompt_versions (id, prompt_id, version_number, title, content, variables_json, changelog, status, is_stable, created_at)
      VALUES (?, ?, 'v0.1.0', ?, ?, '[]', 'perf seed', 'published', 1, ?)
    `);

    for (let i = 0; i < 1000; i++) {
      const id = `perf-p-${i}`;
      const title = `压测提示词 #${i} - 代码审计与架构重构`;
      const content = `# ${title}\n\n这是第 ${i} 条性能压测提示词正文，包含多段规范说明与验收标准。`;
      insPrompt.run(id, 'prompt', title, content, `摘要 ${i}`, now, now);
      insVer.run(`perf-v-${i}-1`, id, title, content, now);
      insVer.run(`perf-v-${i}-2`, id, title, content + '\n补充', now);
    }

    for (let j = 0; j < 100; j++) {
      const id = `perf-t-${j}`;
      const title = `压测模板 #${j}`;
      insPrompt.run(id, 'template', title, '项目：{{project_name}}', `模板摘要 ${j}`, now, now);
    }
    db.exec('COMMIT');
  });

  afterAll(() => {
    try {
      db.close();
    } catch {
      // ignore
    }
    fs.rmSync(tmpDir, { recursive: true, force: true });
  });

  it('queries dashboard stats and searches 1100+ records in under 150ms', () => {
    const t0 = performance.now();
    const stats = repo.getDashboardStats();
    const t1 = performance.now();
    const searchRes = repo.listPrompts({ search: '代码审计', limit: 100 });
    const t2 = performance.now();

    expect(stats.total_prompts).toBe(1000);
    expect(stats.total_templates).toBe(115); // 15 preset + 100 perf
    expect(stats.total_versions).toBeGreaterThanOrEqual(2000);
    expect(searchRes.total).toBe(1001); // 1000 perf prompts + 1 preset template ('全面代码审计')

    const dashboardMs = t1 - t0;
    const searchMs = t2 - t1;
    console.log(`[Perf] Dashboard: ${dashboardMs.toFixed(2)}ms | Search 1000 records: ${searchMs.toFixed(2)}ms`);

    expect(dashboardMs).toBeLessThan(150);
    expect(searchMs).toBeLessThan(150);
  });
});
