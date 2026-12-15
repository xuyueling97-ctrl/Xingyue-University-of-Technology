import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { spawn, spawnSync, type ChildProcess } from 'node:child_process';
import fs from 'node:fs';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';

describe('start.bat / stop.bat lifecycle (3 rounds + duplicate stop)', () => {
  let tmpDir: string;
  let dbPath: string;
  let backupDir: string;
  let launcher: ChildProcess | null = null;
  const PORT = 3803;
  const BASE_URL = `http://127.0.0.1:${PORT}`;

  const env = () => ({
    ...process.env,
    PORT: String(PORT),
    APM_DB_PATH: dbPath,
    APM_BACKUP_DIR: backupDir,
    // Keep the dedicated browser profile inside the temp dir so tests can
    // never touch the user's real app window.
    APM_BROWSER_DIR: path.join(tmpDir, 'browser'),
    APM_NO_BROWSER: '1',
  });

  async function waitForReady(timeoutMs = 20000): Promise<void> {
    const deadline = Date.now() + timeoutMs;
    while (Date.now() < deadline) {
      try {
        const res = await fetch(`${BASE_URL}/api/health`);
        const data = await res.json().catch(() => ({}));
        if (res.ok && data?.ok === true) return;
      } catch {
        // retry
      }
      await new Promise((r) => setTimeout(r, 150));
    }
    throw new Error(`Server at ${BASE_URL} did not become ready within ${timeoutMs}ms`);
  }

  async function waitForStopped(timeoutMs = 20000): Promise<void> {
    const deadline = Date.now() + timeoutMs;
    while (Date.now() < deadline) {
      let open = false;
      await new Promise<void>((resolve) => {
        const socket = net.createConnection({ host: '127.0.0.1', port: PORT });
        const finish = () => {
          socket.destroy();
          resolve();
        };
        socket.setTimeout(500);
        socket.once('connect', () => { open = true; finish(); });
        socket.once('error', finish);
        socket.once('timeout', finish);
      });
      if (!open && !fs.existsSync(path.join(tmpDir, 'app.pid'))) return;
      await new Promise((r) => setTimeout(r, 200));
    }
    throw new Error(`Server at ${BASE_URL} did not stop within ${timeoutMs}ms`);
  }

  function start() {
    launcher = spawn(process.execPath, ['scripts/launch.mjs'], {
      cwd: process.cwd(),
      env: env(),
      stdio: 'pipe',
    });
    return launcher;
  }

  function stop(): ReturnType<typeof spawnSync> {
    return spawnSync(process.execPath, ['scripts/stop.mjs'], {
      cwd: process.cwd(),
      env: env(),
      encoding: 'utf8',
      timeout: 30000,
    });
  }

  beforeAll(() => {
    tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'apm-stop-lifecycle-'));
    dbPath = path.join(tmpDir, 'lifecycle.db');
    backupDir = path.join(tmpDir, 'backups');
  });

  afterAll(async () => {
    if (launcher && launcher.exitCode === null) {
      spawnSync(process.execPath, ['scripts/stop.mjs'], { cwd: process.cwd(), env: env(), timeout: 30000 });
      await new Promise<void>((resolve) => {
        if (launcher?.exitCode !== null) return resolve();
        launcher?.once('exit', () => resolve());
        setTimeout(resolve, 5000);
      });
    }
    fs.rmSync(tmpDir, { recursive: true, force: true });
  });

  it('runs three start/stop rounds with duplicate launch and duplicate stop protection', async () => {
    const sentinel = spawn(process.execPath, ['-e', 'setTimeout(()=>{},60000)'], { stdio: 'ignore' });
    try {
      for (let round = 1; round <= 3; round++) {
        const proc = start();
        await waitForReady();

        const pidRaw = fs.readFileSync(path.join(tmpDir, 'app.pid'), 'utf8');
        const pidInfo = JSON.parse(pidRaw) as {
          node: number;
          edge: number | null;
          port: number;
          script: string;
          browser_profile: string;
        };
        expect(pidInfo.node).toBeGreaterThan(0);
        expect(pidInfo.port).toBe(PORT);
        expect(pidInfo.script.replace(/\\/g, '/')).toContain('/server/index.ts');
        // PID record must carry the dedicated browser profile used for identity checks.
        expect(pidInfo.browser_profile.replace(/\\/g, '/')).toContain('/browser');

        // Duplicate launch must not start a second service; existing instance stays healthy.
        const duplicate = spawnSync(process.execPath, ['scripts/launch.mjs'], {
          cwd: process.cwd(),
          env: env(),
          encoding: 'utf8',
          timeout: 10000,
        });
        expect(duplicate.status).toBe(0);
        expect(duplicate.stdout).toContain('already running');
        expect((await fetch(`${BASE_URL}/api/health`)).ok).toBe(true);
        expect(fs.readFileSync(path.join(tmpDir, 'app.pid'), 'utf8')).toBe(pidRaw);

        const stopped = stop();
        expect(stopped.status).toBe(0);
        expect(stopped.stdout).toContain('stopped safely');
        await waitForStopped();
        await new Promise<void>((resolve) => {
          if (proc.exitCode !== null) return resolve();
          proc.once('exit', () => resolve());
          setTimeout(resolve, 5000);
        });
        expect(proc.exitCode).not.toBeNull();

        // Duplicate stop must be a no-op with exit code 0.
        const duplicateStop = stop();
        expect(duplicateStop.status).toBe(0);
        expect(duplicateStop.stdout).toContain('No running instance found');

        expect(fs.existsSync(path.join(tmpDir, 'app.pid'))).toBe(false);
      }

      // Unrelated Node.js process must survive all three rounds.
      expect(sentinel.exitCode).toBeNull();
      expect(sentinel.killed).toBe(false);
      expect(typeof sentinel.pid).toBe('number');
      process.kill(sentinel.pid!, 0);
    } finally {
      try { sentinel.kill(); } catch { /* ignore */ }
    }
  }, 120000);
});
