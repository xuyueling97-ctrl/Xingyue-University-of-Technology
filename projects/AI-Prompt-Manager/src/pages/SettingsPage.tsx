import { useEffect, useState } from 'react';
import {
  CheckCircle2,
  Database,
  Download,
  FolderPlus,
  Moon,
  RefreshCw,
  Sun,
  Trash2,
  Upload,
} from 'lucide-react';
import { api } from '../api/client.ts';
import type { BackupInfo, Category, IntegrityReport } from '../../shared/types.ts';
import { downloadTextFile } from '../utils/download.ts';

interface SettingsPageProps {
  theme: 'light' | 'dark';
  onToggleTheme: () => void;
  categories: Category[];
  onRefreshCategories: () => void;
  onNotify: (msg: string) => void;
}

export function SettingsPage({
  theme,
  onToggleTheme,
  categories,
  onRefreshCategories,
  onNotify,
}: SettingsPageProps) {
  const [integrity, setIntegrity] = useState<IntegrityReport | null>(null);
  type BackupRow = BackupInfo & { usable: boolean; usable_count: number; restore_in_use: boolean };
  const [backups, setBackups] = useState<BackupRow[]>([]);
  const [selectedBackups, setSelectedBackups] = useState<string[]>([]);
  const [deletingBackups, setDeletingBackups] = useState(false);
  const [backupError, setBackupError] = useState('');
  const [newCatName, setNewCatName] = useState('');
  const [newCatParent, setNewCatParent] = useState('');

  // Import state
  const [importFormat, setImportFormat] = useState<'json' | 'markdown' | 'txt' | 'csv'>('json');
  const [importContent, setImportContent] = useState('');
  const [importFilename, setImportFilename] = useState('');
  const [previewResult, setPreviewResult] = useState<{
    valid: boolean;
    items: Array<Record<string, unknown>>;
    conflicts: number;
    errors: string[];
  } | null>(null);
  const [conflictStrategy, setConflictStrategy] = useState<'skip' | 'overwrite' | 'keep_both'>('skip');

  const loadSystem = () => {
    api.getIntegrity().then(setIntegrity).catch(() => {});
    api
      .listBackups()
      .then((items) => {
        setBackups(items);
        setSelectedBackups((prev) => prev.filter((name) => items.some((b) => b.filename === name)));
      })
      .catch((e) => setBackupError(e instanceof Error ? e.message : '备份列表加载失败'));
  };

  useEffect(() => {
    loadSystem();
  }, []);

  const handleCreateBackup = async () => {
    const b = await api.createBackup('manual');
    onNotify(`已创建本地备份：${b.filename}`);
    loadSystem();
  };

  const handleRestoreBackup = async (filename: string) => {
    try {
      const res = await api.restoreBackup(filename);
      onNotify(res.message);
    } catch (e) {
      onNotify(`恢复失败：${e instanceof Error ? e.message : '未知原因'}`);
    }
    loadSystem();
  };

  const handleDeleteBackups = async (filenames: string[]) => {
    if (deletingBackups || filenames.length === 0) return;
    const detail = filenames.map((f) => `· ${f}`).join('\n');
    const selected = backups.filter((b) => filenames.includes(b.filename));
    const warnings: string[] = [];
    if (selected.some((b) => b.usable && b.usable_count <= 1)) {
      warnings.push('警告：这是最后一份可用备份，删除后将没有可用备份可恢复！');
    }
    if (selected.some((b) => b.backup_type === 'pre-restore')) {
      warnings.push('警告：其中包含恢复前应急备份（pre-restore），通常应保留以便回退！');
    }
    const confirmed = window.confirm(
      `确定删除以下 ${filenames.length} 份本地备份吗？\n\n${detail}\n\n此操作不可撤销，不会修改正式数据库。${
        warnings.length ? `\n\n${warnings.join('\n')}` : ''
      }`
    );
    if (!confirmed) return;
    setDeletingBackups(true);
    setBackupError('');
    try {
      const res = await api.deleteBackups(filenames);
      const failed = res.failed.map((f) => `${f.filename}: ${f.error}`).join('；');
      onNotify(
        `已删除 ${res.deleted.length} 份备份${failed ? `；失败 ${res.failed.length} 份：${failed}` : ''}；剩余可用备份 ${res.remaining_usable} 份`
      );
      if (res.deleted.length > 0) setSelectedBackups((prev) => prev.filter((f) => !res.deleted.includes(f)));
    } catch (e) {
      const message = e instanceof Error ? e.message : '删除失败';
      setBackupError(message);
      onNotify(`删除备份失败：${message}`);
    } finally {
      setDeletingBackups(false);
      loadSystem();
    }
  };

  const handleExport = async (format: 'json' | 'markdown' | 'txt' | 'csv') => {
    const r = await api.exportData({ include_all: true, format });
    const stamp = new Date().toISOString().slice(0, 10);
    downloadTextFile(`ai-prompt-manager-export-${stamp}.${r.extension}`, r.content, r.mimeType);
    onNotify(`已导出 ${r.exported ?? '全部'} 条数据 (${format.toUpperCase()})${r.truncated ? '，注意：已达 2000 条上限，仅导出部分数据' : ''}`);
  };

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setImportFilename(file.name);
    if (file.name.endsWith('.json')) setImportFormat('json');
    else if (file.name.endsWith('.csv')) setImportFormat('csv');
    else if (file.name.endsWith('.md')) setImportFormat('markdown');
    else setImportFormat('txt');

    const reader = new FileReader();
    reader.onload = () => setImportContent(String(reader.result || ''));
    reader.readAsText(file, 'utf-8');
  };

  const handlePreviewImport = async () => {
    const res = await api.previewImport({
      content: importContent,
      format: importFormat,
      filename: importFilename,
    });
    setPreviewResult(res);
  };

  const handleCommitImport = async () => {
    if (!previewResult || previewResult.items.length === 0) return;
    const summary = await api.commitImport({
      items: previewResult.items,
      conflict_strategy: conflictStrategy,
    });
    onNotify(`导入完成：新增 ${summary.created} 条，更新 ${summary.updated} 条，跳过 ${summary.skipped} 条`);
    setPreviewResult(null);
    setImportContent('');
    loadSystem();
  };

  const handleAddCategory = async () => {
    if (!newCatName.trim()) return;
    await api.createCategory({ name: newCatName.trim(), parent_id: newCatParent || null });
    setNewCatName('');
    onRefreshCategories();
    onNotify('已添加分类');
  };

  const handleDeleteCategory = async (id: string) => {
    await api.deleteCategory(id);
    onRefreshCategories();
    onNotify('已删除分类');
  };

  const topCategories = categories.filter((c) => !c.parent_id);

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900 dark:text-white">系统设置与数据管理</h1>
        <p className="text-xs text-slate-500">管理外观主题、分类体系、批量导入导出、SQLite 完整性校验与备份恢复。</p>
      </div>

      {/* Appearance & Integrity */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3">
          <h2 className="text-sm font-semibold">界面主题</h2>
          <div className="flex items-center justify-between">
            <span className="text-xs text-slate-500">当前模式：{theme === 'dark' ? '深色模式' : '浅色模式'}</span>
            <button
              onClick={onToggleTheme}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-medium"
            >
              {theme === 'dark' ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-indigo-500" />}
              切换为{theme === 'dark' ? '浅色' : '深色'}主题
            </button>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold flex items-center gap-1.5">
              <Database className="w-4 h-4 text-emerald-500" /> 本地数据库完整性检查
            </h2>
            <button onClick={loadSystem} className="p-1 rounded hover:bg-slate-100 dark:hover:bg-slate-800">
              <RefreshCw className="w-3.5 h-3.5" />
            </button>
          </div>
          {integrity && (
            <div className="text-xs text-slate-600 dark:text-slate-300 space-y-1">
              <div className="flex items-center gap-1.5">
                <CheckCircle2 className={`w-4 h-4 ${integrity.ok ? 'text-emerald-500' : 'text-rose-500'}`} />
                <span>
                  SQLite 校验：{integrity.sqlite_integrity} · Schema 版本 v{integrity.schema_version}
                </span>
              </div>
              <div className="text-slate-400">
                提示词 {integrity.prompt_count} 条 · 模板 {integrity.template_count} 个 · 历史版本 {integrity.version_count} 条 · 孤立版本 {integrity.orphan_versions} 条
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Backups */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-semibold">本地备份与恢复</h2>
          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => handleDeleteBackups(selectedBackups)}
              disabled={deletingBackups || selectedBackups.length === 0}
              className="px-2.5 py-1.5 rounded-lg border border-rose-300 dark:border-rose-800 text-rose-600 dark:text-rose-400 text-xs hover:bg-rose-50 dark:hover:bg-rose-950/40 disabled:opacity-40"
            >
              {deletingBackups ? '删除中…' : `批量删除（${selectedBackups.length}）`}
            </button>
            <button
              onClick={handleCreateBackup}
              className="px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium"
            >
              立即创建手动备份
            </button>
          </div>
        </div>
        <p className="text-[11px] text-slate-400">
          备份类型：auto=启动自动、manual=手动、pre-restore=恢复前应急。删除仅作用于备份文件，不影响正式数据库；删除记录见
          data/backups/backup-operations.log。
        </p>
        {backupError && (
          <div className="text-xs text-rose-600 dark:text-rose-400 rounded-lg bg-rose-50 dark:bg-rose-950/30 p-2">
            备份操作失败：{backupError}
          </div>
        )}
        {backups.length === 0 ? (
          <div className="text-xs text-slate-400">暂无备份文件</div>
        ) : (
          <div className="space-y-1.5 max-h-64 overflow-y-auto">
            {backups.map((b) => {
              const selected = selectedBackups.includes(b.filename);
              const lastUsable = b.usable_count <= 1 && b.usable;
              const risk = lastUsable || b.backup_type === 'pre-restore' || !b.usable;
              return (
                <div
                  key={b.filename}
                  className={`flex items-center gap-2 text-xs p-2 rounded-lg border ${
                    risk
                      ? 'bg-amber-50 dark:bg-amber-950/30 border-amber-200 dark:border-amber-900'
                      : 'bg-slate-50 dark:bg-slate-950 border-slate-200 dark:border-slate-800'
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={selected}
                    disabled={deletingBackups || b.restore_in_use}
                    onChange={(e) =>
                      setSelectedBackups((prev) =>
                        e.target.checked ? [...prev, b.filename] : prev.filter((f) => f !== b.filename)
                      )
                    }
                    aria-label={`选择备份 ${b.filename}`}
                  />
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono truncate" title={b.filename}>{b.filename}</span>
                      <span className="px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-800 text-[10px]">
                        {b.backup_type === 'auto' ? '自动' : b.backup_type === 'manual' ? '手动' : '恢复前应急'}
                      </span>
                      {!b.usable && <span className="text-[10px] text-rose-600">校验失败</span>}
                      {b.restore_in_use && <span className="text-[10px] text-amber-600">恢复中·禁止删除</span>}
                    </div>
                    <div className="text-[11px] text-slate-400 mt-0.5">
                      {new Date(b.created_at).toLocaleString()} · {(b.size_bytes / 1024).toFixed(1)} KB
                      {lastUsable && <span className="text-amber-600 dark:text-amber-400"> · 最后一份可用备份，删除后无备份可恢复</span>}
                      {b.backup_type === 'pre-restore' && <span className="text-amber-600 dark:text-amber-400"> · 恢复前应急备份，建议保留</span>}
                    </div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <button
                      onClick={() => handleRestoreBackup(b.filename)}
                      disabled={b.restore_in_use}
                      className="text-indigo-600 dark:text-indigo-400 hover:underline disabled:opacity-40"
                    >
                      恢复此备份
                    </button>
                    <button
                      onClick={() => handleDeleteBackups([b.filename])}
                      disabled={deletingBackups || b.restore_in_use}
                      className="text-rose-600 dark:text-rose-400 hover:underline disabled:opacity-40"
                      title={`删除备份 ${b.filename}`}
                    >
                      删除
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Import & Export */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-semibold">数据导入与导出</h2>
          <div className="flex flex-wrap gap-2">
            {(['json', 'markdown', 'txt', 'csv'] as const).map((fmt) => (
              <button
                key={fmt}
                onClick={() => handleExport(fmt)}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs hover:bg-slate-50 dark:hover:bg-slate-800"
              >
                <Download className="w-3.5 h-3.5" /> 导出全量 {fmt.toUpperCase()}
              </button>
            ))}
          </div>
        </div>

        <div className="border-t border-slate-100 dark:border-slate-800 pt-3 space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <label className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 text-xs cursor-pointer hover:bg-slate-200 dark:hover:bg-slate-700">
              <Upload className="w-3.5 h-3.5" /> 选择本地文件 (.json / .md / .txt / .csv)
              <input type="file" accept=".json,.md,.txt,.csv" onChange={handleFileUpload} className="hidden" />
            </label>
            <select
              value={importFormat}
              onChange={(e) => setImportFormat(e.target.value as 'json' | 'markdown' | 'txt' | 'csv')}
              className="px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
            >
              <option value="json">JSON 格式</option>
              <option value="markdown">Markdown 格式</option>
              <option value="txt">TXT 格式</option>
              <option value="csv">CSV 格式</option>
            </select>
            <button
              onClick={handlePreviewImport}
              disabled={!importContent.trim()}
              className="px-3 py-1.5 rounded-lg bg-indigo-600 text-white text-xs font-medium disabled:opacity-40"
            >
              预览导入内容
            </button>
          </div>
          <textarea
            rows={4}
            value={importContent}
            onChange={(e) => setImportContent(e.target.value)}
            placeholder="也可直接粘贴 JSON / Markdown / CSV / TXT 内容进行导入预览..."
            className="w-full font-mono text-xs p-2.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
          />

          {previewResult && (
            <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-xs space-y-2">
              {previewResult.errors.length > 0 && (
                <div className="text-rose-500">校验错误：{previewResult.errors.join('；')}</div>
              )}
              <div>
                解析到 <strong>{previewResult.items.length}</strong> 条记录，其中存在同名冲突{' '}
                <strong className="text-amber-500">{previewResult.conflicts}</strong> 条。
              </div>
              {previewResult.items.length > 0 && (
                <div className="flex flex-wrap items-center gap-3 pt-1">
                  <span>冲突处理策略：</span>
                  <select
                    value={conflictStrategy}
                    onChange={(e) => setConflictStrategy(e.target.value as 'skip' | 'overwrite' | 'keep_both')}
                    className="px-2 py-1 rounded border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
                  >
                    <option value="skip">跳过冲突项（保护现有数据）</option>
                    <option value="keep_both">保留两者（导入项重命名）</option>
                    <option value="overwrite">覆盖已有同名记录</option>
                  </select>
                  <button
                    onClick={handleCommitImport}
                    className="px-3 py-1 rounded bg-emerald-600 text-white font-medium"
                  >
                    确认执行导入
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Category Management */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3">
        <h2 className="text-sm font-semibold">分类与子分类管理</h2>
        <div className="flex flex-wrap gap-2">
          <input
            value={newCatName}
            onChange={(e) => setNewCatName(e.target.value)}
            placeholder="新分类或子分类名称..."
            className="px-3 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
          />
          <select
            value={newCatParent}
            onChange={(e) => setNewCatParent(e.target.value)}
            className="px-3 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
          >
            <option value="">作为主分类</option>
            {topCategories.map((c) => (
              <option key={c.id} value={c.id}>
                归属于：{c.name}
              </option>
            ))}
          </select>
          <button
            onClick={handleAddCategory}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-indigo-600 text-white text-xs font-medium"
          >
            <FolderPlus className="w-3.5 h-3.5" /> 添加分类
          </button>
        </div>
        <div className="flex flex-wrap gap-2">
          {categories.map((c) => (
            <div
              key={c.id}
              className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-xs"
            >
              <span>{c.parent_id ? `└ ${c.name}` : c.name}</span>
              {!c.is_preset && (
                <button onClick={() => handleDeleteCategory(c.id)} className="text-rose-500 hover:text-rose-600">
                  <Trash2 className="w-3 h-3" />
                </button>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
