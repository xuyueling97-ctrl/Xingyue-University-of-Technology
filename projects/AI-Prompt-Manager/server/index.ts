import { execFileSync, spawn, type ChildProcess } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { createApp } from './app.ts';
import { createBackup, getDefaultBackupDir, getDefaultDbPath, listBackups, openDatabase } from './db.ts';
import { seedDatabaseIfNeeded } from './seedData.ts';
import { fileURLToPath } from 'node:url';

const PORT = Number(process.env.PORT || 3721);
const HOST = '127.0.0.1';
const BASE_URL = `http://${HOST}:${PORT}`;

const dbPath = getDefaultDbPath();
const backupDir = getDefaultBackupDir();
const logDir = dbPath === ':memory:' ? process.cwd() : path.dirname(dbPath);
const logFile = path.join(logDir, 'server.log');
const pidFile = path.join(logDir, 'app.pid');
const serverScript = fileURLToPath(import.meta.url);
const projectRoot = path.resolve(path.dirname(serverScript), '..');
const browserProfile = process.env.APM_BROWSER_DIR || path.join(projectRoot, '.browser');
const noBrowser = process.env.APM_NO_BROWSER === '1';

function appendLog(level: string, msg: string) {
  const line = `[${new Date().toISOString()}] [${level}] ${msg}\n`;
  try {
    if (dbPath !== ':memory:') {
      fs.mkdirSync(logDir, { recursive: true });
      fs.appendFileSync(logFile, line, 'utf8');
    }
  } catch {
    // ignore log write failures
  }
}

// ---------- PID file (node + this project's dedicated browser instance) ----------

interface PidRecord {
  node: number;
  edge: number | null;
  port: number;
  script: string;
  browser_profile: string;
  started_at: string;
}

let edgePid: number | null = null;
const startedAt = new Date().toISOString();

function writePidFile() {
  const record: PidRecord = {
    node: process.pid,
    edge: edgePid,
    port: PORT,
    script: serverScript,
    browser_profile: browserProfile,
    started_at: startedAt,
  };
  try {
    fs.mkdirSync(logDir, { recursive: true });
    fs.writeFileSync(pidFile, JSON.stringify(record, null, 2), 'utf8');
  } catch (err) {
    appendLog('WARN', `Failed to write PID file: ${err instanceof Error ? err.message : String(err)}`);
  }
}

function clearPidFile() {
  try {
    const raw = JSON.parse(fs.readFileSync(pidFile, 'utf8')) as { node?: number };
    if (raw.node === process.pid) fs.rmSync(pidFile, { force: true });
  } catch {
    // Missing or unreadable PID file is not an error during shutdown.
  }
}

// ---------- Dedicated Edge application window ----------

const EDGE_CANDIDATES = [
  process.env.APM_EDGE_PATH || '',
  process.env['ProgramFiles(x86)'] ? path.join(process.env['ProgramFiles(x86)'], 'Microsoft', 'Edge', 'Application', 'msedge.exe') : '',
  process.env['ProgramFiles'] ? path.join(process.env['ProgramFiles'], 'Microsoft', 'Edge', 'Application', 'msedge.exe') : '',
];

function findEdgeExecutable(): string | null {
  return EDGE_CANDIDATES.find((candidate) => candidate && fs.existsSync(candidate)) ?? null;
}

