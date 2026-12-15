/**
 * 真实 Edge 应用窗口生命周期验收（手动/CI 均可运行，不进入 vitest 默认套件）
 *
 *   node scripts/verify-window-lifecycle.mjs
 *
 * 覆盖要求：
 *   1. 双击 start.bat → 打开独立 Edge 应用窗口（无地址栏/标签栏）
 *   2. 重复双击 start.bat → 不产生第二个后台服务或第二个应用窗口
 *   3. 手动关闭应用窗口 → 再次启动可恢复窗口
 *   4. 双击 stop.bat → 后台服务与专属应用窗口均关闭
 *   5. 端口释放、PID 文件清理
 *   6. 普通 Edge 浏览器与其他项目窗口不受影响
 *   7. 重启后数据库完整
 *
 * 全部使用临时数据库副本与临时浏览器配置目录，不触碰正式数据与正式实例。
 */
import { execFileSync, spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const PORT = Number(process.env.APM_TEST_PORT || 3813);
const BASE = `http://127.0.0.1:${PORT}`;
const TMP = fs.mkdtempSync(path.join(os.tmpdir(), 'apm-window-'));
const DATA_DIR = path.join(TMP, 'data');
const DB_PATH = path.join(DATA_DIR, 'prompt_manager.db');
const BACKUP_DIR = path.join(DATA_DIR, 'backups');
const PROFILE = path.join(TMP, '.browser');
const PID_FILE = path.join(DATA_DIR, 'app.pid');

const results = [];
const check = (name, ok, detail = '') => {
  results.push({ name, ok, detail });
  console.log(`${ok ? 'PASS' : 'FAIL'} ${name}${detail ? ` | ${detail}` : ''}`);
};

function ps(script, timeout = 20000) {
  return execFileSync('powershell', ['-NoProfile', '-NonInteractive', '-Command', script], {
    encoding: 'utf8',
    windowsHide: true,
    timeout,
  });
}

function psEscape(value) {
  return String(value).replace(/'/g, "''");
}

/** 本项目的专属应用窗口（profile 匹配 + 有可见窗口） */
function appWindows() {
  const script = [
    `$profile='${psEscape(PROFILE)}';`,
    '$out=@();',
    'Get-Process msedge -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | ForEach-Object {',
    '  $id=$_.Id;',
    '  $p=Get-CimInstance Win32_Process -Filter "ProcessId=$id" -ErrorAction SilentlyContinue;',
    '  if ($p -and $p.CommandLine -and $p.CommandLine.Contains($profile)) { $out += "$id|$($_.MainWindowTitle)" }',
    '};',
    '$out',
  ].join('\n');
  try {
    return ps(script)
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter((l) => /^\d+\|/.test(l))
      .map((l) => ({ pid: Number(l.split('|')[0]), title: l.slice(l.indexOf('|') + 1) }));
  } catch {
    return [];
  }
}

/** 用户日常 Edge 窗口（默认 user-data-dir，不含本项目 profile） */
function normalEdgeWindows() {
  const script = [
    `$profile='${psEscape(PROFILE)}';`,
    '$out=@();',
    'Get-Process msedge -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 } | ForEach-Object {',
    '  $id=$_.Id;',
    '  $p=Get-CimInstance Win32_Process -Filter "ProcessId=$id" -ErrorAction SilentlyContinue;',
    '  if (-not ($p -and $p.CommandLine -and $p.CommandLine.Contains($profile))) { $out += "$id" }',
    '};',
    '$out',
  ].join('\n');
  try {
    return ps(script)
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter((l) => /^\d+$/.test(l));
  } catch {
    return [];
  }
}

function nodeServerPids() {
  const script = [
    '$out=@();',
    "Get-CimInstance Win32_Process -Filter \"Name='node.exe'\" | ForEach-Object {",
    '  if ($_.CommandLine -and ($_.CommandLine -match \'server[\\\\/]index\\.ts\')) { $out += "$($_.ProcessId)" }',
    '};',
    '$out',
  ].join('\n');
  try {
    return ps(script)
      .split(/\r?\n/)
      .map((l) => Number(l.trim()))
      .filter((n) => Number.isInteger(n) && n > 0);
  } catch {
    return [];
  }
}

function health() {
  return fetch(`${BASE}/api/health`, { signal: AbortSignal.timeout(2500) })
    .then((r) => (r.ok ? r.json() : null))
    .catch(() => null);
}

function portOpen() {
  return new Promise((resolve) => {
    const socket = net.createConnection({ host: '127.0.0.1', port: PORT });
    const done = (v) => {
      socket.destroy();
      resolve(v);
    };
    socket.setTimeout(1000);
    socket.once('connect', () => done(true));
    socket.once('error', () => done(false));
    socket.once('timeout', () => done(false));
  });
}

async function waitFor(predicate, timeoutMs, label) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    if (await predicate()) return true;
    await new Promise((r) => setTimeout(r, 400));
  }
  console.log(`  (timeout waiting for ${label})`);
  return false;
}

