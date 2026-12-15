import { useEffect, useState } from 'react';
import { GitCompare, RotateCcw } from 'lucide-react';
import { api } from '../api/client.ts';
import type { PromptRecord, PromptVersion } from '../../shared/types.ts';

interface VersionHistoryPageProps {
  onNotify: (msg: string) => void;
}

export function VersionHistoryPage({ onNotify }: VersionHistoryPageProps) {
  const [prompts, setPrompts] = useState<PromptRecord[]>([]);
  const [selectedPromptId, setSelectedPromptId] = useState('');
  const [versions, setVersions] = useState<PromptVersion[]>([]);
  const [fromId, setFromId] = useState('');
  const [toId, setToId] = useState('');
  const [diffChanges, setDiffChanges] = useState<Array<{ value: string; added?: boolean; removed?: boolean }>>([]);

  useEffect(() => {
    api.listPrompts({ kind: 'all', limit: 300 }).then((res) => {
      setPrompts(res.items);
      if (res.items.length > 0 && !selectedPromptId) {
        setSelectedPromptId(res.items[0].id);
      }
    });
  }, []);

  const loadVersions = (pid: string) => {
    if (!pid) return;
    api.listVersions(pid).then((list) => {
      setVersions(list);
      if (list.length >= 2) {
        setFromId(list[1].id);
        setToId(list[0].id);
      } else if (list.length === 1) {
        setFromId(list[0].id);
        setToId(list[0].id);
      }
    });
  };

  useEffect(() => {
    loadVersions(selectedPromptId);
  }, [selectedPromptId]);

  useEffect(() => {
    if (!selectedPromptId || !fromId || !toId) {
      setDiffChanges([]);
      return;
    }
    api
      .diffVersions(selectedPromptId, fromId, toId)
      .then((res) => setDiffChanges(res.changes))
      .catch(() => setDiffChanges([]));
  }, [selectedPromptId, fromId, toId]);

  const handleRestore = async (ver: PromptVersion) => {
    const res = await api.restoreVersion(selectedPromptId, ver.id);
    onNotify(`已从 ${ver.version_number} 恢复，并生成新版本记录 ${res.newVersion.version_number}（原有历史完整保留）`);
    loadVersions(selectedPromptId);
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-4">
      <div>
        <h1 className="text-xl font-bold text-slate-900 dark:text-white">版本历史与差异对比</h1>
        <p className="text-xs text-slate-500">支持版本快照查看、逐行差异对比及无损历史恢复（恢复时自动生成新版本）。</p>
      </div>

      <div className="bg-white dark:bg-slate-900 p-4 rounded-xl border border-slate-200 dark:border-slate-800 flex flex-wrap items-center gap-3">
        <label className="text-xs font-medium text-slate-500">选择提示词 / 模板：</label>
        <select
          value={selectedPromptId}
          onChange={(e) => setSelectedPromptId(e.target.value)}
          className="flex-1 min-w-[260px] px-3 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
        >
          {prompts.map((p) => (
            <option key={p.id} value={p.id}>
              [{p.kind === 'template' ? '模板' : '提示词'}] {p.title} ({p.current_version})
            </option>
          ))}
        </select>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2 max-h-[68vh] overflow-y-auto">
          <div className="text-sm font-semibold mb-2">版本时间线 ({versions.length})</div>
          {versions.length === 0 ? (
            <div className="text-xs text-slate-400 py-8 text-center">暂无历史版本</div>
          ) : (
            versions.map((v) => (
              <div
                key={v.id}
                className="p-3 rounded-lg border border-slate-200 dark:border-slate-800 space-y-1.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm font-semibold text-indigo-600 dark:text-indigo-400">
                      {v.version_number}
                    </span>
                    <span className="text-[11px] px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800">
                      {v.status === 'published' ? '正式' : '草稿'}
                    </span>
                    {v.is_stable && (
                      <span className="text-[11px] px-1.5 py-0.5 rounded bg-emerald-500/15 text-emerald-600 dark:text-emerald-400">
                        稳定版
                      </span>
                    )}
                  </div>
                  <button
                    onClick={() => handleRestore(v)}
                    className="inline-flex items-center gap-1 px-2 py-1 rounded text-xs bg-slate-100 dark:bg-slate-800 hover:bg-indigo-600 hover:text-white transition"
                  >
                    <RotateCcw className="w-3 h-3" /> 恢复此版本
                  </button>
                </div>
                <div className="text-xs text-slate-600 dark:text-slate-300">{v.changelog || '无更新说明'}</div>
                <div className="text-[11px] text-slate-400">{new Date(v.created_at).toLocaleString('zh-CN')}</div>
              </div>
            ))
          )}
        </div>

        <div className="lg:col-span-7 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 flex flex-col max-h-[68vh]">
          <div className="flex flex-wrap items-center gap-2 pb-3 border-b border-slate-100 dark:border-slate-800">
            <GitCompare className="w-4 h-4 text-indigo-500" />
            <span className="text-sm font-semibold">差异对比</span>
            <select
              value={fromId}
              onChange={(e) => setFromId(e.target.value)}
              className="px-2 py-1 text-xs rounded border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
            >
              {versions.map((v) => (
                <option key={v.id} value={v.id}>
                  基线：{v.version_number}
                </option>
              ))}
            </select>
            <span className="text-xs text-slate-400">→</span>
            <select
              value={toId}
              onChange={(e) => setToId(e.target.value)}
              className="px-2 py-1 text-xs rounded border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
            >
              {versions.map((v) => (
                <option key={v.id} value={v.id}>
                  目标：{v.version_number}
                </option>
              ))}
            </select>
          </div>
          <div className="flex-1 overflow-y-auto pt-3 font-mono text-xs whitespace-pre-wrap leading-relaxed">
            {diffChanges.map((part, idx) => (
              <span
                key={idx}
                className={
                  part.added
                    ? 'block bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 px-2 py-0.5'
                    : part.removed
                      ? 'block bg-rose-500/15 text-rose-700 dark:text-rose-300 px-2 py-0.5 line-through'
                      : 'block text-slate-600 dark:text-slate-400 px-2 py-0.5'
                }
              >
                {part.value}
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
