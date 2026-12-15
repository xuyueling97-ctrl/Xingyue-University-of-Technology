import { execFileSync } from 'node:child_process';
import net from 'node:net';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT_DIR = path.resolve(__dirname, '..');
const PORT = Number(process.env.PORT || 3721);
const DB_PATH = process.env.APM_DB_PATH || path.join(ROOT_DIR, 'data', 'prompt_manager.db');
const DATA_DIR = path.dirname(DB_PATH);
const PID_FILE = path.join(DATA_DIR, 'app.pid');
const EXPECTED_SCRIPT = path.join(ROOT_DIR, 'server', 'index.ts');
const DEFAULT_PROFILE = process.env.APM_BROWSER_DIR || path.join(ROOT_DIR, '.browser');
const GRACE_TIMEOUT_MS = 5000;
const EXIT_WAIT_MS = 15000;

function normalize(value) {
  return String(value || '').replace(/\\/g, '/').toLowerCase();
}

function psEscape(value) {
  return String(value || '').replace(/'/g, "''");
}

function runPowerShell(script, timeout = 12000) {
  return execFileSync('powershell', ['-NoProfile', '-NonInteractive', '-Command', script], {
    encoding: 'utf8',
    windowsHide: true,
    timeout,
  });
}

function readPidFile() {
  try {
    return JSON.parse(fs.readFileSync(PID_FILE, 'utf8'));
  } catch {
    return null;
  }
}

function removePidFileIfOwned(expectedPid) {
  try {
    const raw = JSON.parse(fs.readFileSync(PID_FILE, 'utf8'));
    if (Number(raw.node) === Number(expectedPid)) fs.rmSync(PID_FILE, { force: true });
  } catch {
    // missing or unreadable PID file needs no cleanup
  }
}

/** Identity check: only a live node.exe running THIS project's server/index.ts qualifies. */
function readProcessIdentity(pid) {
  if (!Number.isInteger(Number(pid)) || Number(pid) <= 0) return null;
  try {
    const out = runPowerShell(
      `$p=Get-CimInstance Win32_Process -Filter "ProcessId = ${Number(pid)}"; if($p){ "$($p.Name)|$($p.CommandLine)" }`,
      8000
    );
    const line = String(out || '').split(/\r?\n/).find((x) => x.includes('|'));
    if (!line) return null;
    const idx = line.indexOf('|');
    return { name: line.slice(0, idx).trim(), commandLine: line.slice(idx + 1).trim() };
  } catch {
    return null;
  }
}

/** All node.exe PIDs whose command line references a `server/index.ts` entry. */
function serverEntryPids() {
  if (process.platform !== 'win32') return [];
  const script = [
    '$out=@();',
    "Get-CimInstance Win32_Process -Filter \"Name='node.exe'\" | ForEach-Object {",
    "  if ($_.CommandLine -and ($_.CommandLine -match 'server[\\\\/]index\\.ts')) { $out += \"$($_.ProcessId)\" }",
    '};',
    '$out',
  ].join('\n');
  try {
    return runPowerShell(script, 8000)
      .split(/\r?\n/)
      .map((line) => Number(line.trim()))
      .filter((pid) => Number.isInteger(pid) && pid > 0);
  } catch {
    return [];
  }
}

function isOurServer(pid, port) {
  const identity = readProcessIdentity(pid);
  if (!identity) return false;
  const isNode = /^node(\.exe)?$/i.test(identity.name);
  if (!isNode) return false;
  const cmd = normalize(identity.commandLine);
  const absoluteMatch = cmd.includes(normalize(EXPECTED_SCRIPT));
  const relativeMatch = /(^|[\s"'/])server\/index\.ts(\s|$|")/.test(cmd);
  if (!absoluteMatch && !relativeMatch) return false;

  const listener = portListenerPid(port);
  if (listener !== null) {
    // Port is in use: it must be this exact PID, otherwise we refuse.
    return listener === Number(pid);
  }
  // No listener on the recorded port. Only trust a relative-path match when it
  // is unambiguous (exactly one such process exists), so an unrelated project
  // with a same-named entry script can never be terminated.
  if (absoluteMatch) return true;
  const candidates = serverEntryPids();
  return candidates.length === 1 && candidates[0] === Number(pid);
}

/** PID that owns the listening socket on `port` (127.0.0.1), or null. */
function portListenerPid(port) {
  if (process.platform !== 'win32' || !port) return null;
  try {
    const out = runPowerShell(
      `$c = Get-NetTCPConnection -LocalPort ${Number(port)} -State Listen -ErrorAction SilentlyContinue; if ($c) { $c.OwningProcess }`,
      8000
    );
    const pid = Number(String(out || '').split(/\r?\n/).map((x) => x.trim()).find((x) => x !== '') || NaN);
    return Number.isInteger(pid) && pid > 0 ? pid : null;
  } catch {
    return null;
  }
}

function processAlive(pid) {
  try {
    process.kill(pid, 0);
    return true;
  } catch (err) {
    return err?.code === 'EPERM';
  }
}

function portOpen(port) {
  return new Promise((resolve) => {
    const socket = net.createConnection({ host: '127.0.0.1', port });
    let done = false;
    const finish = (result) => {
      if (done) return;
      done = true;
      socket.destroy();
      resolve(result);
    };
    socket.setTimeout(1200);
    socket.once('connect', () => finish(true));
    socket.once('error', () => finish(false));
    socket.once('timeout', () => finish(false));
  });
}

/** PIDs of this project's dedicated browser windows (profile-scoped + visible window). */
function appWindowPids(profile) {
  if (process.platform !== 'win32') return [];
  const script = [
    `$profile='${psEscape(profile)}';`,
    'Get-Process msedge -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | ForEach-Object {',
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

function isOurBrowserProcess(pid, profile) {
  if (process.platform !== 'win32' || !Number.isInteger(pid) || pid <= 0) return false;
  const script = [
    `$p = Get-CimInstance Win32_Process -Filter "ProcessId=${pid}" -ErrorAction SilentlyContinue;`,
    `if ($p -and $p.Name -eq 'msedge.exe' -and $p.CommandLine -and $p.CommandLine.Contains('${psEscape(profile)}')) { 'yes' }`,
  ].join('\n');
  try {
    return runPowerShell(script, 8000).trim() === 'yes';
  } catch {
    return false;
  }
}

/** Close only this project's dedicated app windows, each PID verified first. */
function closeDedicatedWindows(profile) {
  const candidates = new Set(appWindowPids(profile));
  const verified = [...candidates].filter((pid) => isOurBrowserProcess(pid, profile));
  const failed = [];
  for (const pid of verified) {
    try {
      execFileSync('taskkill', ['/PID', String(pid), '/T', '/F'], {
        encoding: 'utf8',
        windowsHide: true,
        timeout: 10000,
      });
    } catch {
      failed.push(pid);
    }
  }
  const remaining = appWindowPids(profile);
  return { attempted: verified.length, closed: verified.length - failed.length, remaining: remaining.length };
}

async function waitUntilStopped(pid, port, timeoutMs) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    if (!processAlive(pid) && !(await portOpen(port))) return true;
    await new Promise((r) => setTimeout(r, 300));
  }
  return !processAlive(pid) && !(await portOpen(port));
}

async function gracefulStop(port) {
  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), GRACE_TIMEOUT_MS);
    const res = await fetch(`http://127.0.0.1:${port}/api/system/shutdown`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-APM-Client': 'stop-bat' },
      body: '{}',
      signal: controller.signal,
    });
    clearTimeout(timer);
    return res.ok;
  } catch {
    return false;
  }
}

