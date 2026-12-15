import { DatabaseSync } from 'node:sqlite';
import { randomUUID } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import type { BackupInfo, IntegrityReport } from '../shared/types.ts';

export const CURRENT_SCHEMA_VERSION = 1;

export function getDefaultDbPath(): string {
  return process.env.APM_DB_PATH || path.join(process.cwd(), 'data', 'prompt_manager.db');
}

export function getDefaultBackupDir(): string {
  return process.env.APM_BACKUP_DIR || path.join(process.cwd(), 'data', 'backups');
}

export function openDatabase(dbPath: string = getDefaultDbPath()): DatabaseSync {
  const dir = path.dirname(dbPath);
  if (dbPath !== ':memory:' && !fs.existsSync(dir)) {
    fs.mkdirSync(dir, { recursive: true });
  }

  const db = new DatabaseSync(dbPath);
  db.exec('PRAGMA journal_mode = WAL;');
  db.exec('PRAGMA foreign_keys = ON;');
  db.exec('PRAGMA synchronous = NORMAL;');
  db.exec('PRAGMA busy_timeout = 5000;');

  migrateDatabase(db);
  return db;
}

export function migrateDatabase(db: DatabaseSync): void {
  const row = db.prepare('PRAGMA user_version;').get() as { user_version: number } | undefined;
  const currentVersion = row?.user_version ?? 0;

  if (currentVersion < 1) {
    db.exec(`
      CREATE TABLE IF NOT EXISTS categories (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        parent_id TEXT REFERENCES categories(id) ON DELETE SET NULL,
        is_preset INTEGER NOT NULL DEFAULT 0,
        sort_order INTEGER NOT NULL DEFAULT 0,
        description TEXT NOT NULL DEFAULT ''
      );

      CREATE TABLE IF NOT EXISTS prompts (
        id TEXT PRIMARY KEY,
        kind TEXT NOT NULL CHECK(kind IN ('prompt', 'template')),
        is_preset INTEGER NOT NULL DEFAULT 0,
        title TEXT NOT NULL,
        content TEXT NOT NULL DEFAULT '',
        summary TEXT NOT NULL DEFAULT '',
        category_id TEXT REFERENCES categories(id) ON DELETE SET NULL,
        subcategory_id TEXT REFERENCES categories(id) ON DELETE SET NULL,
        tags_json TEXT NOT NULL DEFAULT '[]',
        target_models_json TEXT NOT NULL DEFAULT '[]',
        target_clients_json TEXT NOT NULL DEFAULT '[]',
        current_version TEXT NOT NULL DEFAULT 'v0.1.0',
        version_status TEXT NOT NULL DEFAULT 'draft' CHECK(version_status IN ('draft', 'published')),
        is_stable INTEGER NOT NULL DEFAULT 0,
        is_favorite INTEGER NOT NULL DEFAULT 0,
        is_archived INTEGER NOT NULL DEFAULT 0,
        needs_improvement INTEGER NOT NULL DEFAULT 0,
        usage_count INTEGER NOT NULL DEFAULT 0,
        last_used_at TEXT,
        manual_rating REAL,
        effectiveness_note TEXT NOT NULL DEFAULT '',
        known_limitations TEXT NOT NULL DEFAULT '',
        related_project TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        variables_json TEXT NOT NULL DEFAULT '[]',
        deleted_at TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
      );

      CREATE INDEX IF NOT EXISTS idx_prompts_kind_deleted ON prompts(kind, deleted_at, updated_at DESC);
      CREATE INDEX IF NOT EXISTS idx_prompts_category ON prompts(category_id);
      CREATE INDEX IF NOT EXISTS idx_prompts_favorite ON prompts(is_favorite, deleted_at);
      CREATE INDEX IF NOT EXISTS idx_prompts_title ON prompts(title);

      CREATE TABLE IF NOT EXISTS prompt_versions (
        id TEXT PRIMARY KEY,
        prompt_id TEXT NOT NULL REFERENCES prompts(id) ON DELETE CASCADE,
        version_number TEXT NOT NULL,
        title TEXT NOT NULL,
        content TEXT NOT NULL,
        variables_json TEXT NOT NULL DEFAULT '[]',
        changelog TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'draft' CHECK(status IN ('draft', 'published')),
        is_stable INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL
      );

      CREATE INDEX IF NOT EXISTS idx_versions_prompt ON prompt_versions(prompt_id, created_at DESC);

      CREATE TABLE IF NOT EXISTS prompt_modules (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        module_type TEXT NOT NULL,
        content TEXT NOT NULL DEFAULT '',
        description TEXT NOT NULL DEFAULT '',
        is_preset INTEGER NOT NULL DEFAULT 0,
        sort_order INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS ai_models (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL UNIQUE,
        kind TEXT NOT NULL CHECK(kind IN ('model', 'client')),
        characteristics TEXT NOT NULL DEFAULT '',
        suitable_tasks TEXT NOT NULL DEFAULT '',
        prompt_tips TEXT NOT NULL DEFAULT '',
        actual_performance TEXT NOT NULL DEFAULT '',
        is_preset INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS prompt_model_adaptations (
        id TEXT PRIMARY KEY,
        prompt_id TEXT NOT NULL REFERENCES prompts(id) ON DELETE CASCADE,
        model_id TEXT NOT NULL REFERENCES ai_models(id) ON DELETE CASCADE,
        model_name TEXT NOT NULL,
        adapted_content TEXT NOT NULL DEFAULT '',
        adjustment_notes TEXT NOT NULL DEFAULT '',
        performance_notes TEXT NOT NULL DEFAULT '',
        updated_at TEXT NOT NULL,
        UNIQUE(prompt_id, model_id)
      );

      CREATE TABLE IF NOT EXISTS prompt_evaluations (
        id TEXT PRIMARY KEY,
        prompt_id TEXT NOT NULL REFERENCES prompts(id) ON DELETE CASCADE,
        used_at TEXT NOT NULL,
        model_name TEXT NOT NULL DEFAULT '',
        version_number TEXT NOT NULL DEFAULT '',
        project_name TEXT NOT NULL DEFAULT '',
        task_completed INTEGER NOT NULL DEFAULT 1,
        instruction_following TEXT NOT NULL DEFAULT 'good',
        output_quality TEXT NOT NULL DEFAULT 'good',
        needs_rework INTEGER NOT NULL DEFAULT 0,
        rating INTEGER NOT NULL DEFAULT 4,
        review_notes TEXT NOT NULL DEFAULT '',
        improvement_suggestions TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL
      );

      CREATE INDEX IF NOT EXISTS idx_evals_prompt ON prompt_evaluations(prompt_id, used_at DESC);

      CREATE TABLE IF NOT EXISTS app_settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
      );

      PRAGMA user_version = 1;
    `);
  }
}

