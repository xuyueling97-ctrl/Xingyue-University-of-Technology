import { useEffect, useMemo, useState } from 'react';
import { ArrowDown, ArrowUp, Copy, FilePlus2, Plus, Trash2 } from 'lucide-react';
import { api } from '../api/client.ts';
import type { PromptModule } from '../../shared/types.ts';
import { MarkdownView } from '../components/MarkdownView.tsx';
import { copyToClipboard } from '../utils/download.ts';

interface SelectedBlock {
  instanceId: string;
  module_type: string;
  name: string;
  content: string;
}

interface AssemblerPageProps {
  onSavedPrompt: (id: string) => void;
  onNotify: (msg: string) => void;
}

export function AssemblerPage({ onSavedPrompt, onNotify }: AssemblerPageProps) {
  const [modules, setModules] = useState<PromptModule[]>([]);
  const [selected, setSelected] = useState<SelectedBlock[]>([]);
  const [title, setTitle] = useState('自定义组装任务书');
  const [newModName, setNewModName] = useState('');
  const [newModType, setNewModType] = useState('自定义模块');
  const [newModContent, setNewModContent] = useState('');
  const [showNewMod, setShowNewMod] = useState(false);
  const [deletingModuleId, setDeletingModuleId] = useState<string | null>(null);

  const loadModules = () => {
    api.listModules().then(setModules).catch(() => {});
  };

  useEffect(() => {
    loadModules();
  }, []);

  const addBlock = (mod: PromptModule) => {
    setSelected((prev) => [
      ...prev,
      {
        instanceId: `${mod.id}-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
        module_type: mod.module_type,
        name: mod.name,
        content: mod.content,
      },
    ]);
  };

  const moveBlock = (idx: number, dir: -1 | 1) => {
    const target = idx + dir;
    if (target < 0 || target >= selected.length) return;
    const next = [...selected];
    const [item] = next.splice(idx, 1);
    next.splice(target, 0, item);
    setSelected(next);
  };

  const combinedMarkdown = useMemo(() => {
    const body = selected.map((b) => b.content.trim()).filter(Boolean).join('\n\n');
    return title.trim() ? `# ${title.trim()}\n\n${body}` : body;
  }, [title, selected]);

  const handleSaveAs = async (kind: 'prompt' | 'template') => {
    if (!title.trim() || selected.length === 0) {
      onNotify('请填写标题并至少选择一个模块');
      return;
    }
    const created = await api.createPrompt({
      kind,
      title: title.trim(),
      content: combinedMarkdown,
      summary: `由模块化组装器组合 ${selected.length} 个模块生成`,
    });
    onNotify(`已保存为新${kind === 'template' ? '模板' : '提示词'}`);
    onSavedPrompt(created.id);
  };

  const handleCreateModule = async () => {
    if (!newModName.trim() || !newModContent.trim()) {
      onNotify('请填写模块名称和内容');
      return;
    }
    await api.createModule({
      name: newModName.trim(),
      module_type: newModType.trim() || '自定义模块',
      content: newModContent,
    });
    setNewModName('');
    setNewModContent('');
    setShowNewMod(false);
    loadModules();
    onNotify('已添加新可复用模块');
  };

  const handleDeleteModule = async (mod: PromptModule) => {
    if (mod.is_preset) {
      onNotify('预置共享模块不可删除');
      return;
    }
    if (deletingModuleId) return;
    const confirmed = window.confirm(
      `确定从模块库删除自定义模块「${mod.name}」吗？\n\n只会删除该模块实体，不会删除已保存的提示词/模板，也不会移除当前组装区中的引用。`
    );
    if (!confirmed) return;

    setDeletingModuleId(mod.id);
    try {
      await api.deleteModule(mod.id);
      setModules((prev) => prev.filter((m) => m.id !== mod.id));
      onNotify(`已从模块库删除：${mod.name}`);
    } catch (e) {
      onNotify(e instanceof Error ? e.message : '删除模块失败');
    } finally {
      setDeletingModuleId(null);
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white">模块化提示词组装器</h1>
          <p className="text-xs text-slate-500">选择常用模块、调整顺序、就地微调并实时预览，一键保存为提示词或模板。</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowNewMod((v) => !v)}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs hover:bg-slate-50 dark:hover:bg-slate-800"
          >
            <Plus className="w-3.5 h-3.5" /> 新增自定义模块
          </button>
          <button
            onClick={async () => {
              await copyToClipboard(combinedMarkdown);
              onNotify('已复制组装结果');
            }}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs"
          >
            <Copy className="w-3.5 h-3.5" /> 复制结果
          </button>
          <button
            onClick={() => handleSaveAs('prompt')}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium"
          >
            <FilePlus2 className="w-3.5 h-3.5" /> 存为提示词
          </button>
          <button
            onClick={() => handleSaveAs('template')}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium"
          >
            <FilePlus2 className="w-3.5 h-3.5" /> 存为模板
          </button>
        </div>
      </div>

      {showNewMod && (
        <div className="rounded-xl border border-indigo-300 dark:border-indigo-700 bg-indigo-50/40 dark:bg-indigo-950/20 p-4 space-y-2">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
            <input
              value={newModName}
              onChange={(e) => setNewModName(e.target.value)}
              placeholder="模块名称"
              className="px-3 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
            />
            <input
              value={newModType}
              onChange={(e) => setNewModType(e.target.value)}
              placeholder="模块类型（如：安全边界、验收标准）"
              className="px-3 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
            />
          </div>
          <textarea
            rows={3}
            value={newModContent}
            onChange={(e) => setNewModContent(e.target.value)}
            placeholder="模块 Markdown 内容..."
            className="w-full px-3 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
          />
          <button
            onClick={handleCreateModule}
            className="px-3 py-1.5 rounded-lg bg-indigo-600 text-white text-xs font-medium"
          >
            保存模块到模块库
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Left: Available Modules */}
        <div className="lg:col-span-3 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3 space-y-2 max-h-[72vh] overflow-y-auto">
          <div className="text-xs font-semibold text-slate-500 px-1">可选模块库（点击添加）</div>
          {modules.map((mod) => (
            <div key={mod.id} className="flex items-stretch gap-1">
              <button
                onClick={() => addBlock(mod)}
                className="flex-1 min-w-0 text-left p-2.5 rounded-lg border border-slate-100 dark:border-slate-800 hover:border-indigo-400 hover:bg-slate-50 dark:hover:bg-slate-800/60 transition"
              >
                <div className="flex items-center justify-between gap-1">
                  <span className="text-sm font-medium text-slate-800 dark:text-slate-100">{mod.name}</span>
                  <Plus className="w-3.5 h-3.5 text-indigo-500 shrink-0" />
                </div>
                <div className="text-[11px] text-slate-400 mt-0.5">
                  {mod.module_type}
                  {mod.is_preset ? ' · 预置共享' : ' · 自定义'}
                </div>
              </button>
              {!mod.is_preset && (
                <button
                  onClick={() => handleDeleteModule(mod)}
                  disabled={deletingModuleId !== null}
                  className="shrink-0 px-1.5 rounded-lg text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/50 disabled:opacity-40"
                  title="删除自定义模块（不影响已保存的提示词/模板与当前组装区）"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              )}
            </div>
          ))}
        </div>

        {/* Center: Selected & Ordered Blocks */}
        <div className="lg:col-span-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3 max-h-[72vh] overflow-y-auto">
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="组装后提示词标题..."
            className="w-full px-3 py-1.5 text-sm font-semibold rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
          />
          {selected.length === 0 ? (
            <div className="py-16 text-center text-xs text-slate-400">
              请从左侧点击模块添加到组装区
            </div>
          ) : (
            <div className="space-y-3">
              {selected.map((block, idx) => (
                <div
                  key={block.instanceId}
                  className="rounded-lg border border-slate-200 dark:border-slate-700 p-3 space-y-2 bg-slate-50/50 dark:bg-slate-950/50"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-indigo-600 dark:text-indigo-400">
                      {idx + 1}. {block.name} ({block.module_type})
                    </span>
                    <div className="flex items-center gap-1">
                      <button
                        onClick={() => moveBlock(idx, -1)}
                        disabled={idx === 0}
                        className="p-1 rounded hover:bg-slate-200 dark:hover:bg-slate-800 disabled:opacity-30"
                      >
                        <ArrowUp className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => moveBlock(idx, 1)}
                        disabled={idx === selected.length - 1}
                        className="p-1 rounded hover:bg-slate-200 dark:hover:bg-slate-800 disabled:opacity-30"
                      >
                        <ArrowDown className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => setSelected(selected.filter((b) => b.instanceId !== block.instanceId))}
                        className="p-1 rounded text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/50"
                        title="从组装区移除（不会删除模块库中的模块）"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                  <textarea
                    rows={4}
                    value={block.content}
                    onChange={(e) => {
                      const next = [...selected];
                      next[idx] = { ...block, content: e.target.value };
                      setSelected(next);
                    }}
                    className="w-full font-mono text-xs p-2 rounded border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
                  />
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Right: Combined Live Preview */}
        <div className="lg:col-span-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 max-h-[72vh] overflow-y-auto">
          <div className="text-xs font-semibold text-slate-500 pb-2 border-b border-slate-100 dark:border-slate-800 mb-3">
            组装实时预览
          </div>
          <MarkdownView content={combinedMarkdown || '*尚未添加任何模块*'} />
        </div>
      </div>
    </div>
  );
}
