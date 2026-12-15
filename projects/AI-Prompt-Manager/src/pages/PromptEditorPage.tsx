import { useEffect, useState } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  Camera,
  Copy,
  Eye,
  Plus,
  Save,
  ShieldCheck,
  Trash2,
} from 'lucide-react';
import { api } from '../api/client.ts';
import type {
  AiModelProfile,
  Category,
  LintIssue,
  PromptKind,
  PromptRecord,
  TemplateVariable,
  VariableType,
} from '../../shared/types.ts';
import { MarkdownView } from '../components/MarkdownView.tsx';
import { copyToClipboard } from '../utils/download.ts';

interface PromptEditorPageProps {
  promptId: string | null;
  defaultKind?: PromptKind;
  categories: Category[];
  models: AiModelProfile[];
  onSaved: (saved: PromptRecord) => void;
  onNotify: (msg: string) => void;
}

export function PromptEditorPage({
  promptId,
  defaultKind = 'prompt',
  categories,
  models,
  onSaved,
  onNotify,
}: PromptEditorPageProps) {
  const [kind, setKind] = useState<PromptKind>(defaultKind);
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [summary, setSummary] = useState('');
  const [categoryId, setCategoryId] = useState<string>('');
  const [subcategoryId, setSubcategoryId] = useState<string>('');
  const [tagsText, setTagsText] = useState('');
  const [targetModels, setTargetModels] = useState<string[]>([]);
  const [targetClients, setTargetClients] = useState<string[]>([]);
  const [versionStatus, setVersionStatus] = useState<'draft' | 'published'>('draft');
  const [isStable, setIsStable] = useState(false);
  const [needsImprovement, setNeedsImprovement] = useState(false);
  const [relatedProject, setRelatedProject] = useState('');
  const [knownLimitations, setKnownLimitations] = useState('');
  const [effectivenessNote, setEffectivenessNote] = useState('');
  const [notes, setNotes] = useState('');
  const [variables, setVariables] = useState<TemplateVariable[]>([]);
  const [currentVersion, setCurrentVersion] = useState('v0.1.0');

  const [showPreview, setShowPreview] = useState(true);
  const [lintIssues, setLintIssues] = useState<LintIssue[]>([]);
  const [saving, setSaving] = useState(false);
  const [snapshotChangelog, setSnapshotChangelog] = useState('');
  const [snapshotVersion, setSnapshotVersion] = useState('');

  useEffect(() => {
    if (!promptId) {
      setKind(defaultKind);
      setTitle('');
      setContent('');
      setSummary('');
      setCategoryId('');
      setSubcategoryId('');
      setTagsText('');
      setTargetModels([]);
      setTargetClients([]);
      setVersionStatus('draft');
      setIsStable(false);
      setNeedsImprovement(false);
      setRelatedProject('');
      setKnownLimitations('');
      setEffectivenessNote('');
      setNotes('');
      setVariables([]);
      setCurrentVersion('v0.1.0');
      setLintIssues([]);
      return;
    }

    api
      .getPrompt(promptId)
      .then((p) => {
        setKind(p.kind);
        setTitle(p.title);
        setContent(p.content);
        setSummary(p.summary);
        setCategoryId(p.category_id || '');
        setSubcategoryId(p.subcategory_id || '');
        setTagsText(p.tags.join(', '));
        setTargetModels(p.target_models);
        setTargetClients(p.target_clients);
        setVersionStatus(p.version_status);
        setIsStable(p.is_stable);
        setNeedsImprovement(p.needs_improvement);
        setRelatedProject(p.related_project);
        setKnownLimitations(p.known_limitations);
        setEffectivenessNote(p.effectiveness_note);
        setNotes(p.notes);
        setVariables(p.variables);
        setCurrentVersion(p.current_version);
      })
      .catch((e) => onNotify(e instanceof Error ? e.message : '加载提示词失败'));
  }, [promptId, defaultKind]);

  const runLint = async () => {
    const catName = categories.find((c) => c.id === categoryId)?.name || '';
    const res = await api.lintPrompt({ content, title, variables, categoryName: catName });
    setLintIssues(res.issues);
  };

  const handleSave = async () => {
    if (!title.trim()) {
      onNotify('请填写标题');
      return;
    }
    setSaving(true);
    try {
      const payload: Partial<PromptRecord> = {
        kind,
        title: title.trim(),
        content,
        summary,
        category_id: categoryId || null,
        subcategory_id: subcategoryId || null,
        tags: tagsText
          .split(/[,，]/)
          .map((s) => s.trim())
          .filter(Boolean),
        target_models: targetModels,
        target_clients: targetClients,
        version_status: versionStatus,
        is_stable: isStable,
        needs_improvement: needsImprovement,
        related_project: relatedProject,
        known_limitations: knownLimitations,
        effectiveness_note: effectivenessNote,
        notes,
        variables,
      };
      const saved = promptId ? await api.updatePrompt(promptId, payload) : await api.createPrompt(payload);
      setCurrentVersion(saved.current_version);
      onNotify('已保存到本地数据库（原始内容完整保留）');
      onSaved(saved);
    } catch (e) {
      onNotify(e instanceof Error ? e.message : '保存失败');
    } finally {
      setSaving(false);
    }
  };

  const handleCreateSnapshot = async () => {
    if (!promptId) {
      onNotify('请先保存提示词后再创建版本快照');
      return;
    }
    await handleSave();
    const ver = await api.createVersionSnapshot(promptId, {
      version_number: snapshotVersion.trim() || undefined,
      changelog: snapshotChangelog.trim() || '手动保存版本快照',
      status: versionStatus,
      is_stable: isStable,
    });
    setCurrentVersion(ver.version_number);
    setSnapshotChangelog('');
    setSnapshotVersion('');
    onNotify(`已创建版本快照 ${ver.version_number}`);
  };

  const addVariable = () => {
    setVariables([
      ...variables,
      { name: `var_${variables.length + 1}`, label: '新变量', type: 'text', required: false, default_value: '' },
    ]);
  };

  const topCategories = categories.filter((c) => !c.parent_id);
  const subCategories = categories.filter((c) => c.parent_id === categoryId);
  const modelList = models.filter((m) => m.kind === 'model');
  const clientList = models.filter((m) => m.kind === 'client');

  const toggleItem = (arr: string[], setArr: (v: string[]) => void, name: string) => {
    setArr(arr.includes(name) ? arr.filter((x) => x !== name) : [...arr, name]);
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white">
            {promptId ? '提示词编辑器' : '新建提示词 / 模板'}
          </h1>
          <p className="text-xs text-slate-500">
            支持长篇 Markdown 任务书编辑、实时预览与本地规则安全检查（绝不自动篡改原文）。
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => setShowPreview((v) => !v)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs hover:bg-slate-50 dark:hover:bg-slate-800"
          >
            <Eye className="w-3.5 h-3.5" /> {showPreview ? '隐藏预览' : '分屏预览'}
          </button>
          <button
            onClick={runLint}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs hover:bg-slate-50 dark:hover:bg-slate-800"
          >
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-500" /> 本地安全检查
          </button>
          <button
            onClick={async () => {
              await copyToClipboard(content);
              onNotify('已复制正文内容');
            }}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs hover:bg-slate-50 dark:hover:bg-slate-800"
          >
            <Copy className="w-3.5 h-3.5" /> 复制正文
          </button>
          <button
            onClick={handleSave}
            disabled={saving}
            className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium disabled:opacity-50"
          >
            <Save className="w-4 h-4" /> {saving ? '保存中...' : '保存'}
          </button>
        </div>
      </div>

      {/* Metadata bar */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 grid grid-cols-1 md:grid-cols-4 gap-3">
        <div className="md:col-span-2">
          <label className="text-xs text-slate-500">标题 *</label>
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="例如：AI Workspace Manager 代码审计指令"
            className="mt-1 w-full px-3 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
          />
        </div>
        <div>
          <label className="text-xs text-slate-500">记录类型</label>
          <select
            value={kind}
            onChange={(e) => setKind(e.target.value as PromptKind)}
            className="mt-1 w-full px-3 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
          >
            <option value="prompt">普通提示词</option>
            <option value="template">可复用模板</option>
          </select>
        </div>
        <div>
          <label className="text-xs text-slate-500">当前版本 ({currentVersion})</label>
          <div className="mt-1 flex items-center gap-2">
            <select
              value={versionStatus}
              onChange={(e) => setVersionStatus(e.target.value as 'draft' | 'published')}
              className="flex-1 px-2.5 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
            >
              <option value="draft">草稿</option>
              <option value="published">正式版</option>
            </select>
            <label className="flex items-center gap-1 text-xs cursor-pointer">
              <input type="checkbox" checked={isStable} onChange={(e) => setIsStable(e.target.checked)} />
              稳定版
            </label>
          </div>
        </div>

        <div>
          <label className="text-xs text-slate-500">主分类</label>
          <select
            value={categoryId}
            onChange={(e) => {
              setCategoryId(e.target.value);
              setSubcategoryId('');
            }}
            className="mt-1 w-full px-3 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
          >
            <option value="">未分类</option>
            {topCategories.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="text-xs text-slate-500">子分类</label>
          <select
            value={subcategoryId}
            onChange={(e) => setSubcategoryId(e.target.value)}
            disabled={subCategories.length === 0}
            className="mt-1 w-full px-3 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 disabled:opacity-50"
          >
            <option value="">无子分类</option>
            {subCategories.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="text-xs text-slate-500">标签（逗号分隔）</label>
          <input
            value={tagsText}
            onChange={(e) => setTagsText(e.target.value)}
            placeholder="例如：审计, 本地安全, V0.1"
            className="mt-1 w-full px-3 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
          />
        </div>
        <div>
          <label className="text-xs text-slate-500">关联项目</label>
          <input
            value={relatedProject}
            onChange={(e) => setRelatedProject(e.target.value)}
            placeholder="例如：AI Prompt Manager"
            className="mt-1 w-full px-3 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
          />
        </div>

        <div className="md:col-span-4">
          <label className="text-xs text-slate-500">功能简介</label>
          <input
            value={summary}
            onChange={(e) => setSummary(e.target.value)}
            placeholder="简述该提示词的适用场景与核心作用"
            className="mt-1 w-full px-3 py-1.5 text-sm rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
          />
        </div>
      </div>

      {/* Editor + Preview */}
      <div className={`grid gap-4 ${showPreview ? 'grid-cols-1 lg:grid-cols-2' : 'grid-cols-1'}`}>
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3 flex flex-col">
          <div className="flex items-center justify-between text-xs text-slate-500 pb-2">
            <span>Markdown 正文编辑（支持超长任务书，共 {content.length} 字符）</span>
            <label className="flex items-center gap-1.5 cursor-pointer text-amber-600 dark:text-amber-400">
              <input
                type="checkbox"
                checked={needsImprovement}
                onChange={(e) => setNeedsImprovement(e.target.checked)}
              />
              标记为待完善
            </label>
          </div>
          <textarea
            value={content}
            onChange={(e) => setContent(e.target.value)}
            rows={20}
            placeholder="在此编写提示词正文，支持 Markdown 语法及 {{变量名}} 占位符..."
            className="w-full flex-1 font-mono text-sm p-3 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-y"
          />
        </div>

        {showPreview && (
          <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 overflow-y-auto max-h-[600px]">
            <div className="text-xs text-slate-500 pb-2 border-b border-slate-100 dark:border-slate-800 mb-3">
              Markdown 实时预览
            </div>
            <MarkdownView content={content || '*暂无正文内容*'} />
          </div>
        )}
      </div>

      {/* Local Lint Issues */}
      {lintIssues.length > 0 && (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-2">
          <div className="text-sm font-semibold">本地规则检查结果（仅提醒，不自动修改原文）</div>
          <div className="space-y-1.5">
            {lintIssues.map((issue) => (
              <div
                key={issue.id}
                className={`p-2.5 rounded-lg text-xs flex items-start gap-2 ${
                  issue.severity === 'error'
                    ? 'bg-rose-500/10 text-rose-700 dark:text-rose-300'
                    : 'bg-amber-500/10 text-amber-700 dark:text-amber-300'
                }`}
              >
                {issue.severity === 'error' ? (
                  <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                ) : (
                  <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                )}
                <div>
                  <span className="font-semibold">
                    [{issue.severity === 'error' ? '确定性错误' : '启发式建议'}] {issue.title}：
                  </span>
                  <span>{issue.message}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Template Variables Editor */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-semibold">模板变量定义（用于模板中心表单生成）</h3>
            <p className="text-xs text-slate-500">支持文本、多行文本、数字、日期、布尔值与下拉选项。</p>
          </div>
          <button
            onClick={addVariable}
            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-xs font-medium"
          >
            <Plus className="w-3.5 h-3.5" /> 添加变量
          </button>
        </div>
        {variables.length === 0 ? (
          <div className="text-xs text-slate-400">暂无变量定义</div>
        ) : (
          <div className="space-y-2">
            {variables.map((v, idx) => (
              <div key={idx} className="grid grid-cols-1 md:grid-cols-6 gap-2 items-center p-2 rounded-lg bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800">
                <input
                  value={v.name}
                  onChange={(e) => {
                    const next = [...variables];
                    next[idx] = { ...v, name: e.target.value };
                    setVariables(next);
                  }}
                  placeholder="变量名 (英文/下划线)"
                  className="px-2 py-1 text-xs rounded border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
                />
                <input
                  value={v.label}
                  onChange={(e) => {
                    const next = [...variables];
                    next[idx] = { ...v, label: e.target.value };
                    setVariables(next);
                  }}
                  placeholder="显示名称"
                  className="px-2 py-1 text-xs rounded border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
                />
                <select
                  value={v.type}
                  onChange={(e) => {
                    const next = [...variables];
                    next[idx] = { ...v, type: e.target.value as VariableType };
                    setVariables(next);
                  }}
                  className="px-2 py-1 text-xs rounded border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
                >
                  <option value="text">单行文本</option>
                  <option value="textarea">多行文本</option>
                  <option value="number">数字</option>
                  <option value="date">日期</option>
                  <option value="boolean">布尔值</option>
                  <option value="select">选项</option>
                </select>
                <input
                  value={v.default_value}
                  onChange={(e) => {
                    const next = [...variables];
                    next[idx] = { ...v, default_value: e.target.value };
                    setVariables(next);
                  }}
                  placeholder={v.type === 'select' ? '默认值' : '默认值（可选）'}
                  className="px-2 py-1 text-xs rounded border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900"
                />
                <label className="flex items-center gap-1.5 text-xs">
                  <input
                    type="checkbox"
                    checked={v.required}
                    onChange={(e) => {
                      const next = [...variables];
                      next[idx] = { ...v, required: e.target.checked };
                      setVariables(next);
                    }}
                  />
                  必填
                </label>
                <button
                  onClick={() => setVariables(variables.filter((_, i) => i !== idx))}
                  className="justify-self-end p-1 text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/50 rounded"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Models, Clients, Snapshot & Extended Notes */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3">
          <h3 className="text-sm font-semibold">适用模型与客户端</h3>
          <div>
            <div className="text-xs text-slate-500 mb-1.5">适用 AI 模型</div>
            <div className="flex flex-wrap gap-1.5">
              {modelList.map((m) => (
                <button
                  key={m.id}
                  onClick={() => toggleItem(targetModels, setTargetModels, m.name)}
                  className={`px-2.5 py-1 rounded-md text-xs border transition ${
                    targetModels.includes(m.name)
                      ? 'bg-indigo-600 text-white border-indigo-600'
                      : 'border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300'
                  }`}
                >
                  {m.name}
                </button>
              ))}
            </div>
          </div>
          <div>
            <div className="text-xs text-slate-500 mb-1.5">适用客户端</div>
            <div className="flex flex-wrap gap-1.5">
              {clientList.map((c) => (
                <button
                  key={c.id}
                  onClick={() => toggleItem(targetClients, setTargetClients, c.name)}
                  className={`px-2.5 py-1 rounded-md text-xs border transition ${
                    targetClients.includes(c.name)
                      ? 'bg-emerald-600 text-white border-emerald-600'
                      : 'border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300'
                  }`}
                >
                  {c.name}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-3">
          <h3 className="text-sm font-semibold">版本快照与经验备注</h3>
          {promptId && (
            <div className="flex flex-wrap gap-2">
              <input
                value={snapshotVersion}
                onChange={(e) => setSnapshotVersion(e.target.value)}
                placeholder="版本号（留空自动递增）"
                className="w-44 px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
              />
              <input
                value={snapshotChangelog}
                onChange={(e) => setSnapshotChangelog(e.target.value)}
                placeholder="版本更新说明..."
                className="flex-1 px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
              />
              <button
                onClick={handleCreateSnapshot}
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-800 dark:bg-slate-700 text-white text-xs font-medium"
              >
                <Camera className="w-3.5 h-3.5" /> 创建快照
              </button>
            </div>
          )}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            <input
              value={effectivenessNote}
              onChange={(e) => setEffectivenessNote(e.target.value)}
              placeholder="使用效果评价..."
              className="px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
            />
            <input
              value={knownLimitations}
              onChange={(e) => setKnownLimitations(e.target.value)}
              placeholder="已知局限性..."
              className="px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
            />
          </div>
          <input
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="其他备注..."
            className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950"
          />
        </div>
      </div>
    </div>
  );
}