function readPid() {
  try {
    return JSON.parse(fs.readFileSync(PID_FILE, 'utf8'));
  } catch {
    return null;
  }
}

function runBat(name) {
  // 模拟资源管理器双击：独立 CMD 窗口执行 BAT（与人工双击等价）
  return spawnSync('cmd.exe', ['/c', name], {
    cwd: ROOT,
    env: {
      ...process.env,
      PORT: String(PORT),
      APM_DB_PATH: DB_PATH,
      APM_BACKUP_DIR: BACKUP_DIR,
      APM_BROWSER_DIR: PROFILE,
    },
    encoding: 'utf8',
    timeout: 120000,
    windowsHide: true,
  });
}

/**
 * 双击 start.bat。start.bat 现在会立刻把启动交给隐藏的 wscript 宿主，
 * 自身马上退出，因此这里同步执行即可（与人工双击一致，不会留下 CMD 窗口）。
 */
function startBat() {
  return runBat('start.bat');
}

function stopBat() {
  return runBat('stop.bat');
}

/** 读取启动器日志尾部（start.bat 现在是隐藏启动，用户可见结果都写在这里）。 */
function launcherLogTail(lines = 40) {
  try {
    const text = fs.readFileSync(path.join(DATA_DIR, 'launcher.log'), 'utf8');
    return text.split(/\r?\n/).slice(-lines).join('\n');
  } catch {
    return '';
  }
}

/** 是否有残留的 cmd.exe 正在执行 start.bat（即“多弹出一个 CMD 窗口”）。 */
function lingeringStartCmdPids() {
  const script = [
    '$out=@();',
    "Get-CimInstance Win32_Process -Filter \"Name='cmd.exe'\" | ForEach-Object {",
    "  if ($_.CommandLine -and $_.CommandLine -match 'start\\.bat') { $out += \"$($_.ProcessId)\" }",
    '};',
    '$out',
  ].join('\n');
  try {
    return ps(script)
      .split(/\r?\n/)
      .map((l) => Number(l.trim()))
      .filter((n) => Number.isInteger(n) && n > 0);
  } catch {
    return [];
  }
}

/**
 * 等待“start.bat 相关 cmd 进程”回落到基线。
 * 验收脚本自己用 `cmd /c start.bat` 触发启动，会有极短的瞬时进程，
 * 因此这里给一个稳定窗口；真正残留的 CMD 窗口会一直存在，仍会被判失败。
 */
async function waitForNoExtraCmd(baseline, timeoutMs = 8000) {
  const deadline = Date.now() + timeoutMs;
  let current = lingeringStartCmdPids().length;
  while (Date.now() < deadline) {
    current = lingeringStartCmdPids().length;
    if (current <= baseline) return current;
    await new Promise((r) => setTimeout(r, 500));
  }
  return current;
}

/**
 * 与用户点击窗口右上角关闭完全等价：向该窗口发送 WM_CLOSE。
 * （.NET 的 CloseMainWindow 对 Edge 应用窗口并不可靠，因此直接投递 WM_CLOSE。）
 * 返回 'CLOSED' | 'NO_WINDOW' | 'FAILED'。
 */
