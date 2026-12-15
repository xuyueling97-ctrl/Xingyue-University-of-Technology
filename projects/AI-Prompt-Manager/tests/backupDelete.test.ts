import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import type { Server } from 'node:http';
import { createApp } from '../server/app.ts';
import { markRestoreInUse, openDatabase } from '../server/db.ts';
import { seedDatabaseIfNeeded } from '../server/seedData.ts';

describe('Backup Deletion, Path Safety & Export Limit', () => {
  let tmpDir: string;
  let dbPath: string;
  let backupDir: string;
  let db: ReturnType<typeof openDatabase>;
  let server: Server;
  let baseUrl: string;

  const call = async (url: string, init?: RequestInit) => {
    const res = await fetch(`${baseUrl}${url}`, {
      ...init,
      headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
    });
    const data = await res.json().catch(() => ({}));
    return { status: res.status, data } as const;
  };

  beforeAll(async () => {
    tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'apm-backup-delete-'));
    dbPath = path.join(tmpDir, 'app.db');
    backupDir = path.join(tmpDir, 'backups');
    fs.mkdirSync(backupDir, { recursive: true });
    db = openDatabase(dbPath);
    seedDatabaseIfNeeded(db);
    const app = createApp(db, { dbPath, backupDir });
    await new Promise<void>((resolve) => {
      server = app.listen(0, '127.0.0.1', () => {
        baseUrl = `http://127.0.0.1:${(server.address() as { port: number }).port}`;
        resolve();
      });
    });
  });

  afterAll(async () => {
    await new Promise<void>((resolve) => server.close(() => resolve()));
    try { db.close(); } catch { /* already closed */ }
    fs.rmSync(tmpDir, { recursive: true, force: true });
  });

  const makeBackup = async (label = 'manual') => {
    const r = await call('/api/system/backups', {
      method: 'POST',
      body: JSON.stringify({ label }),
    });
    expect(r.status).toBe(201);
    return (r.data as { filename: string }).filename;
  };

  it('lists backup metadata including type, time, size and usable count', async () => {
    const a = await makeBackup('manual');
    const b = await makeBackup('pre-restore');
    const r = await call('/api/system/backups');
    expect(r.status).toBe(200);
    const rows = r.data as Array<Record<string, unknown>>;
    expect(rows.some((x) => x.filename === a && x.backup_type === 'manual')).toBe(true);
    expect(rows.some((x) => x.filename === b && x.backup_type === 'pre-restore')).toBe(true);
    expect(rows.every((x) => typeof x.created_at === 'string' && typeof x.size_bytes === 'number')).toBe(true);
    expect(rows[0]).toHaveProperty('usable_count');
  });

  it('deletes a single backup via the API and writes an audit log', async () => {
    const filename = await makeBackup();
    const r = await call('/api/system/backups', {
      method: 'DELETE',
      body: JSON.stringify({ filenames: [filename] }),
    });
    expect(r.status).toBe(200);
    expect((r.data as { deleted: string[] }).deleted).toEqual([filename]);
    expect(fs.existsSync(path.join(backupDir, filename))).toBe(false);
    const audit = fs.readFileSync(path.join(backupDir, 'backup-operations.log'), 'utf-8');
    expect(audit).toContain(`"action":"delete"`);
    expect(audit).toContain(filename);
  });

  it('deletes multiple backups in one request and refreshes list', async () => {
    const names = [await makeBackup(), await makeBackup()];
    const r = await call('/api/system/backups', {
      method: 'DELETE',
      body: JSON.stringify({ filenames: names }),
    });
    expect(r.status).toBe(200);
    expect((r.data as { deleted: string[] }).deleted.sort()).toEqual(names.sort());
    const after = await call('/api/system/backups');
    const remaining = (after.data as Array<{ filename: string }>).map((x) => x.filename);
    for (const name of names) expect(remaining).not.toContain(name);
  });

  it('rejects path traversal, absolute paths and symlinks without deleting anything', async () => {
    const outside = path.join(tmpDir, 'outside.db');
    fs.writeFileSync(outside, 'not a backup');
    const link = path.join(backupDir, 'apm-backup-symlink.db');
    try { fs.symlinkSync(outside, link); } catch { /* symlink unsupported */ }
    const beforeData = fs.readFileSync(dbPath);
    for (const bad of ['../outside.db', outside, 'prompt_manager.db']) {
      const r = await call('/api/system/backups', {
        method: 'DELETE',
        body: JSON.stringify({ filenames: [bad] }),
      });
      expect([400, 207]).toContain(r.status);
      expect((r.data as { deleted?: string[] }).deleted ?? []).toEqual([]);
    }
    if (fs.existsSync(link)) {
      const r = await call('/api/system/backups', {
        method: 'DELETE',
        body: JSON.stringify({ filenames: ['apm-backup-symlink.db'] }),
      });
      expect(r.status).toBe(400);
      expect(fs.existsSync(link)).toBe(true);
    }
    expect(fs.readFileSync(dbPath).equals(beforeData)).toBe(true);
    expect((await call('/api/health')).status).toBe(200);
  });

  it('refuses deleting a backup marked as in-use by a restore operation', async () => {
    const filename = await makeBackup();
    const release = markRestoreInUse(filename);
    try {
      const r = await call('/api/system/backups', {
        method: 'DELETE',
        body: JSON.stringify({ filenames: [filename] }),
      });
      expect(r.status).toBe(400);
      expect((r.data as { error: string }).error).toContain('恢复操作');
      expect(fs.existsSync(path.join(backupDir, filename))).toBe(true);
    } finally {
      release();
    }
  });

  it('never deletes the live database file during backup deletion', async () => {
    const before = fs.readFileSync(dbPath);
    const r = await call('/api/system/backups', {
      method: 'DELETE',
      body: JSON.stringify({ filenames: [path.basename(dbPath), '../app.db'] }),
    });
    expect(r.status).toBe(400);
    expect(fs.readFileSync(dbPath).equals(before)).toBe(true);
    expect((await call('/api/system/integrity')).data).toHaveProperty('ok', true);
  });

  it('prefers rejecting a batch containing an invalid filename (all-or-nothing validation)', async () => {
    const good = await makeBackup();
    const r = await call('/api/system/backups', {
      method: 'DELETE',
      body: JSON.stringify({ filenames: [good, '../evil.db'] }),
    });
    expect(r.status).toBe(400);
    expect(fs.existsSync(path.join(backupDir, good))).toBe(true);
  });

  it('blocks export above 2000 records unless truncation is explicitly allowed', async () => {
    // Insert >2000 rows directly so the 409 guard is exercised, not just inferred.
    const now = new Date().toISOString();
    const insert = db.prepare(`
      INSERT INTO prompts (
        id, kind, is_preset, title, content, summary, category_id, subcategory_id,
        tags_json, target_models_json, target_clients_json, current_version,
        version_status, is_stable, is_favorite, is_archived, needs_improvement,
        usage_count, last_used_at, manual_rating, effectiveness_note, known_limitations,
        related_project, notes, variables_json, deleted_at, created_at, updated_at
      ) VALUES (?, 'prompt', 0, ?, 'bulk export test', '', NULL, NULL, '[]', '[]', '[]',
        'v1', 'published', 0, 0, 0, 0, 0, NULL, NULL, '', '', '', '', '[]', NULL, ?, ?)
    `);
    db.exec('BEGIN TRANSACTION');
    try {
      for (let i = 0; i < 2001; i++) {
        insert.run(`export-bulk-${i}`, `导出截断压测 #${i}`, now, now);
      }
      db.exec('COMMIT');
    } catch (err) {
      db.exec('ROLLBACK');
      throw err;
    }

    const blocked = await call('/api/export', {
      method: 'POST',
      body: JSON.stringify({ format: 'json', include_all: true }),
    });
    expect(blocked.status).toBe(409);
    expect((blocked.data as { error: string }).error).toContain('2000');
    expect((blocked.data as { truncated: boolean }).truncated).toBe(true);

    const allowed = await call('/api/export', {
      method: 'POST',
      body: JSON.stringify({ format: 'json', include_all: true, allow_truncated: true }),
    });
    expect(allowed.status).toBe(200);
    expect((allowed.data as { truncated: boolean }).truncated).toBe(true);
    expect((allowed.data as { exported: number }).exported).toBe(2000);
  });
});