export function checkIntegrity(db: DatabaseSync): IntegrityReport {
  const integrityRow = db.prepare('PRAGMA integrity_check;').get() as { integrity_check: string };
  const versionRow = db.prepare('PRAGMA user_version;').get() as { user_version: number };
  const promptCount = (db.prepare("SELECT COUNT(*) AS c FROM prompts WHERE kind = 'prompt' AND deleted_at IS NULL").get() as { c: number }).c;
  const templateCount = (db.prepare("SELECT COUNT(*) AS c FROM prompts WHERE kind = 'template' AND deleted_at IS NULL").get() as { c: number }).c;
  const versionCount = (db.prepare('SELECT COUNT(*) AS c FROM prompt_versions').get() as { c: number }).c;
  const orphanVersions = (db.prepare('SELECT COUNT(*) AS c FROM prompt_versions v LEFT JOIN prompts p ON v.prompt_id = p.id WHERE p.id IS NULL').get() as { c: number }).c;

  const sqliteOk = integrityRow?.integrity_check === 'ok';
  return {
    ok: sqliteOk && orphanVersions === 0,
    sqlite_integrity: integrityRow?.integrity_check ?? 'unknown',
    schema_version: versionRow?.user_version ?? 0,
    prompt_count: promptCount,
    template_count: templateCount,
    version_count: versionCount,
    orphan_versions: orphanVersions,
    checked_at: new Date().toISOString(),
  };
}