function psEscape(value: string): string {
  return value.replace(/'/g, "''");
}

function runPowerShell(script: string, timeout = 15000): string {
  return execFileSync('powershell', ['-NoProfile', '-NonInteractive', '-Command', script], {
    encoding: 'utf8',
    windowsHide: true,
    timeout,
  });
}

/**
 * PIDs of this project's dedicated browser windows: msedge processes whose
 * command line contains our unique user-data-dir AND that own a visible
 * top-level window. Never matches the user's normal Edge or other projects.
 */
function appWindowPids(): number[] {
  if (process.platform !== 'win32') return [];
  const profile = psEscape(browserProfile);
  const script = [
    `$profile='${profile}';`,
    "Get-Process msedge -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | ForEach-Object {",
    '  $id = $_.Id;',
    '  $p = Get-CimInstance Win32_Process -Filter "ProcessId=$id" -ErrorAction SilentlyContinue;',
    '  if ($p -and $p.CommandLine -and $p.CommandLine.Contains($profile)) { "$id" }',
    '}',
  ].join('\n');
  try {
    return runPowerShell(script)
      .split(/\r?\n/)
      .map((line) => Number(line.trim()))
      .filter((pid) => Number.isInteger(pid) && pid > 0);
  } catch {
    return [];
  }
}

/** Verify a PID is really our dedicated browser before terminating it. */
function isOurBrowserProcess(pid: number): boolean {
  if (process.platform !== 'win32' || !Number.isInteger(pid) || pid <= 0) return false;
  const profile = psEscape(browserProfile);
  const script = [
    `$p = Get-CimInstance Win32_Process -Filter "ProcessId=${pid}" -ErrorAction SilentlyContinue;`,
    `if ($p -and $p.Name -eq 'msedge.exe' -and $p.CommandLine -and $p.CommandLine.Contains('${profile}')) { 'yes' }`,
  ].join('\n');
  try {
    return runPowerShell(script, 8000).trim() === 'yes';
  } catch {
    return false;
  }
}

let edgeChild: ChildProcess | null = null;

/** Open (or report) the dedicated Edge app window. */
function openAppWindow(): { opened: boolean; already_open: boolean; error?: string } {
  if (noBrowser) return { opened: false, already_open: false, error: 'browser disabled by APM_NO_BROWSER' };
  if (process.platform !== 'win32') return { opened: false, already_open: false, error: 'unsupported platform' };

  const existing = appWindowPids();
  if (existing.length > 0) {
    // Best effort: bring the existing window to the foreground instead of
    // creating a duplicate window.
    try {
      runPowerShell(
        `$w = New-Object -ComObject WScript.Shell; $w.AppActivate(${existing[0]}) | Out-Null`,
        5000
      );
    } catch {
      // Focusing is optional.
    }
    edgePid = existing[0];
    writePidFile();
    return { opened: false, already_open: true };
  }

  const edge = findEdgeExecutable();
  if (!edge) {
    return { opened: false, already_open: false, error: 'Microsoft Edge not found' };
  }
  try {
    fs.mkdirSync(browserProfile, { recursive: true });
    edgeChild = spawn(
      edge,
      [
        `--app=${BASE_URL}`,
        `--user-data-dir=${browserProfile}`,
        '--no-first-run',
        '--no-default-browser-check',
        '--disable-features=msEdgeSidebarV2',
      ],
      { detached: false, stdio: 'ignore', windowsHide: false }
    );
    edgePid = edgeChild.pid ?? null;
    edgeChild.on('exit', () => {
      edgeChild = null;
    });
    writePidFile();
    appendLog('INFO', `Opened dedicated Edge app window (PID ${edgePid}, profile ${browserProfile})`);
    return { opened: true, already_open: false };
  } catch (err) {
    edgePid = null;
    const message = err instanceof Error ? err.message : String(err);
    appendLog('WARN', `Failed to open Edge app window: ${message}`);
    return { opened: false, already_open: false, error: message };
  }
}

/**
 * Close only this project's dedicated browser windows. Each PID is verified
 * against our profile path immediately before the kill, so the user's normal
 * Edge windows and other projects' app windows are never touched.
 */
function closeAppWindow(): { attempted: boolean; closed: boolean; remaining: number; pids: number[] } {
  if (process.platform !== 'win32') return { attempted: false, closed: false, remaining: 0, pids: [] };
  const targets = new Set<number>(appWindowPids());
  if (edgePid) targets.add(edgePid);
  const verified = [...targets].filter((pid) => isOurBrowserProcess(pid));
  if (verified.length === 0) {
    edgePid = null;
    return { attempted: targets.size > 0, closed: false, remaining: appWindowPids().length, pids: [] };
  }
  for (const pid of verified) {
    try {
      execFileSync('taskkill', ['/PID', String(pid), '/T', '/F'], {
        encoding: 'utf8',
        windowsHide: true,
        timeout: 10000,
      });
      appendLog('INFO', `Closed dedicated Edge app window (PID ${pid})`);
    } catch (err) {
      appendLog('WARN', `Failed to close Edge window PID ${pid}: ${err instanceof Error ? err.message : String(err)}`);
    }
  }
  edgePid = null;
  const remaining = appWindowPids().length;
  return { attempted: true, closed: remaining === 0, remaining, pids: verified };
}

// ---------- Logging / crash guards ----------

process.on('uncaughtException', (err) => {
  const msg = err instanceof Error ? err.stack || err.message : String(err);
  console.error('[AI Prompt Manager] 未捕获异常:', msg);
  appendLog('UNCAUGHT_EXCEPTION', msg);
});

process.on('unhandledRejection', (reason) => {
  const msg = reason instanceof Error ? reason.stack || reason.message : String(reason);
  console.error('[AI Prompt Manager] 未处理 Promise 拒绝:', msg);
  appendLog('UNHANDLED_REJECTION', msg);
});

// ---------- Database ----------

const db = openDatabase(dbPath);
seedDatabaseIfNeeded(db);

try {
  createBackup(db, dbPath, backupDir, 'auto');
  const autoBackups = listBackups(backupDir).filter((b) => b.filename.includes('apm-backup-auto-'));
  for (const old of autoBackups.slice(10)) {
    fs.unlinkSync(old.path);
  }
} catch (err) {
  console.warn('[AI Prompt Manager] 自动备份跳过:', err);
}

// ---------- Graceful shutdown ----------

let shuttingDown = false;

function closeDatabase() {
  // Roll back anything still open, checkpoint WAL into the main file, then close.
  try {
    db.exec('ROLLBACK;');
  } catch {
    // no active transaction
  }
  try {
    db.exec('PRAGMA wal_checkpoint(TRUNCATE);');
  } catch {
    // checkpoint failure still lets close() flush the WAL
  }
  try {
    db.close();
  } catch {
    // already closed
  }
}

async function shutdown(reason: string): Promise<void> {
  if (shuttingDown) return;
  shuttingDown = true;
  appendLog('INFO', `Shutdown requested (${reason})`);
  console.log(`[AI Prompt Manager] Shutting down safely (${reason})...`);

  const windowResult = closeAppWindow();
  closeDatabase();

  let finished = false;
  const finish = () => {
    if (finished) return;
    finished = true;
    clearPidFile();
    appendLog(
      'INFO',
      `Shutdown complete (window=${windowResult.closed ? 'closed' : windowResult.remaining === 0 ? 'none' : 'remaining'})`
    );
    console.log(
      `[AI Prompt Manager] Shutdown complete. Window: ${
        windowResult.remaining === 0 ? 'closed' : `${windowResult.remaining} remaining`
      }`
    );
    process.exit(0);
  };

  try {
    server.close(finish);
  } catch {
    finish();
  }
  if (typeof server.closeAllConnections === 'function') {
    server.closeAllConnections();
  }
  setTimeout(finish, 3000).unref();
}

// ---------- HTTP ----------

const app = createApp(db, {
  dbPath,
  backupDir,
  shutdownApp: () => void shutdown('stop-api'),
  showAppWindow: () => openAppWindow(),
});

const server = app.listen(PORT, HOST, () => {
  writePidFile();
  console.log(`[AI Prompt Manager V0.1.0] 服务已启动: http://${HOST}:${PORT}`);
  console.log(`[AI Prompt Manager V0.1.0] 本地数据库: ${dbPath}`);
  appendLog('INFO', `Server started on http://${HOST}:${PORT} (PID ${process.pid})`);

  const win = openAppWindow();
  if (win.opened) {
    console.log(`[AI Prompt Manager V0.1.0] 已打开专属 Edge 应用窗口 (PID ${edgePid})`);
  } else if (win.already_open) {
    console.log('[AI Prompt Manager V0.1.0] 已复用现有专属 Edge 应用窗口');
  } else if (win.error) {
    console.warn(`[AI Prompt Manager V0.1.0] 自动打开应用窗口失败: ${win.error}。请手动访问 ${BASE_URL}`);
  }
});

server.keepAliveTimeout = 65000;
server.headersTimeout = 66000;

server.on('error', (err: NodeJS.ErrnoException) => {
  if (err.code === 'EADDRINUSE') {
    console.error(`[AI Prompt Manager] 错误: 端口 ${PORT} 已被占用，请关闭冲突程序或更换 PORT 后重试。`);
    appendLog('ERROR', `Port ${PORT} EADDRINUSE`);
  } else {
    console.error(`[AI Prompt Manager] 服务启动失败:`, err.message);
    appendLog('ERROR', err.message);
  }
  try {
    db.close();
  } catch {
    // ignore
  }
  clearPidFile();
  process.exit(1);
});

process.on('SIGINT', () => void shutdown('SIGINT'));
process.on('SIGTERM', () => void shutdown('SIGTERM'));
process.on('SIGHUP', () => void shutdown('SIGHUP'));
