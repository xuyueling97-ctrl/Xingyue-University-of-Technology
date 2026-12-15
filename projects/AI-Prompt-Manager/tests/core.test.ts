import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {
  checkIntegrity,
  createBackup,
  openDatabase,
  resolveSafeBackupPath,
  validateBackupFile,
} from '../server/db.ts';
import { seedDatabaseIfNeeded } from '../server/seedData.ts';
import { PromptRepository } from '../server/repository.ts';
import { renderTemplate } from '../server/templateEngine.ts';
import { lintPrompt } from '../server/lintEngine.ts';
import { commitImport, exportPromptsToFormat, previewImport } from '../server/importExport.ts';

describe('AI Prompt Manager Core Engine (Isolated DB)', () => {
  let tmpDir: string;
  let dbPath: string;
  let backupDir: string;
  let db: ReturnType<typeof openDatabase>;
  let repo: PromptRepository;

  beforeEach(() => {
    tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'apm-test-'));
    dbPath = path.join(tmpDir, 'test.db');
    backupDir = path.join(tmpDir, 'backups');
    db = openDatabase(dbPath);
    seedDatabaseIfNeeded(db);
    repo = new PromptRepository(db);
  });

  afterEach(() => {
    try {
      db.close();
    } catch {
      // ignore
    }
    fs.rmSync(tmpDir, { recursive: true, force: true });
  });

  it('seeds 15 preset categories, 14 models/clients, 12 modules, and 15 preset templates without fake stats', () => {
    const categories = repo.listCategories();
    const models = repo.listModels();
    const modules = repo.listModules();
    const templates = repo.listPrompts({ kind: 'template' });

    expect(categories.length).toBeGreaterThanOrEqual(15);
    expect(models.length).toBeGreaterThanOrEqual(14);
    expect(modules.length).toBeGreaterThanOrEqual(12);
    expect(templates.total).toBe(15);

    for (const tpl of templates.items) {
      expect(tpl.is_preset).toBe(true);
      expect(tpl.usage_count).toBe(0);
      expect(tpl.manual_rating).toBeNull();
    }
  });

  it('supports prompt CRUD, ultra-long Chinese markdown integrity, duplicate, trash & restore', () => {
    const longContent = '# 超长开发任务书\n\n' + '这是一段包含特殊符号 `<div>$&</div>` 与中文规范的测试段落。\n'.repeat(400);
    const created = repo.createPrompt({
      title: '超长任务书测试',
      content: longContent,
      summary: '验证长文本完整性',
      tags: ['测试', '长文本'],
    });

    expect(created.content).toBe(longContent);
    expect(created.content.length).toBeGreaterThan(10000);

    const copy = repo.duplicatePrompt(created.id)!;
    expect(copy.title).toContain('副本');
    expect(copy.content).toBe(longContent);

    expect(repo.softDeletePrompt(copy.id)).toBe(true);
    expect(repo.listPrompts({ deleted: true }).items.some((i) => i.id === copy.id)).toBe(true);
    expect(repo.restoreDeletedPrompt(copy.id)).toBe(true);
    expect(repo.listPrompts({ deleted: false }).items.some((i) => i.id === copy.id)).toBe(true);
  });

  it('soft-deletes only the selected template and restores it without touching shared modules or other templates', () => {
    const modulesBefore = repo.listModules();
    const templatesBefore = repo.listPrompts({ kind: 'template' }).total;
    const target = repo.createPrompt({ kind: 'template', title: '待删除模板', content: '模板正文 {{var_1}}' });
    const keeper = repo.createPrompt({ kind: 'template', title: '保留模板', content: '保留正文' });

    expect(repo.listPrompts({ kind: 'template' }).total).toBe(templatesBefore + 2);
    expect(repo.softDeletePrompt(target.id)).toBe(true);
    expect(repo.listPrompts({ kind: 'template' }).total).toBe(templatesBefore + 1);
    expect(repo.listPrompts({ kind: 'template' }).items.some((i) => i.id === target.id)).toBe(false);
    expect(repo.listPrompts({ kind: 'template', deleted: true }).items.some((i) => i.id === target.id)).toBe(true);
    expect(repo.getPromptById(keeper.id)?.deleted_at).toBeNull();
    expect(repo.listModules().length).toBe(modulesBefore.length);
    expect(repo.listModules().every((m) => m.is_preset)).toBe(true);

    // Deleting an already-deleted template must not report success again.
    expect(repo.softDeletePrompt(target.id)).toBe(false);
    expect(repo.restoreDeletedPrompt(target.id)).toBe(true);
    expect(repo.listPrompts({ kind: 'template' }).total).toBe(templatesBefore + 2);
  });

  it('deletes only custom modules and refuses to delete preset shared modules', () => {
    const preset = repo.listModules().find((m) => m.is_preset)!;
    expect(repo.deleteModule(preset.id)).toBe(false);
    expect(repo.listModules().some((m) => m.id === preset.id)).toBe(true);

    const custom = repo.createModule({
      name: '自定义测试模块',
      module_type: '测试模块',
      content: '仅用于模块删除测试',
    });
    expect(custom.is_preset).toBe(false);
    expect(repo.deleteModule(custom.id)).toBe(true);
    expect(repo.listModules().some((m) => m.id === custom.id)).toBe(false);
  });

  it('renders multi-line variables and special `$` characters safely without code execution', () => {
    const tpl = '项目：{{project}}\n详情：\n{{details}}\n脚本：{{script}}';
    const res = renderTemplate(tpl, {
      project: 'AI-$1-$$-$&-Manager',
      details: '第一行\n第二行\n第三行',
      script: '<script>alert(1)</script>',
    });

    expect(res.missingVariables).toEqual([]);
    expect(res.unclosedTags).toEqual([]);
    expect(res.rendered).toContain('AI-$1-$$-$&-Manager');
    expect(res.rendered).toContain('第一行\n第二行\n第三行');
    expect(res.rendered).toContain('<script>alert(1)</script>');
  });

  it('detects missing variables, unclosed tags, and suspected secrets via local rules without mutating content', () => {
    const raw = '## 安全边界\n\n## 空模块\nAPI Key: sk-1234567890abcdefghijklmnop\n未闭合 {{foo';
    const issues = lintPrompt({ content: raw });

    expect(issues.some((i) => i.rule_id === 'SUSPECTED_SECRET' && i.severity === 'error')).toBe(true);
    expect(issues.some((i) => i.rule_id === 'UNCLOSED_VAR_TAG' && i.severity === 'error')).toBe(true);
    expect(issues.some((i) => i.rule_id === 'EMPTY_MODULE' && i.severity === 'warning')).toBe(true);
  });

  it('tracks version snapshots and performs non-destructive restore', () => {
    const p = repo.createPrompt({ title: '版本测试', content: 'v1 content' });
    const v1 = repo.listVersions(p.id)[0];

    repo.updatePrompt(p.id, { content: 'v2 content' });
    const v2 = repo.createVersionSnapshot(p.id, { version_number: 'v0.2.0', changelog: '更新到 v2' })!;
    expect(v2.content).toBe('v2 content');

    const restored = repo.restoreVersion(p.id, v1.id)!;
    expect(restored.prompt.content).toBe('v1 content');
    const allVersions = repo.listVersions(p.id);
    expect(allVersions.length).toBe(3); // v0.1.0, v0.2.0, and new restored version
  });

  it('records model adaptations and real evaluations accurately', () => {
    const p = repo.createPrompt({ title: '评估测试', content: 'test' });
    repo.upsertAdaptation({
      prompt_id: p.id,
      model_id: 'm-gemini',
      model_name: 'Gemini',
      adapted_content: 'gemini adapted',
      adjustment_notes: '增加文件路径要求',
    });
    expect(repo.listAdaptations(p.id).length).toBe(1);

    repo.createEvaluation({
      prompt_id: p.id,
      used_at: new Date().toISOString(),
      model_name: 'Gemini',
      version_number: 'v0.1.0',
      project_name: 'Demo',
      task_completed: true,
      instruction_following: 'excellent',
      output_quality: 'excellent',
      needs_rework: false,
      rating: 5,
      review_notes: '一次通过',
      improvement_suggestions: '',
    });

    const refreshed = repo.getPromptById(p.id)!;
    expect(refreshed.usage_count).toBe(1);
    expect(refreshed.manual_rating).toBe(5);
  });

  it('exports and re-imports JSON/CSV with conflict detection and path traversal protection', () => {
    const p = repo.createPrompt({ title: '导出测试', content: 'hello, "world"\nline2', tags: ['a', 'b'] });
    const jsonExp = exportPromptsToFormat([p], 'json');
    const csvExp = exportPromptsToFormat([p], 'csv');

    const preview = previewImport(repo, jsonExp.content, 'json');
    expect(preview.valid).toBe(true);
    expect(preview.conflicts).toBe(1);

    const skipped = commitImport(repo, preview.items, 'skip');
    expect(skipped.skipped).toBe(1);

    const csvPreview = previewImport(repo, csvExp.content, 'csv');
    expect(csvPreview.items[0].content).toBe('hello, "world"\nline2');

    // Path traversal protection on backup filename
    expect(() => resolveSafeBackupPath('..\\..\\evil.db', backupDir)).toThrow();
    expect(() => resolveSafeBackupPath('foo/bar.db', backupDir)).toThrow();

    const backup = createBackup(db, dbPath, backupDir, 'test');
    expect(validateBackupFile(backup.path).valid).toBe(true);
    expect(checkIntegrity(db).ok).toBe(true);
  });
});