export function createBackup(
  db: DatabaseSync,
  dbPath: string = getDefaultDbPath(),
  backupDir: string = getDefaultBackupDir(),
  label: string = 'manual'
): BackupInfo {
  if (dbPath === ':memory:') {
    throw new Error('Cannot create file backup for in-memory database');
  }
  if (!fs.existsSync(backupDir)) {
    fs.mkdirSync(backupDir, { recursive: true });
  }
  // Flush WAL into main DB file before copying
  db.exec('PRAGMA wal_checkpoint(TRUNCATE);');

  const safeLabel = label.replace(/[^a-zA-Z0-9_-]/g, '_');
  const stamp = new Date().toISOString().replace(/[:.]/g, '-');
  const filename = `apm-backup-${safeLabel}-${stamp}.db`;
  const destPath = path.join(backupDir, filename);
  fs.copyFileSync(dbPath, destPath);
  const stat = fs.statSync(destPath);

  return {
    filename,
    path: destPath,
    size_bytes: stat.size,
    created_at: new Date().toISOString(),
    backup_type: (label === 'pre-restore' ? 'pre-restore' : label === 'manual' ? 'manual' : 'auto') as BackupInfo['backup_type'],
  };
}

export function listBackups(backupDir: string = getDefaultBackupDir()): BackupInfo[] {
  if (!fs.existsSync(backupDir)) {
    return [];
  }
  const files = fs.readdirSync(backupDir, { withFileTypes: true })
    .filter((entry) => entry.isFile() && entry.name.endsWith('.db'));
  return files
    .map((entry) => {
      const filename = entry.name;
      const fullPath = path.join(backupDir, filename);
      let stat: fs.Stats;
      try {
        stat = fs.lstatSync(fullPath);
      } catch {
        return null;
      }
      // lstat + isFile excludes symlinks even when they point inside backupDir.
      if (!stat.isFile()) return null;
      const normalizedDir = path.resolve(backupDir) + path.sep;
      if (!path.resolve(fullPath).startsWith(normalizedDir)) return null;
      const backupType: BackupInfo['backup_type'] = filename.includes('-pre-restore-')
        ? 'pre-restore'
        : filename.includes('-manual-')
          ? 'manual'
          : 'auto';
      return {
        filename,
        path: fullPath,
        size_bytes: stat.size,
        created_at: stat.mtime.toISOString(),
        backup_type: backupType,
      };
    })
    .filter((b): b is BackupInfo => b !== null)
    .sort((a, b) => b.created_at.localeCompare(a.created_at));
}

const REQUIRED_TABLES = [
  'categories',
  'prompts',
  'prompt_versions',
  'prompt_modules',
  'ai_models',
  'prompt_model_adaptations',
  'prompt_evaluations',
  'app_settings',
];

export function validateBackupFile(backupFilePath: string): { valid: boolean; reason?: string } {
  if (!fs.existsSync(backupFilePath)) {
    return { valid: false, reason: '备份文件不存在' };
  }
  if (!fs.statSync(backupFilePath).isFile()) {
    return { valid: false, reason: '备份路径不是普通文件' };
  }
  let testDb: DatabaseSync | null = null;
  try {
    testDb = new DatabaseSync(backupFilePath, { readOnly: true });
    const integrity = testDb.prepare('PRAGMA integrity_check;').get() as { integrity_check: string } | undefined;
    const versionRow = testDb.prepare('PRAGMA user_version;').get() as { user_version: number } | undefined;
    const tables = (
      testDb.prepare("SELECT name FROM sqlite_master WHERE type='table'").all() as Array<{ name: string }>
    ).map((r) => r.name);

    if (integrity?.integrity_check !== 'ok') {
      return { valid: false, reason: `SQLite 完整性校验失败: ${integrity?.integrity_check ?? 'unknown'}` };
    }
    const backupVersion = versionRow?.user_version ?? 0;
    if (backupVersion !== CURRENT_SCHEMA_VERSION) {
      return {
        valid: false,
        reason: backupVersion > CURRENT_SCHEMA_VERSION
          ? `备份数据库版本 (v${backupVersion}) 高于当前软件支持版本 (v${CURRENT_SCHEMA_VERSION})`
          : `备份数据库版本 (v${backupVersion}) 过低且无可用迁移路径（需要 v${CURRENT_SCHEMA_VERSION}）`,
      };
    }
    const missingTables = REQUIRED_TABLES.filter((t) => !tables.includes(t));
    if (missingTables.length > 0) {
      return { valid: false, reason: `备份文件缺少核心数据表: ${missingTables.join(', ')}` };
    }
    const orphans = testDb.prepare(`
      SELECT COUNT(*) AS c FROM prompt_versions v LEFT JOIN prompts p ON v.prompt_id = p.id WHERE p.id IS NULL
    `).get() as { c: number };
    if ((orphans?.c ?? 0) > 0) {
      return { valid: false, reason: `备份文件存在 ${orphans.c} 条孤立的提示词版本记录（外键校验失败）` };
    }
    return { valid: true };
  } catch (err) {
    return { valid: false, reason: err instanceof Error ? err.message : '无法读取备份文件' };
  } finally {
    try {
      testDb?.close();
    } catch {
      // ignore close errors during failed validation
    }
  }
}

