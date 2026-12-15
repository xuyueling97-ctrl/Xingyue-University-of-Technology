import { spawn } from 'node:child_process';
import fs from 'node:fs';
import net from 'node:net';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT_DIR = path.resolve(__dirname, '..');
const PORT = Number(process.env.PORT || 3721);
const HOST = '127.0.0.1';
const BASE_URL = `http://${HOST}:${PORT}`;
const READY_TIMEOUT_MS = 20000;
const POLL_INTERVAL_MS = 150;
// When started from start.bat the launcher runs hidden: the service is
// detached so it survives the short-lived bootstrap console, and failures are
// surfaced through a message box instead of console output nobody sees.
const DETACH = process.env.APM_DETACH === '1';
const DATA_DIR = path.dirname(process.env.APM_DB_PATH || path.join(ROOT_DIR, 'data', 'prompt_manager.db'));
const LOG_FILE = path.join(DATA_DIR, 'launcher.log');

function log(line) {
  const text = `[${new Date().toISOString()}] ${line}\n`;
  try {
    fs.mkdirSync(path.dirname(LOG_FILE), { recursive: true });
    fs.appendFileSync(LOG_FILE, text, 'utf8');
  } catch {
    // ignore
  }
  try {
    process.stdout.write(line + '\n');
  } catch {
    // ignore
  }
}

/** Visible error dialog, used only when the launcher itself is hidden. */
function notifyError(title, message) {
  log(`[ERROR] ${title}: ${message}`);
  if (DETACH) {
    if (process.platform !== 'win32') return;
    const safeTitle = String(title).replace(/'/g, "''");
    const safeMessage = String(message).replace(/'/g, "''");
    try {
      spawn(
        'powershell',
        [
          '-NoProfile',
          '-WindowStyle',
          'Hidden',
          '-Command',
          "Add-Type -AssemblyName PresentationFramework; [System.Windows.MessageBox]::Show('" +
            safeMessage +
            "','" +
            safeTitle +
            "','OK','Warning') | Out-Null",
        ],
        { detached: true, stdio: 'ignore', windowsHide: true }
      ).unref();
    } catch {
      // ignore
    }
    return;
  }
  // Foreground (npm start / tests): errors must reach stderr.
  try {
    process.stderr.write(`[ERROR] ${message}\n`);
  } catch {
    // ignore
  }
}

async function checkExistingApp() {
  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 1200);
    const res = await fetch(`${BASE_URL}/api/health`, { signal: controller.signal });
    clearTimeout(timer);
    if (!res.ok) return false;
    const data = await res.json().catch(() => null);
    return data?.ok === true && data?.app === 'AI Prompt Manager';
  } catch {
    return false;
  }
}

/**
 * Ask the running service to activate its dedicated Edge app window. If the
 * window was closed by the user, this re-opens it; otherwise it focuses the
 * existing one. No second service or second window is created.
 */
async function activateExistingWindow() {
  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 10000);
    const res = await fetch(`${BASE_URL}/api/system/window`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-APM-Client': 'start-bat' },
      body: '{}',
      signal: controller.signal,
    });
    clearTimeout(timer);
    const data = await res.json().catch(() => null);
    return { ok: res.ok, data };
  } catch (err) {
    return { ok: false, data: { error: err instanceof Error ? err.message : String(err) } };
  }
}

function isPortAvailable(port, host) {
  return new Promise((resolve) => {
    const tester = net.createServer();
    tester.once('error', () => resolve(false));
    tester.once('listening', () => {
      tester.close(() => resolve(true));
    });
    tester.listen(port, host);
  });
}

async function isFrontendAndApiReady() {
  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 1000);
    const [healthRes, htmlRes] = await Promise.all([
      fetch(`${BASE_URL}/api/health`, { signal: controller.signal }),
      fetch(`${BASE_URL}/`, { signal: controller.signal }),
    ]);
    clearTimeout(timer);

    if (!healthRes.ok || !htmlRes.ok) return false;
    const health = await healthRes.json().catch(() => null);
    if (health?.ok !== true) return false;

    const html = await htmlRes.text();
    if (!html.includes('<div id="root">')) return false;

    const assetMatch = html.match(/src="(\/assets\/[^"]+)"/);
    if (assetMatch) {
      const assetRes = await fetch(`${BASE_URL}${assetMatch[1]}`, { method: 'HEAD' });
      if (!assetRes.ok) return false;
    }
    return true;
  } catch {
    return false;
  }
}

