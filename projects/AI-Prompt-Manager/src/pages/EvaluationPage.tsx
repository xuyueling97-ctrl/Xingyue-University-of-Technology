import { useEffect, useMemo, useState } from 'react';
import { BarChart3, Plus, Star } from 'lucide-react';
import { api } from '../api/client.ts';
import type { AiModelProfile, PromptEvaluation, PromptRecord, QualityLevel } from '../../shared/types.ts';

interface EvaluationPageProps {
  models: AiModelProfile[];
  onNotify: (msg: string) => void;
}

export function EvaluationPage({ models, onNotify }: EvaluationPageProps) {
  const [prompts, setPrompts] = useState<PromptRecord[]>([]);
  const [selectedPromptId, setSelectedPromptId] = useState('');
  const [evals, setEvals] = useState<PromptEvaluation[]>([]);

  const [modelName, setModelName] = useState('Gemini');
  const [versionNumber, setVersionNumber] = useState('v0.1.0');
  const [projectName, setProjectName] = useState('');
  const [taskCompleted, setTaskCompleted] = useState(true);
  const [instructionFollowing, setInstructionFollowing] = useState<QualityLevel>('good');
  const [outputQuality, setOutputQuality] = useState<QualityLevel>('good');
  const [needsRework, setNeedsRework] = useState(false);
  const [rating, setRating] = useState(4);
  const [reviewNotes, setReviewNotes] = useState('');
  const [improvementSuggestions, setImprovementSuggestions] = useState('');

  useEffect(() => {
    api.listPrompts({ kind: 'all', limit: 300 }).then((res) => {
      setPrompts(res.items);
      if (res.items.length > 0 && !selectedPromptId) {
        setSelectedPromptId(res.items[0].id);
        setVersionNumber(res.items[0].current_version);
      }
    });
  }, []);

  const loadEvals = (pid: string) => {
    if (!pid) return;
    api.listEvaluations(pid).then(setEvals);
  };

  useEffect(() => {
    loadEvals(selectedPromptId);
    const found = prompts.find((p) => p.id === selectedPromptId);
    if (found) setVersionNumber(found.current_version);
  }, [selectedPromptId]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedPromptId) return;
    await api.createEvaluation({
      prompt_id: selectedPromptId,
      used_at: new Date().toISOString(),
      model_name: modelName,
      version_number: versionNumber,
      project_name: projectName,
      task_completed: taskCompleted,
      instruction_following: instructionFollowing,
      output_quality: outputQuality,
      needs_rework: needsRework,
      rating,
      review_notes: reviewNotes,
      improvement_suggestions: improvementSuggestions,
    });
    setReviewNotes('');
    setImprovementSuggestions('');
    loadEvals(selectedPromptId);
    onNotify('已记录本次真实使用评估');
  };

  const modelStats = useMemo(() => {
    const map = new Map<string, { count: number; totalRating: number; completed: number; rework: number }>();
    for (const ev of evals) {
      const key = `${ev.model_name || '未指定'} (${ev.version_number || '-'})`;
      const cur = map.get(key) || { count: 0, totalRating: 0, completed: 0, rework: 0 };
      cur.count++;
      cur.totalRating += ev.rating;
      if (ev.task_completed) cur.completed++;
      if (ev.needs_rework) cur.rework++;
      map.set(key, cur);
    }
    return Array.from(map.entries()).map(([label, s]) => ({
      label,
      count: s.count,
      avgRating: (s.totalRating / s.count).toFixed(1),
      completionRate: Math.round((s.completed / s.count) * 100),
      reworkRate: Math.round((s.rework / s.count) * 100),
    }));
  }, [evals]);

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-4">
      <div>
        <h1 className="text-xl font-bold text-slate-900 dark:text-white">提示词效果评估</h1>
        <p className="text-xs text-slate-500">手动登记真实使用结果，对比不同模型与版本表现；未评估条目明确标注“尚未评估”。</p>
      </div>

      <div className="bg-white dark:bg-slate-900 p-4 rounded-xl border border-slate-200 dark:border-slate-800 flex flex-wrap items-center gap-3">
        <label className="text-xs font-medium text-slate-500">评估对象：</label>
        <select
          value={selectedPromptId}
          onChange={(e) => setSelectedPromptId(e.target.value)}
          className="flex-1 min-w-[260px] px-3 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
        >
          {prompts.map((p) => (
            <option key={p.id} value={p.id}>
              {p.title} ({p.current_version})
            </option>
          ))}
        </select>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Form */}
        <form
          onSubmit={handleSubmit}
          className="lg:col-span-5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3"
        >
          <div className="text-sm font-semibold flex items-center gap-1.5">
            <Plus className="w-4 h-4 text-indigo-500" /> 登记使用评估
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="text-xs text-slate-500">使用模型 / 客户端</label>
              <select
                value={modelName}
                onChange={(e) => setModelName(e.target.value)}
                className="mt-1 w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
              >
                {models.map((m) => (
                  <option key={m.id} value={m.name}>
                    {m.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-xs text-slate-500">使用版本</label>
              <input
                value={versionNumber}
                onChange={(e) => setVersionNumber(e.target.value)}
                className="mt-1 w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="text-xs text-slate-500">对应项目</label>
              <input
                value={projectName}
                onChange={(e) => setProjectName(e.target.value)}
                placeholder="例如：AI Prompt Manager"
                className="mt-1 w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
              />
            </div>
            <div>
              <label className="text-xs text-slate-500">综合评分 (1-5)</label>
              <input
                type="number"
                min={1}
                max={5}
                value={rating}
                onChange={(e) => setRating(Number(e.target.value))}
                className="mt-1 w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="text-xs text-slate-500">指令遵循情况</label>
              <select
                value={instructionFollowing}
                onChange={(e) => setInstructionFollowing(e.target.value as QualityLevel)}
                className="mt-1 w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
              >
                <option value="excellent">优秀</option>
                <option value="good">良好</option>
                <option value="fair">一般</option>
                <option value="poor">较差</option>
              </select>
            </div>
            <div>
              <label className="text-xs text-slate-500">输出质量</label>
              <select
                value={outputQuality}
                onChange={(e) => setOutputQuality(e.target.value as QualityLevel)}
                className="mt-1 w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
              >
                <option value="excellent">优秀</option>
                <option value="good">良好</option>
                <option value="fair">一般</option>
                <option value="poor">较差</option>
              </select>
            </div>
          </div>

          <div className="flex items-center gap-4 text-xs">
            <label className="flex items-center gap-1.5">
              <input type="checkbox" checked={taskCompleted} onChange={(e) => setTaskCompleted(e.target.checked)} />
              完成任务
            </label>
            <label className="flex items-center gap-1.5">
              <input type="checkbox" checked={needsRework} onChange={(e) => setNeedsRework(e.target.checked)} />
              需要返工
            </label>
          </div>

          <textarea
            rows={2}
            value={reviewNotes}
            onChange={(e) => setReviewNotes(e.target.value)}
            placeholder="效果评价与观察记录..."
            className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
          />
          <textarea
            rows={2}
            value={improvementSuggestions}
            onChange={(e) => setImprovementSuggestions(e.target.value)}
            placeholder="后续改进建议..."
            className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
          />
          <button
            type="submit"
            className="w-full py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium"
          >
            提交评估记录
          </button>
        </form>

        {/* Comparison & History */}
        <div className="lg:col-span-7 space-y-4">
          <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
            <div className="text-sm font-semibold flex items-center gap-1.5 mb-3">
              <BarChart3 className="w-4 h-4 text-emerald-500" /> 不同模型 / 版本效果对比
            </div>
            {modelStats.length === 0 ? (
              <div className="py-8 text-center text-xs text-slate-400">
                尚未评估 — 该提示词暂无真实使用评估数据
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                {modelStats.map((s) => (
                  <div key={s.label} className="p-3 rounded-lg bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-xs space-y-1">
                    <div className="font-semibold text-slate-800 dark:text-slate-100">{s.label}</div>
                    <div className="text-slate-500">
                      评估 {s.count} 次 · 均分 <span className="text-amber-500 font-semibold">{s.avgRating}</span> / 5
                    </div>
                    <div className="text-slate-500">
                      完成率 {s.completionRate}% · 返工率 {s.reworkRate}%
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2 max-h-[45vh] overflow-y-auto">
            <div className="text-sm font-semibold">评估明细记录 ({evals.length})</div>
            {evals.length === 0 ? (
              <div className="text-xs text-slate-400 py-6 text-center">尚未评估</div>
            ) : (
              evals.map((ev) => (
                <div key={ev.id} className="p-3 rounded-lg border border-slate-100 dark:border-slate-800 text-xs space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold">
                      {ev.model_name} · {ev.version_number} {ev.project_name ? `· ${ev.project_name}` : ''}
                    </span>
                    <span className="inline-flex items-center gap-0.5 text-amber-500 font-semibold">
                      <Star className="w-3.5 h-3.5 fill-current" /> {ev.rating}/5
                    </span>
                  </div>
                  <div className="text-slate-500">
                    {ev.task_completed ? '已完成' : '未完成'} · {ev.needs_rework ? '需返工' : '无需返工'} ·{' '}
                    {new Date(ev.used_at).toLocaleString('zh-CN')}
                  </div>
                  {ev.review_notes && <div className="text-slate-700 dark:text-slate-300">{ev.review_notes}</div>}
                  {ev.improvement_suggestions && (
                    <div className="text-indigo-600 dark:text-indigo-400">改进建议：{ev.improvement_suggestions}</div>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