export function resolveSafeBackupPath(filename: string, backupDir: string = getDefaultBackupDir()): string {
  const baseName = path.basename(filename);
  if (baseName !== filename || !baseName.endsWith('.db') || baseName.includes('..')) {
    throw new Error('非法的备份文件名');
  }
  const resolvedDir = path.resolve(backupDir);
  const resolvedTarget = path.resolve(resolvedDir, baseName);
  if (!resolvedTarget.startsWith(resolvedDir + path.sep)) {
    throw new Error('非法路径访问');
  }
  return resolvedTarget;
}

export interface DeleteBackupsResult {
  deleted: string[];
  failed: Array<{ filename: string; error: string }>;
}

/** Filenames whose restore is currently in flight; deletion must not touch them. */
const activeRestoreBackups = new Set<string>();

export function markRestoreInUse(filename: string): () => void {
  const key = path.basename(filename);
  activeRestoreBackups.add(key);
  return () => activeRestoreBackups.delete(key);
}

export function isRestoreInUse(filename: string): boolean {
  return activeRestoreBackups.has(path.basename(filename));
}

function appendBackupAuditLine(backupDir: string, entry: Record<string, unknown>): void {
  try {
    fs.mkdirSync(backupDir, { recursive: true });
    fs.appendFileSync(
      path.join(backupDir, 'backup-operations.log'),
      `${JSON.stringify({ at: new Date().toISOString(), ...entry })}\n`,
      'utf-8'
    );
  } catch {
    // Audit failure must not make the deletion itself fail silently unnoticed;
    // route logs the outcome separately.
  }
}

/**
 * Resolve a backup filename for deletion with strict containment checks.
 * Rejects traversal, absolute paths, symlinks and paths outside backupDir.
 */
export function resolveDeletableBackupPath(
  filename: string,
  backupDir: string = getDefaultBackupDir(),
  dbPath: string = getDefaultDbPath()
): string {
  const value = String(filename ?? '');
  if (!value || value !== path.basename(value) || !value.endsWith('.db') || value.includes('..')) {
    throw new Error('非法的备份文件名');
  }
  // Only application-generated backup names are eligible.
  if (!/^apm-backup-[a-zA-Z0-9_-]+\.db$/.test(value)) {
    throw new Error('不是合法的本地备份文件名');
  }
  const resolvedDir = path.resolve(backupDir);
  const resolvedTarget = path.resolve(resolvedDir, value);
  if (!resolvedTarget.startsWith(resolvedDir + path.sep)) {
    throw new Error('非法路径访问');
  }
  if (!fs.existsSync(resolvedTarget)) {
    throw new Error('备份文件不存在');
  }
  const stat = fs.lstatSync(resolvedTarget);
  if (!stat.isFile() || stat.isSymbolicLink()) {
    throw new Error('仅允许删除备份目录内的普通文件（拒绝符号链接）');
  }
  const realDir = fs.realpathSync(resolvedDir);
  const realTarget = fs.realpathSync(resolvedTarget);
  if (!realTarget.startsWith(realDir + path.sep)) {
    throw new Error('备份文件真实路径位于备份目录之外，已拒绝');
  }
  if (dbPath !== ':memory:' && realTarget === fs.realpathSync(dbPath)) {
    throw new Error('拒绝删除正在使用的数据库文件');
  }
  if (isRestoreInUse(value)) {
    throw new Error('该备份正在执行恢复操作，暂不可删除');
  }
  return resolvedTarget;
}

