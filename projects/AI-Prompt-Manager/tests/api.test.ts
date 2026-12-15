import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import type { Server } from 'node:http';
import { openDatabase } from '../server/db.ts';
import { seedDatabaseIfNeeded } from '../server/seedData.ts';
import { createApp } from '../server/app.ts';

describe('HTTP REST API Integration (Isolated DB)', () => {
  let tmpDir: string;
  let db: ReturnType<typeof openDatabase>;
  let server: Server;
  let baseUrl: string;

  beforeAll(async () => {
    tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'apm-api-'));
    const dbPath = path.join(tmpDir, 'api.db');
    const backupDir = path.join(tmpDir, 'backups');
    db = openDatabase(dbPath);
    seedDatabaseIfNeeded(db);
    const app = createApp(db, { dbPath, backupDir });
    await new Promise<void>((resolve) => {
      server = app.listen(0, '127.0.0.1', () => {
        const addr = server.address() as { port: number };
        baseUrl = `http://127.0.0.1:${addr.port}`;
        resolve();
      });
    });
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

  it('serves health & ecosystem manifest endpoints', async () => {
    const health = await fetch(`${baseUrl}/api/health`).then((r) => r.json());
    expect(health.ok).toBe(true);
    expect(health.version).toBe('0.1.0');

    const manifest = await fetch(`${baseUrl}/api/ecosystem/manifest`).then((r) => r.json());
    expect(manifest.local_only).toBe(true);
    expect(manifest.supported_clients).toContain('AI Workspace Manager');
  });

  it('performs full prompt lifecycle over HTTP', async () => {
    const createdRes = await fetch(`${baseUrl}/api/prompts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title: 'API 集成测试提示词',
        content: '## 任务目标\n\n测试 {{target}}。',
        kind: 'prompt',
      }),
    });
    expect(createdRes.status).toBe(201);
    const created = await createdRes.json();

    const snapRes = await fetch(`${baseUrl}/api/prompts/${created.id}/versions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ version_number: 'v0.2.0', changelog: '快照测试', status: 'published', is_stable: true }),
    });
    expect(snapRes.status).toBe(201);

    const renderRes = await fetch(`${baseUrl}/api/templates/render`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content: created.content, values: { target: '全链路' }, variables: [] }),
    });
    const rendered = await renderRes.json();
    expect(rendered.rendered).toContain('测试 全链路。');

    const delRes = await fetch(`${baseUrl}/api/prompts/${created.id}`, { method: 'DELETE' });
    expect(delRes.status).toBe(200);

    const restoreRes = await fetch(`${baseUrl}/api/prompts/${created.id}/restore`, { method: 'POST' });
    expect(restoreRes.status).toBe(200);
  });

  it('rejects path traversal on backup restore', async () => {
    const res = await fetch(`${baseUrl}/api/system/backups/restore`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ filename: '../../Windows/win.ini' }),
    });
    expect(res.status).toBe(400);
  });

  it('soft-deletes and restores a template over HTTP without touching shared modules', async () => {
    const modulesBefore = await fetch(`${baseUrl}/api/modules`).then((r) => r.json());
    const created = await fetch(`${baseUrl}/api/prompts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ kind: 'template', title: 'HTTP 删除模板测试', content: '模板 {{var_1}}' }),
    }).then((r) => r.json());

    const delRes = await fetch(`${baseUrl}/api/prompts/${created.id}`, { method: 'DELETE' });
    expect(delRes.status).toBe(200);

    const list = await fetch(`${baseUrl}/api/prompts?kind=template`).then((r) => r.json());
    expect(list.items.some((i: { id: string }) => i.id === created.id)).toBe(false);

    const deletedList = await fetch(`${baseUrl}/api/prompts?kind=template&deleted=true`).then((r) => r.json());
    expect(deletedList.items.some((i: { id: string }) => i.id === created.id)).toBe(true);

    const modulesAfter = await fetch(`${baseUrl}/api/modules`).then((r) => r.json());
    expect(modulesAfter.length).toBe(modulesBefore.length);

    const delAgain = await fetch(`${baseUrl}/api/prompts/${created.id}`, { method: 'DELETE' });
    expect(delAgain.status).toBe(404);

    const restoreRes = await fetch(`${baseUrl}/api/prompts/${created.id}/restore`, { method: 'POST' });
    expect(restoreRes.status).toBe(200);
    const restoredList = await fetch(`${baseUrl}/api/prompts?kind=template`).then((r) => r.json());
    expect(restoredList.items.some((i: { id: string }) => i.id === created.id)).toBe(true);
  });

  it('rejects deletion of preset shared modules and allows custom module deletion', async () => {
    const modules = await fetch(`${baseUrl}/api/modules`).then((r) => r.json());
    const preset = modules.find((m: { is_preset: boolean }) => m.is_preset);
    expect(preset).toBeTruthy();

    const presetDel = await fetch(`${baseUrl}/api/modules/${preset.id}`, { method: 'DELETE' });
    expect(presetDel.status).toBe(409);

    const modulesAfterReject = await fetch(`${baseUrl}/api/modules`).then((r) => r.json());
    expect(modulesAfterReject.some((m: { id: string }) => m.id === preset.id)).toBe(true);

    const created = await fetch(`${baseUrl}/api/modules`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: 'HTTP 自定义模块', module_type: '测试', content: '模块正文' }),
    }).then((r) => r.json());
    expect(created.is_preset).toBe(false);

    const customDel = await fetch(`${baseUrl}/api/modules/${created.id}`, { method: 'DELETE' });
    expect(customDel.status).toBe(200);
    const modulesAfterDelete = await fetch(`${baseUrl}/api/modules`).then((r) => r.json());
    expect(modulesAfterDelete.some((m: { id: string }) => m.id === created.id)).toBe(false);
  });

});