async function forceStop(pid, port) {
  // Re-verify identity immediately before force-kill: PID reuse must never
  // allow this script to terminate an unrelated Node.js process.
  if (!isOurServer(pid, port)) {
    console.error('[ERROR] PID identity changed; refused to terminate an unrelated process.');
    return false;
  }
  try {
    execFileSync('taskkill', ['/PID', String(pid), '/T', '/F'], {
      encoding: 'utf8',
      windowsHide: true,
      timeout: 10000,
    });
    return true;
  } catch (err) {
    console.error(`[WARN] taskkill failed: ${err instanceof Error ? err.message : String(err)}`);
    return false;
  }
}

async function main() {
  console.log('[INFO] AI Prompt Manager safe stop requested.');
  if (!fs.existsSync(PID_FILE)) {
    // No recorded instance: never touch processes we cannot identify.
    const profile = DEFAULT_PROFILE;
    const leftovers = appWindowPids(profile);
    if (leftovers.length > 0) {
      console.log(`[INFO] No running service, but ${leftovers.length} dedicated app window(s) remain; closing them.`);
      const win = closeDedicatedWindows(profile);
      console.log(
        win.remaining === 0
          ? '[OK] Dedicated app window(s) closed. No background service was running.'
          : `[WARN] ${win.remaining} dedicated app window(s) could not be closed.`
      );
      process.exitCode = win.remaining === 0 ? 0 : 1;
      return;
    }
    console.log('[INFO] No running instance found (PID file missing). Nothing to stop.');
    return;
  }

  const info = readPidFile();
  const pid = Number(info?.node);
  const port = Number(info?.port) || PORT;
  const profile = typeof info?.browser_profile === 'string' && info.browser_profile ? info.browser_profile : DEFAULT_PROFILE;

  if (!Number.isInteger(pid) || pid <= 0) {
    console.log('[WARN] PID file is invalid; removing stale file. No process was terminated.');
    try { fs.rmSync(PID_FILE, { force: true }); } catch { /* ignore */ }
    return;
  }

  if (!isOurServer(pid, port)) {
    console.log(`[INFO] PID ${pid} is not this project's server (stale or reused). Removing PID file; no process was terminated.`);
    try { fs.rmSync(PID_FILE, { force: true }); } catch { /* ignore */ }
    const win = closeDedicatedWindows(profile);
    if (win.remaining > 0) {
      console.error(`[WARN] ${win.remaining} dedicated app window(s) remain open.`);
      process.exitCode = 1;
    }
    return;
  }

  console.log(`[INFO] Verified AI Prompt Manager server PID ${pid}, port ${port}.`);
  console.log(`[INFO] Dedicated app profile: ${profile}`);

  const graceful = await gracefulStop(port);
  if (graceful) {
    console.log('[INFO] Graceful shutdown accepted; closing database, service and app window...');
  } else {
    console.log('[WARN] Graceful shutdown endpoint unavailable; will use verified forced stop.');
  }

  let stopped = graceful ? await waitUntilStopped(pid, port, EXIT_WAIT_MS) : false;
  let mode = graceful ? 'graceful' : 'none';

  if (!stopped) {
    console.log('[INFO] Escalating to verified forced stop (identity checked again).');
    const forced = await forceStop(pid, port);
    stopped = forced && (await waitUntilStopped(pid, port, 10000));
    if (forced) mode = 'forced';
  }

  // The service may have exited without closing its window (e.g. forced kill
  // of a hung process). Close any remaining dedicated windows, verified.
  const win = closeDedicatedWindows(profile);

  const dbClosed = !stopped ? false : true;
  const portReleased = !(await portOpen(port));

  if (stopped) removePidFileIfOwned(pid);

  const summary = {
    mode: mode === 'graceful' ? '优雅停止' : mode === 'forced' ? '强制停止' : '未停止',
    service_stopped: stopped,
    port_released: portReleased,
    database_closed: dbClosed,
    window_remaining: win.remaining,
    pid_file_removed: !fs.existsSync(PID_FILE),
  };

  console.log(
    `[RESULT] ${summary.mode} | service=${summary.service_stopped ? 'stopped' : 'RUNNING'} | port=${portReleased ? 'released' : 'IN USE'} | window=${win.remaining === 0 ? 'closed' : `${win.remaining} REMAINING`} | pid_file=${summary.pid_file_removed ? 'removed' : 'PRESENT'}`
  );

  if (!stopped || !portReleased || win.remaining > 0 || fs.existsSync(PID_FILE)) {
    console.error('[ERROR] Stop was only partially successful. Review the details above; nothing was reported as fully closed.');
    process.exitCode = 1;
    return;
  }

  console.log('[OK] AI Prompt Manager stopped safely: database closed, service stopped, port released, dedicated app window closed.');
}

main().catch((err) => {
  console.error('[ERROR] Stop failed:', err);
  process.exitCode = 1;
});