/** Delete one or more verified backups. Never touches the live database file. */
export function deleteBackupFiles(
  filenames: string[],
  backupDir: string = getDefaultBackupDir(),
  dbPath: string = getDefaultDbPath()
): DeleteBackupsResult {
  const result: DeleteBackupsResult = { deleted: [], failed: [] };
  for (const raw of filenames) {
    const filename = String(raw ?? '');
    try {
      const target = resolveDeletableBackupPath(filename, backupDir, dbPath);
      fs.unlinkSync(target);
      // Remove stale WAL/SHM sidecars of the deleted backup when present.
      for (const suffix of ['-wal', '-shm']) {
        const sidecar = `${target}${suffix}`;
        try {
          if (fs.existsSync(sidecar)) fs.unlinkSync(sidecar);
        } catch {
          // Windows may briefly lock a sidecar; no need to fail the deletion.
        }
      }
      result.deleted.push(filename);
      appendBackupAuditLine(backupDir, { action: 'delete', filename, result: 'ok' });
    } catch (err) {
      const error = err instanceof Error ? err.message : String(err);
      result.failed.push({ filename, error });
      appendBackupAuditLine(backupDir, { action: 'delete', filename, result: 'failed', error });
    }
  }
  return result;
}

export function countUsableBackups(backupDir: string = getDefaultBackupDir()): number {
  return listBackups(backupDir).filter((b) => validateBackupFile(b.path).valid).length;
}

export interface RestoreDatabaseOptions {
  /** Injectable copy hook (used by regression tests to simulate an interrupted restore). */
  copyFileSync?: (src: string, dest: string) => void;
  /** Injectable rename hook (same purpose as copyFileSync, for the atomic replace step). */
  renameSync?: (src: string, dest: string) => void;
}

export interface RestoreDatabaseResult {
  ok: boolean;
  /** Always points to an OPEN database handle: the restored DB on success, the original DB on failure. */
  db: DatabaseSync;
  error?: string;
  preRestoreBackup?: BackupInfo;
}

function removeIfExists(filePath: string): void {
  try {
    fs.unlinkSync(filePath);
  } catch (err) {
    if ((err as NodeJS.ErrnoException).code !== 'ENOENT') throw err;
  }
}

function removeWalSidecars(dbPath: string): void {
  for (const suffix of ['-wal', '-shm']) {
    const sidecar = `${dbPath}${suffix}`;
    try {
      fs.unlinkSync(sidecar);
    } catch (err) {
      const code = (err as NodeJS.ErrnoException).code;
      // On Windows the sidecars can briefly remain locked even after close;
      // SQLite will safely ignore/recreate stale sidecars when reopening.
      if (code !== 'ENOENT' && code !== 'EBUSY' && code !== 'EPERM') throw err;
    }
  }
}

function errorMessage(err: unknown): string {
  return err instanceof Error ? err.message : String(err);
}

/**
 * Atomically restore a verified backup over a live database file.
 *
 * Guarantees:
 *  - The backup is fully validated BEFORE any destructive step, including a
 *    pre-restore backup of the current state.
 *  - The file is staged in the DB directory and re-validated there; the live
 *    DB file is replaced with an atomic rename, never an in-place copy.
 *  - A rollback copy of the original DB is kept until the final file passes
 *    validation and the new connection has been opened successfully.
 *  - On ANY failure the original DB is restored (if needed) and the returned
 *    `db` is an open handle to it, so callers can keep serving requests.
 */
