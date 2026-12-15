import { useEffect, useState } from 'react';
import { RotateCcw, Trash2 } from 'lucide-react';
import { api } from '../api/client.ts';
import type { PromptRecord } from '../../shared/types.ts';

interface TrashPageProps {
  onNotify: (msg: string) => void;
}

export function TrashPage({ onNotify }: TrashPageProps) {
  const [items, setItems] = useState<PromptRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [pendingId, setPendingId] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    api
      .listPrompts({ kind: 'all', deleted: true, limit: 200 })
      .then((res) => setItems(res.items))
      .catch((e) => {
        setItems([]);
        setError(e instanceof Error ? e.message : '加载回收站失败');
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleRestore = async (item: PromptRecord) => {
    if (pendingId) return;
    setPendingId(item.id);
    try {
      await api.restorePrompt(item.id);
      onNotify(`已恢复：${item.title}`);
      load();
    } catch (e) {
      onNotify(e instanceof Error ? e.message : '恢复失败');
    } finally {
      setPendingId(null);
    }
  };

  const handleHardDelete = async (item: PromptRecord) => {
    if (pendingId) return;
    const confirmed = window.confirm(
      `确定彻底删除「${item.title}」吗？\n\n此操作不可恢复，并会同时清除该${item.kind === 'template' ? '模板' : '提示词'}的版本、模型适配与评估记录。`
    );
    if (!confirmed) return;
    setPendingId(item.id);
    try {
      await api.hardDeletePrompt(item.id);
      onNotify(`已彻底删除：${item.title}`);
      load();
    } catch (e) {
      onNotify(e instanceof Error ? e.message : '彻底删除失败');
    } finally {
      setPendingId(null);
    }
  };

  return (
    <div className="p-6 max-w-5xl mx-auto space-y-4">
      <div>
        <h1 className="text-xl font-bold text-slate-900 dark:text-white">回收站</h1>
        <p className="text-xs text-slate-500">软删除的提示词与模板会暂存此处，支持一键恢复或永久清除。</p>
      </div>

      {loading ? (
        <div className="py-10 text-center text-sm text-slate-400">加载中...</div>
      ) : error ? (
        <div className="py-10 text-center rounded-xl border border-rose-300 dark:border-rose-800 bg-rose-50/50 dark:bg-rose-950/20 text-sm text-rose-600 dark:text-rose-400">
          {error}
          <button
            onClick={load}
            className="ml-3 px-3 py-1.5 rounded-lg border border-rose-300 dark:border-rose-800 text-xs hover:bg-rose-50 dark:hover:bg-rose-950/40"
          >
            重试
          </button>
        </div>
      ) : items.length === 0 ? (
        <div className="py-16 text-center rounded-xl border border-dashed border-slate-300 dark:border-slate-700 text-sm text-slate-400">
          回收站为空
        </div>
      ) : (
        <div className="space-y-2.5">
          {items.map((item) => (
            <div
              key={item.id}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 flex items-center justify-between gap-4"
            >
              <div className="min-w-0">
                <div className="font-medium text-sm truncate text-slate-900 dark:text-white">{item.title}</div>
                <div className="text-xs text-slate-400 mt-0.5">
                  {item.kind === 'template' ? '模板' : '提示词'} · 删除于{' '}
                  {item.deleted_at ? new Date(item.deleted_at).toLocaleString('zh-CN') : '-'}
                </div>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                <button
                  onClick={() => handleRestore(item)}
                  disabled={pendingId !== null}
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <RotateCcw className="w-3.5 h-3.5" /> 恢复
                </button>
                <button
                  onClick={() => handleHardDelete(item)}
                  disabled={pendingId !== null}
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-rose-300 dark:border-rose-800 text-rose-600 dark:text-rose-400 hover:bg-rose-50 dark:hover:bg-rose-950/50 text-xs disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <Trash2 className="w-3.5 h-3.5" /> 彻底删除
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