async function main() {
  const distIndex = path.join(ROOT_DIR, 'dist', 'index.html');
  if (!fs.existsSync(distIndex)) {
    notifyError('AI Prompt Manager', '缺少前端构建产物 dist/index.html，请先运行 npm run build。');
    process.exit(1);
  }

  // 1. Already running? Activate / re-open the existing app window only.
  if (await checkExistingApp()) {
    log(`[INFO] AI Prompt Manager is already running at ${BASE_URL}; no duplicate service started.`);
    const activated = await activateExistingWindow();
    if (activated.ok) {
      log(
        activated.data?.already_open === true
          ? '[OK] Existing app window activated.'
          : '[OK] App window was closed; it has been reopened for the running service.'
      );
    } else {
      log(`[WARN] Could not activate the app window: ${activated.data?.error || 'unknown error'}`);
    }
    process.exit(0);
  }

  // 2. Port must be free for a new instance.
  const portFree = await isPortAvailable(PORT, HOST);
  if (!portFree) {
    const message = `Port ${PORT} is already in use by another program. Close the conflicting program or set a different PORT environment variable. (端口 ${PORT} 已被其他程序占用)`;
    notifyError('AI Prompt Manager', message);
    process.exit(1);
  }

  // 3. Remove a stale PID file from a previous abnormal exit.
  const pidFile = path.join(DATA_DIR, 'app.pid');
  try {
    fs.rmSync(pidFile, { force: true });
  } catch {
    // ignore
  }

  // 4. Start the service. It opens the dedicated Edge app window itself.
  log(`[INFO] Starting AI Prompt Manager server on ${BASE_URL}...`);
  const serverProc = spawn(
    process.execPath,
    ['--experimental-strip-types', path.join(ROOT_DIR, 'server', 'index.ts')],
    {
      cwd: ROOT_DIR,
      stdio: DETACH ? 'ignore' : 'inherit',
      detached: DETACH,
      windowsHide: DETACH,
      env: { ...process.env, PORT: String(PORT) },
    }
  );
  if (DETACH) serverProc.unref();

  let earlyExitCode = null;
  serverProc.on('exit', (code) => {
    earlyExitCode = code ?? 1;
  });

  // 5. Wait for HTTP + frontend readiness with timeout.
  const deadline = Date.now() + READY_TIMEOUT_MS;
  let ready = false;
  while (Date.now() < deadline) {
    if (earlyExitCode !== null) {
      notifyError('AI Prompt Manager', `后台服务启动失败（退出码 ${earlyExitCode}），详见 data/server.log。`);
      process.exit(earlyExitCode || 1);
    }
    if (await isFrontendAndApiReady()) {
      ready = true;
      break;
    }
    await new Promise((r) => setTimeout(r, POLL_INTERVAL_MS));
  }

  if (!ready) {
    log(`[ERROR] Server did not become ready within ${READY_TIMEOUT_MS / 1000}s.`);
    try {
      serverProc.kill('SIGTERM');
    } catch {
      // ignore
    }
    notifyError('AI Prompt Manager', `服务在 ${READY_TIMEOUT_MS / 1000} 秒内未就绪，已取消启动。详见 data/server.log。`);
    process.exit(1);
  }

  log(`[OK] Service ready at ${BASE_URL}. Use stop.bat to stop the service and close the app window.`);

  if (DETACH) {
    // Hidden bootstrap: leave the detached service running and exit cleanly.
    process.exit(0);
  }

  console.log(`[OK] Server and frontend are ready. Dedicated app window: ${BASE_URL}`);
  console.log('[RUNNING] Use stop.bat to stop the service and close the app window safely.');

  const forwardSignal = (sig) => {
    if (!serverProc.killed) {
      serverProc.kill(sig);
    }
  };
  process.on('SIGINT', () => forwardSignal('SIGINT'));
  process.on('SIGTERM', () => forwardSignal('SIGTERM'));

  await new Promise((resolve) => {
    serverProc.on('exit', (code) => {
      process.exitCode = code ?? 0;
      resolve();
    });
  });
}

main().catch((err) => {
  log(`[ERROR] Launcher failed: ${err instanceof Error ? err.message : String(err)}`);
  notifyError('AI Prompt Manager', `启动器异常：${err instanceof Error ? err.message : String(err)}`);
  process.exit(1);
});
