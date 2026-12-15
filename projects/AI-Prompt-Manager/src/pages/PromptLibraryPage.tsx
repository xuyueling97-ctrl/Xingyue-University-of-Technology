import { useEffect, useState } from 'react';
import {
  Archive,
  Copy,
  Edit3,
  Plus,
  Search,
  Star,
  Trash2,
} from 'lucide-react';
import { api } from '../api/client.ts';
import type { Category, PromptRecord } from '../../shared/types.ts';
import { copyToClipboard } from '../utils/download.ts';

interface PromptLibraryPageProps {
  categories: Category[];
  onEditPrompt: (id: string) => void;
  onNewPrompt: () => void;
  onNotify: (msg: string) => void;
}

export function PromptLibraryPage({ categories, onEditPrompt, onNewPrompt, onNotify }: PromptLibraryPageProps) {
  const [items, setItems] = useState<PromptRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [onlyFavorite, setOnlyFavorite] = useState(false);
  const [showArchived, setShowArchived] = useState(false);
  const [kindFilter, setKindFilter] = useState<'prompt' | 'template' | 'all'>('prompt');

  const load = () => {
    setLoading(true);
    api
      .listPrompts({
        kind: kindFilter,
        search: search || undefined,
        category_id: categoryId || undefined,
        favorite: onlyFavorite ? true : undefined,
        archived: showArchived ? true : false,
        limit: 500,
      })
      .then((res) => setItems(res.items))
      .catch((e) => onNotify(e instanceof Error ? e.message : '加载失败'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [kindFilter, categoryId, onlyFavorite, showArchived]);

  const catMap = new Map(categories.map((c) => [c.id, c.name]));

  const handleCopy = async (item: PromptRecord) => {
    await copyToClipboard(item.content);
    await api.recordUsage(item.id);
    onNotify(`已复制「${item.title}」并记录 1 次使用`);
    load();
  };

  const handleToggleFavorite = async (item: PromptRecord) => {
    await api.updatePrompt(item.id, { is_favorite: !item.is_favorite });
    load();
  };

  const handleToggleArchive = async (item: PromptRecord) => {
    await api.updatePrompt(item.id, { is_archived: !item.is_archived });
    onNotify(item.is_archived ? '已取消归档' : '已归档');
    load();
  };

  const handleDuplicate = async (item: PromptRecord) => {
    const copy = await api.duplicatePrompt(item.id);
    onNotify(`已创建副本：${copy.title}`);
    load();
  };

  const handleDelete = async (item: PromptRecord) => {
    try {
      await api.softDeletePrompt(item.id);
      onNotify(`已移至回收站：${item.title}`);
      load();
    } catch (e) {
      onNotify(e instanceof Error ? e.message : '删除失败');
    }
  };

  return (
    <div className="p-6 space-y-4 max-w-7xl mx-auto">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white">提示词库</h1>
          <p className="text-xs text-slate-500">管理、检索、复制、收藏与归档你的所有提示词资产。</p>
        </div>
        <button
          onClick={onNewPrompt}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium transition"
        >
          <Plus className="w-4 h-4" />
          新建提示词
        </button>
      </div>

      <div className="flex flex-wrap items-center gap-2 bg-white dark:bg-slate-900 p-3 rounded-xl border border-slate-200 dark:border-slate-800">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && load()}
            placeholder="搜索标题、正文、标签或关联项目（回车检索）..."
            className="w-full pl-9 pr-3 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>
        <select
          value={kindFilter}
          onChange={(e) => setKindFilter(e.target.value as 'prompt' | 'template' | 'all')}
          className="px-2.5 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
        >
          <option value="prompt">仅提示词</option>
          <option value="template">仅模板</option>
          <option value="all">全部类型</option>
        </select>
        <select
          value={categoryId}
          onChange={(e) => setCategoryId(e.target.value)}
          className="px-2.5 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
        >
          <option value="">全部分类</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>
              {c.parent_id ? `└ ${c.name}` : c.name}
            </option>
          ))}
        </select>
        <button
          onClick={() => setOnlyFavorite((v) => !v)}
          className={`px-3 py-1.5 text-xs rounded-lg border transition ${
            onlyFavorite
              ? 'bg-amber-500/15 border-amber-500 text-amber-600 dark:text-amber-400'
              : 'border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300'
          }`}
        >
          仅看收藏
        </button>
        <button
          onClick={() => setShowArchived((v) => !v)}
          className={`px-3 py-1.5 text-xs rounded-lg border transition ${
            showArchived
              ? 'bg-indigo-500/15 border-indigo-500 text-indigo-600 dark:text-indigo-400'
              : 'border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300'
          }`}
        >
          {showArchived ? '查看已归档' : '查看未归档'}
        </button>
        <button
          onClick={load}
          className="px-3 py-1.5 text-xs rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 font-medium"
        >
          查询
        </button>
      </div>

      {loading ? (
        <div className="py-12 text-center text-sm text-slate-400">加载中...</div>
      ) : items.length === 0 ? (
        <div className="py-16 text-center rounded-xl border border-dashed border-slate-300 dark:border-slate-700">
          <p className="text-sm text-slate-500">暂无符合条件的提示词</p>
          <button
            onClick={onNewPrompt}
            className="mt-3 text-xs text-indigo-600 dark:text-indigo-400 hover:underline"
          >
            点击创建第一条提示词
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {items.map((item) => (
            <div
              key={item.id}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 flex flex-col justify-between gap-3 hover:border-indigo-300 dark:hover:border-indigo-700 transition"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <button
                    onClick={() => onEditPrompt(item.id)}
                    className="text-left font-semibold text-slate-900 dark:text-white hover:text-indigo-600 dark:hover:text-indigo-400 line-clamp-1"
                  >
                    {item.title}
                  </button>
                  <button
                    onClick={() => handleToggleFavorite(item)}
                    title="收藏/取消收藏"
                    className={`shrink-0 p-1 rounded ${item.is_favorite ? 'text-amber-500' : 'text-slate-300 hover:text-amber-400'}`}
                  >
                    <Star className="w-4 h-4 fill-current" />
                  </button>
                </div>
                <p className="text-xs text-slate-500 mt-1 line-clamp-2">{item.summary || item.content.slice(0, 100)}</p>
                <div className="flex flex-wrap gap-1.5 mt-2.5">
                  <span className="text-[11px] px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-600 dark:text-indigo-400">
                    {catMap.get(item.category_id || '') || '未分类'}
                  </span>
                  <span className="text-[11px] px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                    {item.current_version} ({item.version_status === 'published' ? '正式' : '草稿'})
                  </span>
                  {item.manual_rating !== null ? (
                    <span className="text-[11px] px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-600 dark:text-emerald-400">
                      评分 {item.manual_rating}/5
                    </span>
                  ) : (
                    <span className="text-[11px] px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-400">
                      尚未评估
                    </span>
                  )}
                  {item.tags.slice(0, 3).map((t) => (
                    <span key={t} className="text-[11px] px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-500">
                      #{t}
                    </span>
                  ))}
                </div>
              </div>

              <div className="flex items-center justify-between pt-2 border-t border-slate-100 dark:border-slate-800 text-xs text-slate-400">
                <span>使用 {item.usage_count} 次</span>
                <div className="flex items-center gap-1">
                  <button
                    onClick={() => handleCopy(item)}
                    className="px-2 py-1 rounded hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300 inline-flex items-center gap-1"
                  >
                    <Copy className="w-3.5 h-3.5" /> 复制
                  </button>
                  <button
                    onClick={() => onEditPrompt(item.id)}
                    className="px-2 py-1 rounded hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300 inline-flex items-center gap-1"
                  >
                    <Edit3 className="w-3.5 h-3.5" /> 编辑
                  </button>
                  <button
                    onClick={() => handleDuplicate(item)}
                    title="创建副本"
                    className="p-1.5 rounded hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500"
                  >
                    <Plus className="w-3.5 h-3.5" />
                  </button>
                  <button
                    onClick={() => handleToggleArchive(item)}
                    title={item.is_archived ? '取消归档' : '归档'}
                    className="p-1.5 rounded hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500"
                  >
                    <Archive className="w-3.5 h-3.5" />
                  </button>
                  <button
                    onClick={() => handleDelete(item)}
                    title="移至回收站"
                    className="p-1.5 rounded hover:bg-rose-50 dark:hover:bg-rose-950/50 text-rose-500"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
