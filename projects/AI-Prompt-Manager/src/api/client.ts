import type {
  AiModelProfile,
  BackupInfo,
  Category,
  DashboardStats,
  IntegrityReport,
  LintIssue,
  PromptEvaluation,
  PromptModelAdaptation,
  PromptModule,
  PromptRecord,
  PromptVersion,
  TemplateVariable,
} from '../../shared/types.ts';

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...(options?.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error((data as { error?: string }).error || `请求失败 (${res.status})`);
  }
  return data as T;
}

export const api = {
  // Dashboard
  getDashboard: () => request<DashboardStats>('/api/dashboard'),

  // Prompts & Templates
  listPrompts: (params: Record<string, string | boolean | number | undefined> = {}) => {
    const sp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '') sp.set(k, String(v));
    });
    return request<{ items: PromptRecord[]; total: number }>(`/api/prompts?${sp.toString()}`);
  },
  getPrompt: (id: string) => request<PromptRecord>(`/api/prompts/${id}`),
  createPrompt: (payload: Partial<PromptRecord>) =>
    request<PromptRecord>('/api/prompts', { method: 'POST', body: JSON.stringify(payload) }),
  updatePrompt: (id: string, payload: Partial<PromptRecord>) =>
    request<PromptRecord>(`/api/prompts/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  duplicatePrompt: (id: string) =>
    request<PromptRecord>(`/api/prompts/${id}/duplicate`, { method: 'POST' }),
  recordUsage: (id: string) =>
    request<PromptRecord>(`/api/prompts/${id}/use`, { method: 'POST' }),
  softDeletePrompt: (id: string) =>
    request<{ ok: boolean }>(`/api/prompts/${id}`, { method: 'DELETE' }),
  restorePrompt: (id: string) =>
    request<{ ok: boolean }>(`/api/prompts/${id}/restore`, { method: 'POST' }),
  hardDeletePrompt: (id: string) =>
    request<{ ok: boolean }>(`/api/prompts/${id}/permanent`, { method: 'DELETE' }),

  // Versions
  listVersions: (promptId: string) => request<PromptVersion[]>(`/api/prompts/${promptId}/versions`),
  createVersionSnapshot: (
    promptId: string,
    payload: { version_number?: string; changelog?: string; status?: 'draft' | 'published'; is_stable?: boolean }
  ) => request<PromptVersion>(`/api/prompts/${promptId}/versions`, { method: 'POST', body: JSON.stringify(payload) }),
  restoreVersion: (promptId: string, versionId: string) =>
    request<{ prompt: PromptRecord; newVersion: PromptVersion }>(`/api/prompts/${promptId}/versions/${versionId}/restore`, {
      method: 'POST',
    }),
  diffVersions: (promptId: string, fromId: string, toId: string) =>
    request<{ from: PromptVersion; to: PromptVersion; changes: Array<{ value: string; added?: boolean; removed?: boolean }> }>(
      `/api/prompts/${promptId}/versions/diff?from=${encodeURIComponent(fromId)}&to=${encodeURIComponent(toId)}`
    ),

  // Template Render & Lint
  renderTemplate: (content: string, values: Record<string, string | number | boolean>, variables: TemplateVariable[]) =>
    request<{
      rendered: string;
      detectedVariables: string[];
      missingVariables: string[];
      unclosedTags: Array<{ line: number; snippet: string }>;
      lint: LintIssue[];
    }>('/api/templates/render', {
      method: 'POST',
      body: JSON.stringify({ content, values, variables }),
    }),
  lintPrompt: (payload: { content: string; title?: string; variables?: TemplateVariable[]; categoryName?: string }) =>
    request<{ issues: LintIssue[] }>('/api/lint', { method: 'POST', body: JSON.stringify(payload) }),

  // Categories
  listCategories: () => request<Category[]>('/api/categories'),
  createCategory: (payload: { name: string; parent_id?: string | null; description?: string }) =>
    request<Category>('/api/categories', { method: 'POST', body: JSON.stringify(payload) }),
  updateCategory: (id: string, payload: Partial<Category>) =>
    request<Category>(`/api/categories/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteCategory: (id: string) => request<{ ok: boolean }>(`/api/categories/${id}`, { method: 'DELETE' }),

  // Modules
  listModules: () => request<PromptModule[]>('/api/modules'),
  createModule: (payload: { name: string; module_type: string; content: string; description?: string }) =>
    request<PromptModule>('/api/modules', { method: 'POST', body: JSON.stringify(payload) }),
  updateModule: (id: string, payload: Partial<PromptModule>) =>
    request<PromptModule>(`/api/modules/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteModule: (id: string) => request<{ ok: boolean }>(`/api/modules/${id}`, { method: 'DELETE' }),

  // Models & Adaptations
  listModels: () => request<AiModelProfile[]>('/api/models'),
  upsertModel: (payload: Partial<AiModelProfile> & { name: string; kind: 'model' | 'client' }) =>
    request<AiModelProfile>('/api/models', { method: 'POST', body: JSON.stringify(payload) }),
  listAdaptations: (promptId?: string) =>
    request<PromptModelAdaptation[]>(promptId ? `/api/adaptations?prompt_id=${promptId}` : '/api/adaptations'),
  upsertAdaptation: (payload: {
    prompt_id: string;
    model_id: string;
    model_name: string;
    adapted_content: string;
    adjustment_notes?: string;
    performance_notes?: string;
  }) => request<PromptModelAdaptation>('/api/adaptations', { method: 'POST', body: JSON.stringify(payload) }),

  // Evaluations
  listEvaluations: (promptId?: string) =>
    request<PromptEvaluation[]>(promptId ? `/api/evaluations?prompt_id=${promptId}` : '/api/evaluations'),
  createEvaluation: (payload: Omit<PromptEvaluation, 'id' | 'created_at'>) =>
    request<PromptEvaluation>('/api/evaluations', { method: 'POST', body: JSON.stringify(payload) }),

  // Import & Export
  exportData: (payload: {
    ids?: string[];
    format: 'json' | 'markdown' | 'txt' | 'csv';
    include_all?: boolean;
    allow_truncated?: boolean;
  }) =>
    request<{
      content: string;
      mimeType: string;
      extension: string;
      total: number;
      exported: number;
      truncated: boolean;
    }>('/api/export', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  previewImport: (payload: { content: string; format: 'json' | 'markdown' | 'txt' | 'csv'; filename?: string }) =>
    request<{
      valid: boolean;
      items: Array<Record<string, unknown>>;
      conflicts: number;
      errors: string[];
    }>('/api/import/preview', { method: 'POST', body: JSON.stringify(payload) }),
  commitImport: (payload: { items: Array<Record<string, unknown>>; conflict_strategy: 'skip' | 'overwrite' | 'keep_both' }) =>
    request<{ created: number; updated: number; skipped: number }>('/api/import/commit', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  // System
  getIntegrity: () => request<IntegrityReport>('/api/system/integrity'),
  listBackups: () =>
    request<
      Array<
        BackupInfo & {
          usable: boolean;
          usable_count: number;
          restore_in_use: boolean;
        }
      >
    >('/api/system/backups'),
  createBackup: (label?: string) =>
    request<BackupInfo>('/api/system/backups', { method: 'POST', body: JSON.stringify({ label }) }),
  deleteBackups: (filenames: string[]) =>
    request<{
      deleted: string[];
      failed: Array<{ filename: string; error: string }>;
      remaining_usable: number;
    }>('/api/system/backups', { method: 'DELETE', body: JSON.stringify({ filenames }) }),
  restoreBackup: (filename: string) =>
    request<{ ok: boolean; message: string }>('/api/system/backups/restore', {
      method: 'POST',
      body: JSON.stringify({ filename }),
    }),
  getSettings: () => request<Record<string, string>>('/api/settings'),
  updateSettings: (patch: Record<string, string>) =>
    request<Record<string, string>>('/api/settings', { method: 'PUT', body: JSON.stringify(patch) }),
};