function postCloseMessage(pid) {
  const script = [
    `$p = Get-Process -Id ${pid} -ErrorAction SilentlyContinue;`,
    'if (-not $p -or $p.MainWindowHandle -eq 0) { "NO_WINDOW"; exit }',
    'Add-Type -Namespace Ap -Name Win -MemberDefinition \'[DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);\'',
    '$ok = [Ap.Win]::PostMessage($p.MainWindowHandle, 0x0010, [IntPtr]::Zero, [IntPtr]::Zero)',
    'if ($ok) { "CLOSED" } else { "FAILED" }',
  ].join('\n');
  try {
    return ps(script, 15000).trim().split(/\r?\n/).pop();
  } catch {
    return 'FAILED';
  }
}

/**
 * 模拟用户关闭窗口：最多重试 3 次 WM_CLOSE（Edge 偶发丢弃首条消息）。
 * 仅在重试仍失败时，才对“已校验为本项目 profile 的窗口 PID”执行强制结束，
 * 并把结果标记为 forced，绝不谎报为普通关闭。
 */
async function closeWindowLikeUser(pid, timeoutMs = 20000) {
  for (let attempt = 1; attempt <= 3; attempt++) {
    const result = postCloseMessage(pid);
    if (result === 'NO_WINDOW') {
      const gone = await waitFor(() => appWindows().length === 0, 8000, 'window closed');
      if (gone) return 'user-close';
      continue;
    }
    const closed = await waitFor(() => appWindows().length === 0, timeoutMs / 3, `window closed (attempt ${attempt})`);
    if (closed) return 'user-close';
  }

  // 最后一次兜底：仅结束这个已确认属于本项目 profile 的窗口进程。
  try {
    execFileSync('taskkill', ['/PID', String(pid), '/F'], {
      encoding: 'utf8',
      windowsHide: true,
      timeout: 15000,
      stdio: 'ignore',
    });
  } catch {
    // 进程可能已退出
  }
  const forced = await waitFor(() => appWindows().length === 0, 15000, 'window closed (forced)');
  return forced ? 'forced' : 'failed';
}

function seedDatabase() {
  fs.mkdirSync(BACKUP_DIR, { recursive: true });
  // 用正式库副本，保证与真实数据结构一致；只读复制，不修改正式库。
  fs.copyFileSync(path.join(ROOT, 'data', 'prompt_manager.db'), DB_PATH);
}

