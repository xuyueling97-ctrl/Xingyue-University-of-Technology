import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { spawn, spawnSync, type ChildProcess } from 'node:child_process';
import fs from 'node:fs';
import net from 'node:net';
import os from 'node:os';
import path from 'node:path';

describe('Startup Lifecycle, SPA Refresh & Persistence Regression', () => {
  let tmpDir: string;
  let dbPath: string;
  let backupDir: string;
  let serverProc: ChildProcess | null = null;
  const TEST_PORT = 3795;
  const BASE_URL = `http://127.0.0.1:${TEST_PORT}`;

  async function waitForReady(url: string, timeoutMs = 15000): Promise<void> {
    const deadline = Date.now() + timeoutMs;
    while (Date.now() < deadline) {
      try {
        const [h, r] = await Promise.all([
          fetch(`${url}/api/health`).then((x) => x.json()),
          fetch(`${url}/`).then((x) => x.text()),
        ]);
        if (h?.ok && r.includes('<div id="root">')) return;
      } catch {
        // retry
      }
      await new Promise((r) => setTimeout(r, 150));
    }
    throw new Error(`Server at ${url} did not become ready within ${timeoutMs}ms`);
  }

  function startServer(): ChildProcess {
    return spawn(process.execPath, ['--experimental-strip-types', 'server/index.ts'], {
      cwd: process.cwd(),
      env: {
        ...process.env,
        PORT: String(TEST_PORT),
        APM_DB_PATH: dbPath,
        APM_BACKUP_DIR: backupDir,
      },
      stdio: 'pipe',
    });
  }

  async function stopServer(proc: ChildProcess | null): Promise<void> {
    if (!proc || proc.killed || proc.exitCode !== null) return;
    await new Promise<void>((resolve) => {
      proc.once('exit', () => resolve());
      proc.kill('SIGTERM');
      setTimeout(() => resolve(), 3000);
    });
  }

  beforeAll(async () => {
    tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'apm-lifecycle-'));
    dbPath = path.join(tmpDir, 'lifecycle.db');
    backupDir = path.join(tmpDir, 'backups');
    serverProc = startServer();
    await waitForReady(BASE_URL);
  });

  afterAll(async () => {
    await stopServer(serverProc);
    fs.rmSync(tmpDir, { recursive: true, force: true });
  });

  it('handles 20 consecutive homepage refreshes and all 10 SPA route refreshes', async () => {
    for (let i = 0; i < 20; i++) {
      const res = await fetch(`${BASE_URL}/`);
      expect(res.status).toBe(200);
      const html = await res.text();
      expect(html).toContain('<div id="root">');
    }

    const spaRoutes = [
      '/dashboard',
      '/library',
      '/templates',
      '/editor',
      '/assembler',
      '/versions',
      '/models',
      '/evaluations',
      '/trash',
      '/settings',
    ];
    for (const route of spaRoutes) {
      const res = await fetch(`${BASE_URL}${route}`);
      expect(res.status).toBe(200);
      const html = await res.text();
      expect(html).toContain('<div id="root">');
    }
  });

  it('serves built frontend assets and all core APIs', async () => {
    const html = await fetch(`${BASE_URL}/`).then((r) => r.text());
    const scriptMatch = html.match(/src="(\/assets\/[^"]+)"/);
    expect(scriptMatch).not.toBeNull();
    if (scriptMatch) {
      const assetRes = await fetch(`${BASE_URL}${scriptMatch[1]}`);
      expect(assetRes.status).toBe(200);
    }

    const endpoints = [
      '/api/health',
      '/api/dashboard',
      '/api/prompts',
      '/api/categories',
      '/api/models',
      '/api/modules',
      '/api/evaluations',
      '/api/system/integrity',
    ];
    for (const ep of endpoints) {
      const res = await fetch(`${BASE_URL}${ep}`);
      expect(res.status).toBe(200);
    }
  });

  it('detects port conflict when another program occupies the port', async () => {
    const busyPort = 3796;
    const dummy = net.createServer();
    await new Promise<void>((resolve) => dummy.listen(busyPort, '127.0.0.1', () => resolve()));

    const res = spawnSync(process.execPath, ['scripts/launch.mjs'], {
      cwd: process.cwd(),
      env: { ...process.env, PORT: String(busyPort) },
      encoding: 'utf8',
    });

    dummy.close();
    expect(res.status).toBe(1);
    expect(res.stderr).toContain(`Port ${busyPort} is already in use`);
  });

  it('preserves data across clean shutdown and immediate restart on the same port', async () => {
    const created = await fetch(`${BASE_URL}/api/prompts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: '重启持久性测试', content: '重启后仍需存在' }),
    }).then((r) => r.json());
    expect(created.id).toBeTruthy();

    await stopServer(serverProc);

    // Immediate restart on the exact same port
    serverProc = startServer();
    await waitForReady(BASE_URL);

    const fetched = await fetch(`${BASE_URL}/api/prompts/${created.id}`).then((r) => r.json());
    expect(fetched.title).toBe('重启持久性测试');

    const integrity = await fetch(`${BASE_URL}/api/system/integrity`).then((r) => r.json());
    expect(integrity.ok).toBe(true);
  });

  it('persists template soft-deletion across a restart and keeps shared modules intact', async () => {
    const modulesBefore = await fetch(`${BASE_URL}/api/modules`).then((r) => r.json());
    const created = await fetch(`${BASE_URL}/api/prompts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ kind: 'template', title: '重启删除持久性测试', content: '删除后重启仍应保持删除状态' }),
    }).then((r) => r.json());

    const delRes = await fetch(`${BASE_URL}/api/prompts/${created.id}`, { method: 'DELETE' });
    expect(delRes.status).toBe(200);

    await stopServer(serverProc);
    serverProc = startServer();
    await waitForReady(BASE_URL);

    const activeTemplates = await fetch(`${BASE_URL}/api/prompts?kind=template`).then((r) => r.json());
    expect(activeTemplates.items.some((i: { id: string }) => i.id === created.id)).toBe(false);

    const deletedTemplates = await fetch(`${BASE_URL}/api/prompts?kind=template&deleted=true`).then((r) => r.json());
    expect(deletedTemplates.items.some((i: { id: string }) => i.id === created.id)).toBe(true);

    const fetched = await fetch(`${BASE_URL}/api/prompts/${created.id}`).then((r) => r.json());
    expect(fetched.deleted_at).not.toBeNull();

    const modulesAfter = await fetch(`${BASE_URL}/api/modules`).then((r) => r.json());
    expect(modulesAfter.length).toBe(modulesBefore.length);

    const restoreRes = await fetch(`${BASE_URL}/api/prompts/${created.id}/restore`, { method: 'POST' });
    expect(restoreRes.status).toBe(200);
  });

  it('creates a backup and restores a deleted template from it', async () => {
    const created = await fetch(`${BASE_URL}/api/prompts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ kind: 'template', title: '备份恢复模板测试', content: '备份内容' }),
    }).then((r) => r.json());

    const backupRes = await fetch(`${BASE_URL}/api/system/backups`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ label: 'lifecycle-restore-test' }),
    });
    expect(backupRes.status).toBe(201);
    const backup = await backupRes.json();

    const delRes = await fetch(`${BASE_URL}/api/prompts/${created.id}`, { method: 'DELETE' });
    expect(delRes.status).toBe(200);

    const restoreRes = await fetch(`${BASE_URL}/api/system/backups/restore`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filename: backup.filename }),
    });
    expect(restoreRes.status).toBe(200);

    const fetched = await fetch(`${BASE_URL}/api/prompts/${created.id}`).then((r) => r.json());
    expect(fetched.title).toBe('备份恢复模板测试');
    expect(fetched.deleted_at).toBeNull();

    const integrity = await fetch(`${BASE_URL}/api/system/integrity`).then((r) => r.json());
    expect(integrity.ok).toBe(true);
  });
});