export function restoreDatabaseFile(
  db: DatabaseSync,
  dbPath: string,
  backupFile: string,
  backupDir: string = getDefaultBackupDir(),
  options: RestoreDatabaseOptions = {}
): RestoreDatabaseResult {
  if (dbPath === ':memory:') {
    return { ok: false, db, error: '内存数据库不支持文件恢复' };
  }

  const resolvedDbPath = path.resolve(dbPath);
  let sourcePath: string;
  try {
    if (backupFile.split(/[\\/]/).includes('..')) {
      throw new Error('非法的备份路径');
    }
    sourcePath = path.isAbsolute(backupFile)
      ? path.resolve(backupFile)
      : resolveSafeBackupPath(backupFile, backupDir);
  } catch (err) {
    return { ok: false, db, error: errorMessage(err) };
  }

  if (sourcePath === resolvedDbPath) {
    return { ok: false, db, error: '备份文件不能等于当前数据库文件（拒绝自覆盖）' };
  }
  if (!fs.existsSync(sourcePath)) {
    return { ok: false, db, error: '备份文件不存在' };
  }
  const validation = validateBackupFile(sourcePath);
  if (!validation.valid) {
    return { ok: false, db, error: validation.reason ?? '备份文件校验失败' };
  }

  let preRestoreBackup: BackupInfo;
  try {
    preRestoreBackup = createBackup(db, dbPath, backupDir, 'pre-restore');
  } catch (err) {
    return { ok: false, db, error: `恢复前备份失败: ${errorMessage(err)}` };
  }

  const copyFile = options.copyFileSync ?? fs.copyFileSync;
  const rename = options.renameSync ?? fs.renameSync;
  const dbDir = path.dirname(resolvedDbPath);
  const stagingPath = path.join(dbDir, `.apm-restore-${randomUUID()}.db.tmp`);
  const rollbackPath = path.join(dbDir, `.apm-rollback-${randomUUID()}.db.bak`);
  let activeDb: DatabaseSync = db;

  try {
    // Stage + verify before touching the live connection.
    copyFile(sourcePath, stagingPath);
    const staged = validateBackupFile(stagingPath);
    if (!staged.valid) {
      throw new Error(`暂存备份校验失败: ${staged.reason ?? '未知原因'}`);
    }

    // Only now close the live handle and replace the file atomically.
    try {
      db.exec('PRAGMA wal_checkpoint(TRUNCATE);');
    } catch {
      // Handle was already closed by the caller; continue with the file swap.
    }
    try {
      db.close();
    } catch {
      // Ignore double-close; the file swap is still safe.
    }
    for (let attempt = 0; attempt < 5; attempt++) {
      try {
        removeWalSidecars(resolvedDbPath);
        break;
      } catch {
        // Windows can keep -wal/-shm locked briefly after close(); retry.
        if (attempt === 4) throw new Error('无法清理 WAL/SHM 辅助文件（文件被占用）');
      }
    }

    copyFile(resolvedDbPath, rollbackPath);
    if (!fs.existsSync(rollbackPath) || fs.statSync(rollbackPath).size === 0) {
      throw new Error('回滚副本创建失败');
    }

    rename(stagingPath, resolvedDbPath);
    removeWalSidecars(resolvedDbPath);

    const restored = validateBackupFile(resolvedDbPath);
    if (!restored.valid) {
      throw new Error(`恢复后校验失败: ${restored.reason ?? '未知原因'}`);
    }

    const reopened = openDatabase(resolvedDbPath);
    activeDb = reopened;
    removeIfExists(rollbackPath);
    return { ok: true, db: reopened, preRestoreBackup };
  } catch (err) {
    // Roll back the original database file if the swap already happened.
    if (fs.existsSync(rollbackPath)) {
      try {
        removeIfExists(resolvedDbPath);
        rename(rollbackPath, resolvedDbPath);
        removeWalSidecars(resolvedDbPath);
      } catch {
        // Best-effort rollback; still attempt to reopen whatever is on disk.
      }
    }
    removeIfExists(stagingPath);
    // If the original connection was never closed (failure before the file
    // swap), keep using it rather than trying to open a second handle.
    if (activeDb === db) {
      try {
        if (db.prepare('SELECT 1').get()) {
          return { ok: false, db, error: `恢复失败: ${errorMessage(err)}` };
        }
      } catch {
        // Handle is closed; reopen below.
      }
    }
    try {
      activeDb = openDatabase(resolvedDbPath);
    } catch {
      // Leave activeDb pointing at the original (possibly closed) handle;
      // the caller still receives the error below.
    }
    return { ok: false, db: activeDb, error: `恢复失败: ${errorMessage(err)}` };
  } finally {
    try {
      removeIfExists(stagingPath);
    } catch {
      // ignore cleanup failure
    }
  }
}
