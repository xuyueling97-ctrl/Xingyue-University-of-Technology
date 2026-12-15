import { useEffect, useState } from 'react';
import {
  AlertCircle,
  Clock,
  FileCode2,
  GitBranch,
  LayoutTemplate,
  Sparkles,
  Star,
  TrendingUp,
} from 'lucide-react';
import { api } from '../api/client.ts';
import type { DashboardStats, PromptRecord } from '../../shared/types.ts';

interface DashboardPageProps {
  onOpenPrompt: (id: string) => void;
  onUseTemplate: (id: string) => void;
  onNavigate: (tab: string) => void;
}

export function DashboardPage({ onOpenPrompt, onUseTemplate, onNavigate }: DashboardPageProps) {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    api
      .getDashboard()
      .then(setStats)
      .catch((e) => setError(e instanceof Error ? e.message : '加载仪表盘失败'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="p-8 text-sm text-slate-500">正在加载本地统计数据...</div>;
  }
  if (error || !stats) {
    return <div className="p-8 text-sm text-rose-500">加载失败：{error}</div>;
  }

  const statCards = [
    { label: '提示词总数', value: stats.total_prompts, icon: FileCode2, color: 'text-indigo-500', tab: 'library' },
    { label: '模板数量', value: stats.total_templates, icon: LayoutTemplate, color: 'text-emerald-500', tab: 'templates' },
    { label: '历史版本总数', value: stats.total_versions, icon: GitBranch, color: 'text-amber-500', tab: 'versions' },
    { label: '真实评估记录', value: stats.total_evaluations, icon: Sparkles, color: 'text-sky-500', tab: 'evaluations' },
  ];

  const renderList = (
    title: string,
    icon: React.ReactNode,
    items: PromptRecord[],
    emptyText: string,
    onClickItem: (p: PromptRecord) => void
  ) => (
    <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 flex flex-col">
      <div className="flex items-center gap-2 text-sm font-semibold mb-3 text-slate-800 dark:text-slate-100">
        {icon}
        <span>{title}</span>
      </div>
      {items.length === 0 ? (
        <div className="text-xs text-slate-400 py-6 text-center">{emptyText}</div>
      ) : (
        <div className="space-y-2">
          {items.map((item) => (
            <button
              key={item.id}
              onClick={() => onClickItem(item)}
              className="w-full text-left px-3 py-2 rounded-lg border border-slate-100 dark:border-slate-800 hover:bg-slate-50 dark:hover:bg-slate-800/70 transition flex items-center justify-between gap-2"
            >
              <div className="min-w-0">
                <div className="text-sm font-medium truncate text-slate-800 dark:text-slate-100">{item.title}</div>
                <div className="text-xs text-slate-400 truncate">
                  {item.kind === 'template' ? '模板' : '提示词'} · {item.current_version} · 使用 {item.usage_count} 次
                </div>
              </div>
              {item.is_preset && (
                <span className="shrink-0 text-[10px] px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-500">
                  预置
                </span>
              )}
            </button>
          ))}
        </div>
      )}
    </div>
  );

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white">全局仪表盘</h1>
          <p className="text-xs text-slate-500 mt-0.5">所有统计均来自本地 SQLite 真实记录，绝不伪造使用次数或评分。</p>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((c) => {
          const Icon = c.icon;
          return (
            <button
              key={c.label}
              onClick={() => onNavigate(c.tab)}
              className="text-left rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 hover:border-indigo-400 dark:hover:border-indigo-500 transition"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs text-slate-500">{c.label}</span>
                <Icon className={`w-4 h-4 ${c.color}`} />
              </div>
              <div className="text-2xl font-bold mt-2 text-slate-900 dark:text-white">{c.value}</div>
            </button>
          );
        })}
      </div>

      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
        <h2 className="text-sm font-semibold mb-3 text-slate-800 dark:text-slate-100">提示词与模板分类统计</h2>
        {stats.category_stats.length === 0 ? (
          <div className="text-xs text-slate-400 py-4">暂无分类数据</div>
        ) : (
          <div className="flex flex-wrap gap-2">
            {stats.category_stats.map((cs) => (
              <div
                key={cs.category_id || 'uncategorized'}
                className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 text-xs flex items-center gap-2"
              >
                <span className="font-medium text-slate-700 dark:text-slate-200">{cs.category_name}</span>
                <span className="px-1.5 py-0.5 rounded bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 font-semibold">
                  {cs.count}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {renderList(
          '最近编辑记录',
          <Clock className="w-4 h-4 text-indigo-500" />,
          stats.recent_edited,
          '暂无编辑记录',
          (p) => onOpenPrompt(p.id)
        )}
        {renderList(
          '最近使用记录',
          <TrendingUp className="w-4 h-4 text-emerald-500" />,
          stats.recent_used,
          '尚未记录任何使用，使用模板或复制提示词后将自动记录',
          (p) => (p.kind === 'template' ? onUseTemplate(p.id) : onOpenPrompt(p.id))
        )}
        {renderList(
          '收藏提示词',
          <Star className="w-4 h-4 text-amber-500" />,
          stats.favorite_prompts,
          '暂无收藏，可在提示词库中点击星标收藏',
          (p) => onOpenPrompt(p.id)
        )}
        {renderList(
          '高频使用模板',
          <LayoutTemplate className="w-4 h-4 text-sky-500" />,
          stats.top_templates,
          '尚无高频模板记录（仅统计真实使用次数 > 0 的模板）',
          (p) => onUseTemplate(p.id)
        )}
        {renderList(
          '待完善提示词',
          <AlertCircle className="w-4 h-4 text-rose-500" />,
          stats.needs_improvement_prompts,
          '当前没有标记为“待完善”的提示词',
          (p) => onOpenPrompt(p.id)
        )}
      </div>
    </div>
  );
}
