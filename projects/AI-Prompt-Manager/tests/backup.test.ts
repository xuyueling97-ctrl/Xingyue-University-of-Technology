import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import type { DatabaseSync } from 'node:sqlite';
import { PromptRepository } from '../server/repository.ts';
import {
  checkIntegrity,
  createBackup,
  openDatabase,
  restoreDatabaseFile,
  validateBackupFile,
} from '../server/db.ts';

describe('Backup restore atomicity & connection recovery', () => {
  let tmpDir: string;
  let dbPath: string;
  let backupDir: string;
  let db: DatabaseSync;
  let handles: DatabaseSync[];

  beforeEach(() => {
    const evidenceRoot = path.join(os.tmpdir(), 'opencode', 'apm-sub-b');
    fs.mkdirSync(evidenceRoot, { recursive: true });
    tmpDir = fs.mkdtempSync(path.join(evidenceRoot, 'backup-test-'));
    dbPath = path.join(tmpDir, 'test.db');
    backupDir = path.join(tmpDir, 'backups');
    handles = [];
    db = openDatabase(dbPath);
    handles.push(db);
  });

  afterEach(() => {
    for (const handle of handles) {
      try {
        handle.close();
      } catch {
        // already closed (e.g. by a successful restore)
      }
    }
    fs.rmSync(tmpDir, { recursive: true, force: true });
  });

  function insertPrompt(title: string): string {
    const repo = new PromptRepository(db);
    return repo.createPrompt({ title, content: `content of ${title}` }).id;
  }

  function promptExists(handle: DatabaseSync, id: string): boolean {
    return handle.prepare('SELECT id FROM prompts WHERE id = ?').get(id) !== undefined;
  }

  function promptTitle(handle: DatabaseSync, id: string): string | undefined {
    return (handle.prepare('SELECT title FROM prompts WHERE id = ?').get(id) as { title: string } | undefined)?.title;
  }

  it('a. restores a valid backup and leaves a writable, integrity-ok database', () => {
    const id = insertPrompt('原始记录');
    const backup = createBackup(db, dbPath, backupDir, 'test-a');
    expect(validateBackupFile(backup.path).valid).toBe(true);

    const repo = new PromptRepository(db);
    repo.updatePrompt(id, { title: '被修改的记录' });
    repo.softDeletePrompt(id);
    expect(promptTitle(db, id)).toBe('被修改的记录');

    const result = restoreDatabaseFile(db, dbPath, backup.path, backupDir);
    handles.push(result.db);
    expect(result.ok).toBe(true);
    expect(result.error).toBeUndefined();
    expect(result.preRestoreBackup?.filename).toContain('pre-restore');
    expect(promptTitle(result.db, id)).toBe('原始记录');
    expect(checkIntegrity(result.db).ok).toBe(true);

    // Still writable after restoration.
    const newId = new PromptRepository(result.db).createPrompt({ title: '恢复后新增', content: 'write ok' }).id;
    expect(promptExists(result.db, newId)).toBe(true);
  });

  it('b. rejects a corrupt backup without touching the live database or connection', () => {
    const id = insertPrompt('保持不变');
    const corruptPath = path.join(backupDir, 'corrupt.db');
    fs.mkdirSync(backupDir, { recursive: true });
    fs.writeFileSync(corruptPath, Buffer.from('this is definitely not a sqlite database'));

    const result = restoreDatabaseFile(db, dbPath, corruptPath, backupDir);
    handles.push(result.db);
    expect(result.ok).toBe(false);
    expect(result.error).toMatch(/校验|SQLite|database/i);
    expect(result.db).toBe(db);

    expect(promptTitle(db, id)).toBe('保持不变');
    expect(checkIntegrity(db).ok).toBe(true);
    expect(new PromptRepository(db).createPrompt({ title: '仍可写入', content: 'x' }).title).toBe('仍可写入');
  });

  it('c. rejects traversal and missing backup paths without touching the live database', () => {
    const id = insertPrompt('路径测试记录');
    for (const badPath of ['../outside/evil.db', 'missing.db']) {
      const result = restoreDatabaseFile(db, dbPath, badPath, backupDir);
      handles.push(result.db);
      expect(result.ok).toBe(false);
      expect(result.error).toBeTruthy();
      expect(result.db).toBe(db);
    }
    expect(promptTitle(db, id)).toBe('路径测试记录');
    expect(checkIntegrity(db).ok).toBe(true);
  });

  it('d. recovers the original database when staging copy fails', () => {
    const id = insertPrompt('复制失败保护记录');
    const backup = createBackup(db, dbPath, backupDir, 'test-d-copy');

    const result = restoreDatabaseFile(db, dbPath, backup.path, backupDir, {
      copyFileSync: (_src, dest) => {
        if (dest.endsWith('.db.tmp')) throw new Error('injected copy failure');
        fs.copyFileSync(_src, dest);
      },
    });
    handles.push(result.db);

    expect(result.ok).toBe(false);
    expect(result.error).toContain('injected copy failure');
    expect(promptTitle(result.db, id)).toBe('复制失败保护记录');
    expect(checkIntegrity(result.db).ok).toBe(true);
    const newId = new PromptRepository(result.db).createPrompt({ title: '失败后仍可写', content: 'x' }).id;
    expect(promptExists(result.db, newId)).toBe(true);
  });

  it('d2. rolls back and reopens when the atomic rename fails', () => {
    const id = insertPrompt('重命名失败保护记录');
    const backup = createBackup(db, dbPath, backupDir, 'test-d-rename');
    let failedOnce = false;

    const result = restoreDatabaseFile(db, dbPath, backup.path, backupDir, {
      renameSync: (src, dest) => {
        if (!failedOnce && src.endsWith('.db.tmp')) {
          failedOnce = true;
          throw new Error('injected rename failure');
        }
        fs.renameSync(src, dest);
      },
    });
    handles.push(result.db);

    expect(result.ok).toBe(false);
    expect(result.error).toContain('injected rename failure');
    expect(promptTitle(result.db, id)).toBe('重命名失败保护记录');
    expect(checkIntegrity(result.db).ok).toBe(true);
    const newId = new PromptRepository(result.db).createPrompt({ title: '回滚后仍可写', content: 'x' }).id;
    expect(promptExists(result.db, newId)).toBe(true);
  });

  it('e. rejects self-overwrite when the backup file equals the database path', () => {
    const id = insertPrompt('自覆盖保护记录');
    const result = restoreDatabaseFile(db, dbPath, dbPath, backupDir);
    handles.push(result.db);

    expect(result.ok).toBe(false);
    expect(result.error).toContain('自覆盖');
    expect(result.db).toBe(db);
    expect(promptTitle(db, id)).toBe('自覆盖保护记录');
    expect(checkIntegrity(db).ok).toBe(true);
  });

  it('rejects backups with an unsupported schema version', () => {
    const id = insertPrompt('版本校验记录');
    const backup = createBackup(db, dbPath, backupDir, 'version-test');
    const probe = openDatabase(backup.path);
    probe.exec('PRAGMA user_version = 99;');
    probe.close();

    expect(validateBackupFile(backup.path).valid).toBe(false);
    const result = restoreDatabaseFile(db, dbPath, backup.path, backupDir);
    handles.push(result.db);
    expect(result.ok).toBe(false);
    expect(result.error).toContain('版本');
    expect(promptTitle(db, id)).toBe('版本校验记录');
    expect(checkIntegrity(db).ok).toBe(true);
  });
});
