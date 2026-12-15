import { useEffect, useState } from 'react';
import { Bot, Plus, Save } from 'lucide-react';
import { api } from '../api/client.ts';
import type { AiModelProfile, PromptModelAdaptation, PromptRecord } from '../../shared/types.ts';

interface ModelAdaptationPageProps {
  onNotify: (msg: string) => void;
}

export function ModelAdaptationPage({ onNotify }: ModelAdaptationPageProps) {
  const [models, setModels] = useState<AiModelProfile[]>([]);
  const [selectedModel, setSelectedModel] = useState<AiModelProfile | null>(null);
  const [prompts, setPrompts] = useState<PromptRecord[]>([]);
  const [selectedPromptId, setSelectedPromptId] = useState('');
  const [adaptations, setAdaptations] = useState<PromptModelAdaptation[]>([]);

  const [adaptedContent, setAdaptedContent] = useState('');
  const [adjustmentNotes, setAdjustmentNotes] = useState('');
  const [performanceNotes, setPerformanceNotes] = useState('');

  const [newModelName, setNewModelName] = useState('');
  const [newModelKind, setNewModelKind] = useState<'model' | 'client'>('model');

  const loadAll = async () => {
    const [mList, pRes] = await Promise.all([api.listModels(), api.listPrompts({ kind: 'all', limit: 300 })]);
    setModels(mList);
    setPrompts(pRes.items);
    if (!selectedModel && mList.length > 0) setSelectedModel(mList[0]);
    if (!selectedPromptId && pRes.items.length > 0) setSelectedPromptId(pRes.items[0].id);
  };

  useEffect(() => {
    loadAll();
  }, []);

  useEffect(() => {
    if (!selectedPromptId) return;
    api.listAdaptations(selectedPromptId).then(setAdaptations);
  }, [selectedPromptId]);

  useEffect(() => {
    if (!selectedModel || !selectedPromptId) return;
    const found = adaptations.find((a) => a.model_id === selectedModel.id);
    if (found) {
      setAdaptedContent(found.adapted_content);
      setAdjustmentNotes(found.adjustment_notes);
      setPerformanceNotes(found.performance_notes);
    } else {
      const basePrompt = prompts.find((p) => p.id === selectedPromptId);
      setAdaptedContent(basePrompt?.content || '');
      setAdjustmentNotes('');
      setPerformanceNotes('');
    }
  }, [selectedModel, selectedPromptId, adaptations]);

  const handleSaveModelProfile = async () => {
    if (!selectedModel) return;
    const saved = await api.upsertModel(selectedModel);
    setModels((prev) => prev.map((m) => (m.id === saved.id ? saved : m)));
    onNotify(`已保存 ${saved.name} 的经验档案`);
  };

  const handleAddCustomModel = async () => {
    if (!newModelName.trim()) return;
    const created = await api.upsertModel({ name: newModelName.trim(), kind: newModelKind });
    setNewModelName('');
    await loadAll();
    setSelectedModel(created);
    onNotify(`已登记：${created.name}`);
  };

  const handleSaveAdaptation = async () => {
    if (!selectedModel || !selectedPromptId) return;
    await api.upsertAdaptation({
      prompt_id: selectedPromptId,
      model_id: selectedModel.id,
      model_name: selectedModel.name,
      adapted_content: adaptedContent,
      adjustment_notes: adjustmentNotes,
      performance_notes: performanceNotes,
    });
    const refreshed = await api.listAdaptations(selectedPromptId);
    setAdaptations(refreshed);
    onNotify(`已保存针对 ${selectedModel.name} 的提示词适配版本`);
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white">AI 模型与客户端适配管理</h1>
          <p className="text-xs text-slate-500">V0.1 本地化管理，不调用外部 API，如实记录各模型特性与提示词适配版本。</p>
        </div>
        <div className="flex items-center gap-2">
          <input
            value={newModelName}
            onChange={(e) => setNewModelName(e.target.value)}
            placeholder="新增模型或客户端名称..."
            className="px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
          />
          <select
            value={newModelKind}
            onChange={(e) => setNewModelKind(e.target.value as 'model' | 'client')}
            className="px-2 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
          >
            <option value="model">AI 模型</option>
            <option value="client">编程客户端</option>
          </select>
          <button
            onClick={handleAddCustomModel}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-indigo-600 text-white text-xs font-medium"
          >
            <Plus className="w-3.5 h-3.5" /> 登记
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Left: Model & Client List */}
        <div className="lg:col-span-3 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3 space-y-1.5 max-h-[74vh] overflow-y-auto">
          {models.map((m) => (
            <button
              key={m.id}
              onClick={() => setSelectedModel(m)}
              className={`w-full text-left p-2.5 rounded-lg border transition flex items-center justify-between ${
                selectedModel?.id === m.id
                  ? 'border-indigo-500 bg-indigo-50 dark:bg-indigo-950/40'
                  : 'border-transparent hover:bg-slate-50 dark:hover:bg-slate-800/60'
              }`}
            >
              <div className="flex items-center gap-2">
                <Bot className="w-4 h-4 text-indigo-500" />
                <span className="text-sm font-medium">{m.name}</span>
              </div>
              <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-500">
                {m.kind === 'client' ? '客户端' : '模型'}
              </span>
            </button>
          ))}
        </div>

        {/* Right: Profile & Per-Prompt Adaptation */}
        <div className="lg:col-span-9 space-y-4">
          {selectedModel && (
            <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold">{selectedModel.name} 特性与调优经验</h2>
                <button
                  onClick={handleSaveModelProfile}
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-800 dark:bg-slate-700 text-white text-xs"
                >
                  <Save className="w-3.5 h-3.5" /> 保存档案
                </button>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div>
                  <label className="text-xs text-slate-500">执行特点</label>
                  <textarea
                    rows={2}
                    value={selectedModel.characteristics}
                    onChange={(e) => setSelectedModel({ ...selectedModel, characteristics: e.target.value })}
                    className="mt-1 w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
                  />
                </div>
                <div>
                  <label className="text-xs text-slate-500">适用任务</label>
                  <textarea
                    rows={2}
                    value={selectedModel.suitable_tasks}
                    onChange={(e) => setSelectedModel({ ...selectedModel, suitable_tasks: e.target.value })}
                    className="mt-1 w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
                  />
                </div>
                <div>
                  <label className="text-xs text-slate-500">提示词调整经验</label>
                  <textarea
                    rows={2}
                    value={selectedModel.prompt_tips}
                    onChange={(e) => setSelectedModel({ ...selectedModel, prompt_tips: e.target.value })}
                    className="mt-1 w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
                  />
                </div>
                <div>
                  <label className="text-xs text-slate-500">实际表现记录</label>
                  <textarea
                    rows={2}
                    value={selectedModel.actual_performance}
                    onChange={(e) => setSelectedModel({ ...selectedModel, actual_performance: e.target.value })}
                    placeholder="暂无实际运行表现记录"
                    className="mt-1 w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
                  />
                </div>
              </div>
            </div>
          )}

          <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="text-sm font-semibold">提示词专属适配版本：</span>
                <select
                  value={selectedPromptId}
                  onChange={(e) => setSelectedPromptId(e.target.value)}
                  className="px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
                >
                  {prompts.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.title}
                    </option>
                  ))}
                </select>
              </div>
              <button
                onClick={handleSaveAdaptation}
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium"
              >
                <Save className="w-3.5 h-3.5" /> 保存适配版本
              </button>
            </div>

            <textarea
              rows={9}
              value={adaptedContent}
              onChange={(e) => setAdaptedContent(e.target.value)}
              placeholder="针对当前选定模型的适配后提示词正文..."
              className="w-full font-mono text-xs p-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
            />
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <input
                value={adjustmentNotes}
                onChange={(e) => setAdjustmentNotes(e.target.value)}
                placeholder="适配调整说明（如：精简前置客套、增加 XML 分隔）"
                className="px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
              />
              <input
                value={performanceNotes}
                onChange={(e) => setPerformanceNotes(e.target.value)}
                placeholder="该适配版本实测表现..."
                className="px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