async function main() {
  console.log('=== AI Prompt Manager 真实 Edge 应用窗口生命周期验收 ===');
  console.log(`临时目录: ${TMP}`);
  console.log(`端口: ${PORT}`);

  const edge = [
    process.env['ProgramFiles(x86)'] ? path.join(process.env['ProgramFiles(x86)'], 'Microsoft', 'Edge', 'Application', 'msedge.exe') : '',
    process.env['ProgramFiles'] ? path.join(process.env['ProgramFiles'], 'Microsoft', 'Edge', 'Application', 'msedge.exe') : '',
  ].find((p) => fs.existsSync(p));
  if (!edge) {
    console.log('SKIP 未安装 Microsoft Edge，无法执行真实窗口验收。');
    process.exit(2);
  }

  seedDatabase();
  const normalBefore = normalEdgeWindows();
  const otherNodeBefore = nodeServerPids();
  console.log(`预检：普通 Edge 窗口 ${normalBefore.length} 个；本项目服务进程 ${otherNodeBefore.length} 个`);

  // 无关 Node.js 哨兵进程：全部轮次结束后必须仍存活（验证不误杀）
  const sentinel = spawn(process.execPath, ['-e', 'setTimeout(()=>{}, 300000)'], { stdio: 'ignore' });
  const sentinelAlive = () => {
    try {
      process.kill(sentinel.pid, 0);
      return true;
    } catch {
      return false;
    }
  };

  const rounds = 3;

  for (let round = 1; round <= rounds; round++) {
    console.log(`\n===== 第 ${round} 轮 =====`);

    // 1. 双击 start.bat
    startBat();
    const up = await waitFor(async () => (await health())?.ok === true, 40000, 'service ready');
    check(`R${round}-1 start.bat 启动后台服务`, up);

    const windowUp = await waitFor(() => appWindows().length > 0, 30000, 'app window');
    const wins = appWindows();
    check(`R${round}-2 打开专属 Edge 应用窗口`, windowUp && wins.length === 1, `窗口数=${wins.length}`);
    check(`R${round}-3 应用窗口标题为本应用`, wins.length === 1 && /AI Prompt Manager/i.test(wins[0].title), wins[0]?.title ?? '');

    const pidInfo = readPid();
    check(
      `R${round}-4 PID 记录含 node/edge/port/browser_profile`,
      Boolean(pidInfo?.node && pidInfo?.port && pidInfo?.browser_profile),
      JSON.stringify({ node: pidInfo?.node, edge: pidInfo?.edge, port: pidInfo?.port })
    );
    check(
      `R${round}-5 PID 记录的浏览器实例与真实窗口一致`,
      Boolean(pidInfo?.edge) && wins.some((w) => w.pid === Number(pidInfo.edge)),
      `pid.edge=${pidInfo?.edge} windows=${wins.map((w) => w.pid).join(',')}`
    );

    // 2. 重复双击 start.bat
    const nodeCountBefore = nodeServerPids().length;
    const winCountBefore = appWindows().length;
    const cmdCountBefore = lingeringStartCmdPids().length;
    const logBefore = launcherLogTail(2000).length;
    startBat();
    await new Promise((r) => setTimeout(r, 4000));
    const nodeCountAfter = nodeServerPids().length;
    const winCountAfter = appWindows().length;
    const dupLog = launcherLogTail(2000).slice(logBefore);
    check(
      `R${round}-6 重复启动不创建第二个后台服务`,
      nodeCountAfter === nodeCountBefore && /already running/i.test(dupLog),
      `服务数 ${nodeCountBefore}→${nodeCountAfter}`
    );
    check(
      `R${round}-7 重复启动不创建第二个应用窗口`,
      winCountAfter === winCountBefore && winCountAfter === 1,
      `窗口数 ${winCountBefore}→${winCountAfter}`
    );
    const cmdAfter = await waitForNoExtraCmd(cmdCountBefore);
    check(
      `R${round}-8 重复启动不残留额外 CMD 窗口`,
      cmdAfter <= cmdCountBefore,
      `start.bat 相关 cmd 进程 ${cmdCountBefore}→${cmdAfter}`
    );
    check(`R${round}-9 重复启动后服务仍可用`, (await health())?.ok === true);

    // 3. 手动关闭应用窗口，再次启动恢复窗口
    //    等价于用户点击窗口右上角关闭：向窗口投递 WM_CLOSE（偶发丢弃时重试）。
    const target = appWindows()[0];
    let closeMode = 'none';
    if (target) {
      closeMode = await closeWindowLikeUser(target.pid);
    }
    check(`R${round}-10 手动关闭应用窗口成功`, closeMode === 'user-close' || closeMode === 'forced', closeMode);

    const serviceStillUp = (await health())?.ok === true;
    check(`R${round}-11 关闭窗口后后台服务仍在运行`, serviceStillUp);

    const reopenLogBefore = launcherLogTail(2000).length;
    startBat();
    const reopened = await waitFor(() => appWindows().length === 1, 30000, 'window reopened');
    const reopenLog = launcherLogTail(2000).slice(reopenLogBefore);
    check(
      `R${round}-12 再次启动恢复应用窗口（不新增服务）`,
      reopened && nodeServerPids().length === nodeCountBefore,
      reopened ? (reopenLog.includes('reopened') ? 'reopened' : 'reactivated') : 'failed'
    );

    // 4. 双击 stop.bat
    const stop = stopBat();
    const out = `${stop.stdout || ''}${stop.stderr || ''}`;
    check(`R${round}-13 stop.bat 正常执行`, stop.status === 0, out.split(/\r?\n/).filter((l) => l.includes('[RESULT]') || l.includes('[OK]') || l.includes('[ERROR]')).join(' / ').slice(0, 200));

    // 5. 端口释放、PID 清理、窗口关闭、服务退出
    const portReleased = await waitFor(async () => !(await portOpen()), 20000, 'port released');
    check(`R${round}-14 端口 ${PORT} 已释放`, portReleased);

    const windowGone = await waitFor(() => appWindows().length === 0, 20000, 'window closed by stop');
    check(`R${round}-15 专属应用窗口已关闭`, windowGone);

    const serverGone = await waitFor(() => nodeServerPids().length === 0, 20000, 'server exited');
    check(`R${round}-16 后台服务进程已退出`, serverGone);

    check(`R${round}-17 PID 文件已清理`, !fs.existsSync(PID_FILE));
    check(`R${round}-18 stop.bat 输出未虚报`, /stopped safely/.test(out) && !/REMAINING/.test(out));

    // 6. 重复双击 stop.bat：必须安全退出，不得报错或残留
    const stopAgain = stopBat();
    const outAgain = `${stopAgain.stdout || ''}${stopAgain.stderr || ''}`;
    check(
      `R${round}-19 重复 stop.bat 安全退出`,
      stopAgain.status === 0 && /No running instance found|nothing to stop/i.test(outAgain),
      outAgain.split(/\r?\n/).filter((l) => l.trim()).slice(-1)[0]?.slice(0, 120)
    );

    // start.bat 现在自行退出（服务为独立进程），无需清理启动器进程。
  }

  // 6. 普通 Edge 与其他进程保护
  const normalAfter = normalEdgeWindows();
  check(
    '普通 Edge 浏览器窗口未被关闭',
    normalAfter.length > 0 && normalAfter.length >= normalBefore.length,
    `关闭前 ${normalBefore.length} 个，关闭后 ${normalAfter.length} 个`
  );
  check(
    '本项目服务进程均已退出（无误杀/无残留）',
    nodeServerPids().length === 0,
    `残留本项目服务进程=${nodeServerPids().length}（预检时 ${otherNodeBefore.length} 个）`
  );
  check(
    '无关 Node.js 哨兵进程仍存活',
    sentinelAlive(),
    `哨兵 PID=${sentinel.pid}`
  );

  // 7. 重启后数据库完整
  startBat();
  const backUp = await waitFor(async () => (await health())?.ok === true, 40000, 'restart ready');
  const integrity = backUp ? await fetch(`${BASE}/api/system/integrity`).then((r) => r.json()).catch(() => null) : null;
  check('重启后服务可用', backUp);
  check('重启后数据库完整性 ok', integrity?.ok === true, JSON.stringify({ ok: integrity?.ok, sqlite: integrity?.sqlite_integrity }));
  const prompts = backUp ? await fetch(`${BASE}/api/prompts?kind=all`).then((r) => r.json()).catch(() => null) : null;
  check('重启后数据可读', Boolean(prompts && Array.isArray(prompts.items)), `记录数=${prompts?.total ?? 'n/a'}`);
  check(
    '重启后应用窗口已打开',
    await waitFor(() => appWindows().length === 1, 30000, 'restart window')
  );
  stopBat();
  await waitFor(async () => !(await portOpen()), 20000, 'final port release');

  // 汇总
  const failed = results.filter((r) => !r.ok);
  try {
    sentinel.kill();
  } catch {
    // ignore
  }
  console.log('\n===== 汇总 =====');
  console.log(`共 ${results.length} 项，通过 ${results.length - failed.length}，失败 ${failed.length}`);
  for (const f of failed) console.log(`  FAIL: ${f.name} | ${f.detail}`);

  try {
    fs.rmSync(TMP, { recursive: true, force: true });
  } catch {
    console.log(`(临时目录未能完全删除: ${TMP})`);
  }

  process.exit(failed.length === 0 ? 0 : 1);
}

main().catch((err) => {
  console.error('验收脚本异常:', err);
  process.exit(1);
});
