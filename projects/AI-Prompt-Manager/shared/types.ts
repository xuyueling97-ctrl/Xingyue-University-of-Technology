export type PromptKind = 'prompt' | 'template';
export type VersionStatus = 'draft' | 'published';
export type VariableType = 'text' | 'textarea' | 'number' | 'date' | 'boolean' | 'select';
export type QualityLevel = 'excellent' | 'good' | 'fair' | 'poor';

export interface TemplateVariable {
  name: string;
  label: string;
  type: VariableType;
  required: boolean;
  default_value: string;
  options?: string[];
  description?: string;
}

export interface PromptRecord {
  id: string;
  kind: PromptKind;
  is_preset: boolean;
  title: string;
  content: string;
  summary: string;
  category_id: string | null;
  subcategory_id: string | null;
  tags: string[];
  target_models: string[];
  target_clients: string[];
  current_version: string;
  version_status: VersionStatus;
  is_stable: boolean;
  is_favorite: boolean;
  is_archived: boolean;
  needs_improvement: boolean;
  usage_count: number;
  last_used_at: string | null;
  manual_rating: number | null;
  effectiveness_note: string;
  known_limitations: string;
  related_project: string;
  notes: string;
  variables: TemplateVariable[];
  deleted_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface Category {
  id: string;
  name: string;
  parent_id: string | null;
  is_preset: boolean;
  sort_order: number;
  description: string;
}

export interface PromptModule {
  id: string;
  name: string;
  module_type: string;
  content: string;
  description: string;
  is_preset: boolean;
  sort_order: number;
  created_at: string;
  updated_at: string;
}

export interface PromptVersion {
  id: string;
  prompt_id: string;
  version_number: string;
  title: string;
  content: string;
  variables: TemplateVariable[];
  changelog: string;
  status: VersionStatus;
  is_stable: boolean;
  created_at: string;
}

export interface AiModelProfile {
  id: string;
  name: string;
  kind: 'model' | 'client';
  characteristics: string;
  suitable_tasks: string;
  prompt_tips: string;
  actual_performance: string;
  is_preset: boolean;
  created_at: string;
  updated_at: string;
}

export interface PromptModelAdaptation {
  id: string;
  prompt_id: string;
  model_id: string;
  model_name: string;
  adapted_content: string;
  adjustment_notes: string;
  performance_notes: string;
  updated_at: string;
}

export interface PromptEvaluation {
  id: string;
  prompt_id: string;
  used_at: string;
  model_name: string;
  version_number: string;
  project_name: string;
  task_completed: boolean;
  instruction_following: QualityLevel;
  output_quality: QualityLevel;
  needs_rework: boolean;
  rating: number;
  review_notes: string;
  improvement_suggestions: string;
  created_at: string;
}

export interface LintIssue {
  id: string;
  severity: 'error' | 'warning';
  rule_id: string;
  title: string;
  message: string;
  line: number | null;
}

export interface DashboardStats {
  total_prompts: number;
  total_templates: number;
  total_versions: number;
  total_evaluations: number;
  category_stats: Array<{ category_id: string | null; category_name: string; count: number }>;
  recent_edited: PromptRecord[];
  recent_used: PromptRecord[];
  favorite_prompts: PromptRecord[];
  top_templates: PromptRecord[];
  needs_improvement_prompts: PromptRecord[];
}

export interface BackupInfo {
  filename: string;
  path: string;
  size_bytes: number;
  created_at: string;
  /** auto = 启动自动备份；manual = 手动备份；pre-restore = 恢复前应急备份 */
  backup_type: 'auto' | 'manual' | 'pre-restore';
}

export interface IntegrityReport {
  ok: boolean;
  sqlite_integrity: string;
  schema_version: number;
  prompt_count: number;
  template_count: number;
  version_count: number;
  orphan_versions: number;
  checked_at: string;
}
