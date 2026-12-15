import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import type { Server } from 'node:http';
import { openDatabase } from '../server/db.ts';
import { seedDatabaseIfNeeded } from '../server/seedData.ts';
import { createApp } from '../server/app.ts';
import type { ImportPreviewItem } from '../server/importExport.ts';

describe('Import Commit HTTP Integration (Isolated DB, port 3806)', () => {
  let tmpDir: string;
  let db: ReturnType<typeof openDatabase>;
  let server: Server;
  let baseUrl: string;

  function commit(items: ImportPreviewItem[], conflictStrategy: 'skip' | 'overwrite' | 'keep_both' = 'skip') {
    return fetch(`${baseUrl}/api/import/commit`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ items, conflict_strategy: conflictStrategy }),
    });
  }

  function item(overrides: Partial<ImportPreviewItem> & { title: string }): ImportPreviewItem {
    return {
      title: overrides.title,
      kind: overrides.kind ?? 'prompt',
      content: overrides.content ?? '测试内容',
      summary: overrides.summary ?? '',
      tags: overrides.tags ?? [],
      variables: overrides.variables ?? [],
      category_id: overrides.category_id ?? null,
      related_project: overrides.related_project ?? '',
      conflict_with_id: overrides.conflict_with_id ?? null,
      conflict_reason: overrides.conflict_reason ?? null,
    };
  }

  beforeAll(async () => {
    tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'apm-import-'));
    const dbPath = path.join(tmpDir, 'import.db');
    const backupDir = path.join(tmpDir, 'backups');
    db = openDatabase(dbPath);
    seedDatabaseIfNeeded(db);
    const app = createApp(db, { dbPath, backupDir });
    await new Promise<void>((resolve) => {
      server = app.listen(3806, '127.0.0.1', () => resolve());
    });
    baseUrl = 'http://127.0.0.1:3806';
  });

  afterAll(async () => {
    await new Promise<void>((resolve) => server.close(() => resolve()));
    try {
      db.close();
    } catch {
      // ignore
    }
    fs.rmSync(tmpDir, { recursive: true, force: true });
  });

  it('imports two prompts over HTTP and persists records plus version rows', async () => {
    const res = await commit([
      item({ title: '导入成功测试-A', content: '第一条内容' }),
      item({ title: '导入成功测试-B', content: '第二条内容', kind: 'template' }),
    ]);
    expect(res.status).toBe(200);
    expect(await res.json()).toEqual({ created: 2, updated: 0, skipped: 0 });

    const list = await fetch(`${baseUrl}/api/prompts?kind=all&limit=2000`).then((r) => r.json());
    const a = list.items.find((p: { title: string }) => p.title === '导入成功测试-A');
    const b = list.items.find((p: { title: string }) => p.title === '导入成功测试-B');
    expect(a).toBeTruthy();
    expect(b).toBeTruthy();
    expect(b.kind).toBe('template');

    const versionsA = await fetch(`${baseUrl}/api/prompts/${a.id}/versions`).then((r) => r.json());
    const versionsB = await fetch(`${baseUrl}/api/prompts/${b.id}/versions`).then((r) => r.json());
    expect(versionsA.length).toBeGreaterThanOrEqual(1);
    expect(versionsB.length).toBeGreaterThanOrEqual(1);
    expect(versionsA.some((v: { content: string }) => v.content === '第一条内容')).toBe(true);
  });

  it('skip: re-importing the same title/content creates no duplicates', async () => {
    const conflictWithId = db
      .prepare('SELECT id FROM prompts WHERE title = ? AND deleted_at IS NULL')
      .get('导入成功测试-A') as { id: string };
    const res = await commit(
      [
        item({
          title: '导入成功测试-A',
          content: '第一条内容',
          conflict_with_id: conflictWithId.id,
          conflict_reason: '已存在同类提示词',
        }),
      ],
      'skip'
    );
    expect(res.status).toBe(200);
    expect(await res.json()).toEqual({ created: 0, updated: 0, skipped: 1 });

    const rows = db.prepare("SELECT COUNT(*) AS c FROM prompts WHERE title = '导入成功测试-A'").get() as { c: number };
    expect(rows.c).toBe(1);
  });

  it('overwrite: updates the original record and writes the auto-snapshot version', async () => {
    const existing = db
      .prepare('SELECT id, content FROM prompts WHERE title = ? AND deleted_at IS NULL')
      .get('导入成功测试-A') as { id: string; content: string };
    const versionsBefore = db.prepare('SELECT COUNT(*) AS c FROM prompt_versions WHERE prompt_id = ?').get(existing.id) as {
      c: number;
    };

    const res = await commit(
      [
        item({
          title: '导入成功测试-A',
          content: '覆盖后的新内容',
          conflict_with_id: existing.id,
          conflict_reason: '已存在同类提示词',
        }),
      ],
      'overwrite'
    );
    expect(res.status).toBe(200);
    expect(await res.json()).toEqual({ created: 0, updated: 1, skipped: 0 });

    const updated = db.prepare('SELECT content FROM prompts WHERE id = ?').get(existing.id) as { content: string };
    expect(updated.content).toBe('覆盖后的新内容');

    const versionsAfter = db.prepare('SELECT * FROM prompt_versions WHERE prompt_id = ?').all(existing.id) as Array<{
      content: string;
      changelog: string;
    }>;
    expect(versionsAfter.length).toBe(versionsBefore.c + 1);
    const snapshot = versionsAfter.find((v) => v.changelog === '导入覆盖前自动快照');
    expect(snapshot).toBeTruthy();
    expect(snapshot!.content).toBe(existing.content);
  });

  it('keep_both: creates a copy with the （导入） suffix', async () => {
    const existing = db
      .prepare('SELECT id FROM prompts WHERE title = ? AND deleted_at IS NULL')
      .get('导入成功测试-A') as { id: string };
    const before = (db.prepare('SELECT COUNT(*) AS c FROM prompts').get() as { c: number }).c;

    const res = await commit(
      [
        item({
          title: '导入成功测试-A',
          content: '第一条内容',
          conflict_with_id: existing.id,
          conflict_reason: '已存在同类提示词',
        }),
      ],
      'keep_both'
    );
    expect(res.status).toBe(200);
    expect(await res.json()).toEqual({ created: 1, updated: 0, skipped: 0 });

    const after = (db.prepare('SELECT COUNT(*) AS c FROM prompts').get() as { c: number }).c;
    expect(after).toBe(before + 1);
    const copy = db.prepare("SELECT * FROM prompts WHERE title = '导入成功测试-A（导入）'").get() as
      | { id: string; content: string }
      | undefined;
    expect(copy).toBeTruthy();
    expect(copy!.id).not.toBe(existing.id);
    expect(copy!.content).toBe('第一条内容');
  });

  it('rolls back the whole batch on a mid-batch SQL failure, including versions', async () => {
    // Deterministic failure injection: a temp-DB trigger aborts INSERT of the
    // specially marked second item, so no source code needs to be patched.
    db.exec(`
      CREATE TRIGGER fail_mid_import BEFORE INSERT ON prompts
      WHEN NEW.title = '回滚测试-B'
      BEGIN
        SELECT RAISE(ABORT, 'injected mid-import failure');
      END;
    `);
    const promptCountBefore = (db.prepare('SELECT COUNT(*) AS c FROM prompts').get() as { c: number }).c;
    const versionCountBefore = (db.prepare('SELECT COUNT(*) AS c FROM prompt_versions').get() as { c: number }).c;

    try {
      const res = await commit([
        item({ title: '回滚测试-A', content: '应在回滚后消失' }),
        item({ title: '回滚测试-B', content: '触发失败' }),
        item({ title: '回滚测试-C', content: '同样不应落库' }),
      ]);
      // Express converts the thrown error into a 500 with the injected message.
      expect(res.status).toBe(500);
    } finally {
      db.exec('DROP TRIGGER fail_mid_import');
    }

    const promptCountAfter = (db.prepare('SELECT COUNT(*) AS c FROM prompts').get() as { c: number }).c;
    const versionCountAfter = (db.prepare('SELECT COUNT(*) AS c FROM prompt_versions').get() as { c: number }).c;
    expect(promptCountAfter).toBe(promptCountBefore);
    expect(versionCountAfter).toBe(versionCountBefore);
    for (const title of ['回滚测试-A', '回滚测试-B', '回滚测试-C']) {
      const row = db.prepare('SELECT id FROM prompts WHERE title = ?').get(title);
      expect(row).toBeUndefined();
    }
    const integrity = await fetch(`${baseUrl}/api/system/integrity`).then((r) => r.json());
    expect(integrity.ok).toBe(true);
    expect(integrity.orphan_versions).toBe(0);
  });

  it('keeps the DB connection usable and allows a normal create after a failed import', async () => {
    const health = await fetch(`${baseUrl}/api/health`);
    expect(health.status).toBe(200);
    expect((await health.json()).ok).toBe(true);

    const created = await fetch(`${baseUrl}/api/prompts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: '导入失败后恢复测试', content: '连接仍然可用' }),
    });
    expect(created.status).toBe(201);
    const saved = await created.json();
    expect(saved.id).toBeTruthy();
    expect(saved.title).toBe('导入失败后恢复测试');

    const fetched = await fetch(`${baseUrl}/api/prompts/${saved.id}`);
    expect(fetched.status).toBe(200);

    const integrity = await fetch(`${baseUrl}/api/system/integrity`).then((r) => r.json());
    expect(integrity.ok).toBe(true);
  });
});
