import { useEffect, useRef, useState } from 'react';
import { AlertTriangle, Check, Copy, Download, Edit3, FilePlus2, Plus, Trash2 } from 'lucide-react';
import { api } from '../api/client.ts';
import type { Category, LintIssue, PromptRecord } from '../../shared/types.ts';
import { MarkdownView } from '../components/MarkdownView.tsx';
import { copyToClipboard, downloadTextFile } from '../utils/download.ts';

interface TemplateCenterPageProps {
  categories: Category[];
  initialTemplateId?: string | null;
  onEditTemplate: (id: string) => void;
  onNewTemplate: () => void;
  onCreatedPrompt: (id: string) => void;
  onNotify: (msg: string) => void;
}

export function TemplateCenterPage({
  categories,
  initialTemplateId,
  onEditTemplate,
  onNewTemplate,
  onCreatedPrompt,
  onNotify,
}: TemplateCenterPageProps) {
  const [templates, setTemplates] = useState<PromptRecord[]>([]);
  const [selected, setSelected] = useState<PromptRecord | null>(null);
  const [values, setValues] = useState<Record<string, string>>({});
  const [rendered, setRendered] = useState('');
  const [missingVars, setMissingVars] = useState<string[]>([]);
  const [lintIssues, setLintIssues] = useState<LintIssue[]>([]);
  const [copied, setCopied] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const lastInitialTemplateId = useRef<string | null>(null);

  const clearSelection = () => {
    setSelected(null);
    setValues({});
    setRendered('');
    setMissingVars([]);
    setLintIssues([]);
  };

  const loadTemplates = async (targetId?: string) => {
    try {
      const res = await api.listPrompts({ kind: 'template', limit: 200 });
      setTemplates(res.items);

      // Deep-link id should only win when it changes, otherwise a manual
      // selection would be reset on every reload (e.g. after copying or deleting).
      const initialChanged =
        !!initialTemplateId && initialTemplateId !== lastInitialTemplateId.current;
      if (initialChanged) lastInitialTemplateId.current = initialTemplateId;

      const preferred =
        (initialChanged || !selected) && initialTemplateId
          ? res.items.find((t) => t.id === initialTemplateId) ?? null
          : null;
      const wantedId = targetId ?? selected?.id ?? null;
      const current = wantedId ? res.items.find((t) => t.id === wantedId) ?? null : null;
      const next = preferred ?? current ?? res.items[0] ?? null;

      if (!next) {
        clearSelection();
        return;
      }
      if (next.id === selected?.id) {
        setSelected(next);
      } else {
        selectTemplate(next);
      }
    } catch (e) {
      onNotify(e instanceof Error ? e.message : '加载模板失败');
    }
  };

  useEffect(() => {
    loadTemplates();
  }, [initialTemplateId]);

  const selectTemplate = (tpl: PromptRecord) => {
    setSelected(tpl);
    const initVals: Record<string, string> = {};
    for (const v of tpl.variables) {
      initVals[v.name] = v.default_value || '';
    }
    setValues(initVals);
  };

  useEffect(() => {
    if (!selected) return;
    const timer = setTimeout(() => {
      api
        .renderTemplate(selected.content, values, selected.variables)
        .then((res) => {
          setRendered(res.rendered);
          setMissingVars(res.missingVariables);
          setLintIssues(res.lint);
        })
        .catch(() => {});
    }, 120);
    return () => clearTimeout(timer);
  }, [selected, values]);

  const catMap = new Map(categories.map((c) => [c.id, c.name]));

  const handleCopyResult = async () => {
    if (!selected) return;
    await copyToClipboard(rendered);
    await api.recordUsage(selected.id);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
    onNotify('已复制渲染后的提示词，并记录 1 次模板使用');
    loadTemplates();
  };

  const handleExportMd = () => {
    if (!selected) return;
    downloadTextFile(`${selected.title}.md`, rendered, 'text/markdown;charset=utf-8');
    onNotify('已导出为 Markdown 文件');
  };

  const handleSaveAsPrompt = async () => {
    if (!selected) return;
    const created = await api.createPrompt({
      kind: 'prompt',
      title: `${selected.title} - ${new Date().toLocaleDateString('zh-CN')}`,
      content: rendered,
      summary: `由模板「${selected.title}」填充生成`,
      category_id: selected.category_id,
      tags: selected.tags,
    });
    onNotify('已保存为新提示词');
    onCreatedPrompt(created.id);
  };

  const handleDeleteTemplate = async () => {
    if (!selected || deleting) return;
    if (selected.is_preset) {
      onNotify('预置模板不可删除');
      return;
    }
    const confirmed = window.confirm(
      `确定将模板「${selected.title}」移至回收站吗？\n\n只会删除该模板实体，不会删除模块库中的共享模块、其他模板或提示词。可在回收站中恢复。`
    );
    if (!confirmed) return;

    const deletedId = selected.id;
    const deletedIndex = templates.findIndex((t) => t.id === deletedId);
    setDeleting(true);
    try {
      await api.softDeletePrompt(deletedId);
      // Remove locally first so a failed refresh cannot resurrect the deleted row.
      const remaining = templates.filter((t) => t.id !== deletedId);
      setTemplates(remaining);
      const fallback =
        remaining[Math.min(Math.max(deletedIndex, 0), remaining.length - 1)] ?? null;
      if (fallback) selectTemplate(fallback);
      else clearSelection();
      onNotify(`已将模板「${selected.title}」移至回收站`);
      await loadTemplates(fallback?.id);
    } catch (e) {
      onNotify(e instanceof Error ? e.message : '删除模板失败');
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto h-full flex flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white">模板中心与变量引擎</h1>
          <p className="text-xs text-slate-500">纯文本安全变量替换，支持多行文本、特殊字符处理与缺失变量检查。</p>
        </div>
        <button
          onClick={onNewTemplate}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium"
        >
          <Plus className="w-4 h-4" /> 新建模板
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 flex-1 min-h-0">
        {/* Left: Template list */}
        <div className="lg:col-span-3 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3 overflow-y-auto max-h-[75vh] space-y-1.5">
          {templates.map((tpl) => (
            <button
              key={tpl.id}
              onClick={() => selectTemplate(tpl)}
              disabled={deleting}
              className={`w-full text-left p-2.5 rounded-lg border transition disabled:opacity-60 disabled:cursor-not-allowed ${
                selected?.id === tpl.id
                  ? 'border-indigo-500 bg-indigo-50 dark:bg-indigo-950/40'
                  : 'border-transparent hover:bg-slate-50 dark:hover:bg-slate-800/60'
              }`}
            >
              <div className="flex items-center justify-between gap-1">
                <span className="text-sm font-medium truncate text-slate-900 dark:text-slate-100">{tpl.title}</span>
                {tpl.is_preset && (
                  <span className="shrink-0 text-[10px] px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-500">
                    预置
                  </span>
                )}
              </div>
              <div className="text-[11px] text-slate-400 mt-0.5">
                {catMap.get(tpl.category_id || '') || '未分类'} · {tpl.variables.length} 个变量 · 使用 {tpl.usage_count} 次
              </div>
            </button>
          ))}
        </div>

        {/* Middle: Variable Form */}
        <div className="lg:col-span-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 overflow-y-auto max-h-[75vh] space-y-4">
          {selected ? (
            <>
              <div className="flex items-start justify-between gap-2 pb-2 border-b border-slate-100 dark:border-slate-800">
                <div>
                  <h2 className="font-semibold text-slate-900 dark:text-white">{selected.title}</h2>
                  <p className="text-xs text-slate-500 mt-0.5">{selected.summary}</p>
                </div>
                <div className="flex items-center gap-1 shrink-0">
                  <button
                    onClick={() => onEditTemplate(selected.id)}
                    className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500"
                    title="编辑模板结构"
                  >
                    <Edit3 className="w-4 h-4" />
                  </button>
                  <button
                    onClick={handleDeleteTemplate}
                    disabled={deleting || selected.is_preset}
                    className="p-1.5 rounded-lg text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/50 disabled:opacity-40"
                    title={selected.is_preset ? '预置模板不可删除' : '删除模板（移至回收站，可在回收站恢复）'}
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>

              {selected.variables.length === 0 ? (
                <div className="text-xs text-slate-400 py-4">该模板未定义变量，可直接复制或保存。</div>
              ) : (
                <div className="space-y-3">
                  {selected.variables.map((v) => (
                    <div key={v.name} className="space-y-1">
                      <label className="text-xs font-medium text-slate-700 dark:text-slate-300 flex items-center gap-1">
                        <span>{v.label || v.name}</span>
                        <code className="text-[10px] text-slate-400">{`{{${v.name}}}`}</code>
                        {v.required && <span className="text-rose-500">*</span>}
                      </label>
                      {v.type === 'textarea' ? (
                        <textarea
                          rows={3}
                          value={values[v.name] ?? ''}
                          onChange={(e) => setValues({ ...values, [v.name]: e.target.value })}
                          placeholder={v.description || `请输入 ${v.label}`}
                          className="w-full px-2.5 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
                        />
                      ) : v.type === 'select' ? (
                        <select
                          value={values[v.name] ?? ''}
                          onChange={(e) => setValues({ ...values, [v.name]: e.target.value })}
                          className="w-full px-2.5 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
                        >
                          {(v.options || []).map((opt) => (
                            <option key={opt} value={opt}>
                              {opt}
                            </option>
                          ))}
                        </select>
                      ) : v.type === 'boolean' ? (
                        <select
                          value={values[v.name] ?? 'false'}
                          onChange={(e) => setValues({ ...values, [v.name]: e.target.value })}
                          className="w-full px-2.5 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
                        >
                          <option value="true">是</option>
                          <option value="false">否</option>
                        </select>
                      ) : (
                        <input
                          type={v.type === 'number' ? 'number' : v.type === 'date' ? 'date' : 'text'}
                          value={values[v.name] ?? ''}
                          onChange={(e) => setValues({ ...values, [v.name]: e.target.value })}
                          placeholder={v.description || `请输入 ${v.label}`}
                          className="w-full px-2.5 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
                        />
                      )}
                    </div>
                  ))}
                </div>
              )}

              {(missingVars.length > 0 || lintIssues.some((i) => i.severity === 'error')) && (
                <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/30 text-xs text-amber-700 dark:text-amber-300 space-y-1">
                  <div className="font-semibold flex items-center gap-1">
                    <AlertTriangle className="w-3.5 h-3.5" /> 变量与规则检查提醒
                  </div>
                  {missingVars.length > 0 && <div>未填写变量：{missingVars.join('、')}</div>}
                  {lintIssues
                    .filter((i) => i.severity === 'error' && i.rule_id !== 'UNFILLED_VARIABLE')
                    .map((i) => (
                      <div key={i.id}>{i.message}</div>
                    ))}
                </div>
              )}
            </>
          ) : (
            <div className="text-sm text-slate-400">请选择左侧模板</div>
          )}
        </div>

        {/* Right: Live Preview & Export */}
        <div className="lg:col-span-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 flex flex-col max-h-[75vh]">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100 dark:border-slate-800">
            <span className="text-sm font-semibold">实时渲染预览</span>
            <div className="flex items-center gap-1.5">
              <button
                onClick={handleCopyResult}
                disabled={!selected}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium disabled:opacity-50"
              >
                {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
                {copied ? '已复制' : '一键复制'}
              </button>
              <button
                onClick={handleExportMd}
                disabled={!selected}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs hover:bg-slate-50 dark:hover:bg-slate-800"
              >
                <Download className="w-3.5 h-3.5" /> 导出 MD
              </button>
              <button
                onClick={handleSaveAsPrompt}
                disabled={!selected}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs hover:bg-slate-50 dark:hover:bg-slate-800"
              >
                <FilePlus2 className="w-3.5 h-3.5" /> 存为提示词
              </button>
            </div>
          </div>
          <div className="flex-1 overflow-y-auto pt-3">
            <MarkdownView content={rendered} />
          </div>
        </div>
      </div>
    </div>
  );
}
