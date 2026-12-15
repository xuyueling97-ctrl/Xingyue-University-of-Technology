import { randomUUID } from 'node:crypto';
import type { PromptRecord, TemplateVariable } from '../shared/types.ts';
import type { PromptRepository } from './repository.ts';

export interface ExportBundle {
  format: 'ai-prompt-manager-json';
  schema_version: number;
  exported_at: string;
  items: PromptRecord[];
}

export interface ImportPreviewItem {
  title: string;
  kind: 'prompt' | 'template';
  content: string;
  summary: string;
  tags: string[];
  variables: TemplateVariable[];
  category_id: string | null;
  related_project: string;
  conflict_with_id: string | null;
  conflict_reason: string | null;
}

export interface ImportPreviewResult {
  valid: boolean;
  items: ImportPreviewItem[];
  conflicts: number;
  errors: string[];
}

function escapeCsvCell(val: string): string {
  // Neutralize spreadsheet formula injection (=, +, -, @, tab, CR)
  const safeVal = /^[=+\-@\t\r]/.test(val) ? `'${val}` : val;
  if (/[",\r\n]/.test(safeVal)) {
    return `"${safeVal.replace(/"/g, '""')}"`;
  }
  return safeVal;
}

export function exportPromptsToFormat(
  items: PromptRecord[],
  format: 'json' | 'markdown' | 'txt' | 'csv'
): { content: string; mimeType: string; extension: string } {
  if (format === 'json') {
    const bundle: ExportBundle = {
      format: 'ai-prompt-manager-json',
      schema_version: 1,
      exported_at: new Date().toISOString(),
      items,
    };
    return {
      content: JSON.stringify(bundle, null, 2),
      mimeType: 'application/json; charset=utf-8',
      extension: 'json',
    };
  }

  if (format === 'csv') {
    const headers = [
      'id',
      'kind',
      'title',
      'summary',
      'tags',
      'target_models',
      'current_version',
      'related_project',
      'usage_count',
      'manual_rating',
      'content',
      'updated_at',
    ];
    const lines = [headers.join(',')];
    for (const item of items) {
      const row = [
        item.id,
        item.kind,
        item.title,
        item.summary,
        item.tags.join(';'),
        item.target_models.join(';'),
        item.current_version,
        item.related_project,
        String(item.usage_count),
        item.manual_rating !== null ? String(item.manual_rating) : '',
        item.content,
        item.updated_at,
      ].map((cell) => escapeCsvCell(cell));
      lines.push(row.join(','));
    }
    // Add UTF-8 BOM for Excel on Windows compatibility
    return {
      content: '\uFEFF' + lines.join('\r\n'),
      mimeType: 'text/csv; charset=utf-8',
      extension: 'csv',
    };
  }

  if (format === 'markdown') {
    const blocks = items.map((item) => {
      const meta = [
        `<!-- apm-meta: kind=${item.kind} version=${item.current_version} tags=${item.tags.join(',')} -->`,
        `# ${item.title}`,
        item.summary ? `> ${item.summary}` : '',
        '',
        item.content,
      ]
        .filter((l) => l !== '')
        .join('\n');
      return meta;
    });
    return {
      content: blocks.join('\n\n---\n\n'),
      mimeType: 'text/markdown; charset=utf-8',
      extension: 'md',
    };
  }

  // txt
  const txtBlocks = items.map((item) => {
    return [`标题：${item.title}`, `类型：${item.kind}`, `版本：${item.current_version}`, '', item.content].join('\n');
  });
  return {
    content: txtBlocks.join('\n\n========================================\n\n'),
    mimeType: 'text/plain; charset=utf-8',
    extension: 'txt',
  };
}

function parseCsvRows(raw: string): string[][] {
  const cleaned = raw.replace(/^\uFEFF/, '');
  const rows: string[][] = [];
  let row: string[] = [];
  let cell = '';
  let inQuotes = false;

  for (let i = 0; i < cleaned.length; i++) {
    const ch = cleaned[i];
    const next = cleaned[i + 1];

    if (inQuotes) {
      if (ch === '"' && next === '"') {
        cell += '"';
        i++;
      } else if (ch === '"') {
        inQuotes = false;
      } else {
        cell += ch;
      }
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === ',') {
      row.push(cell);
      cell = '';
    } else if (ch === '\r' && next === '\n') {
      row.push(cell);
      rows.push(row);
      row = [];
      cell = '';
      i++;
    } else if (ch === '\n' || ch === '\r') {
      row.push(cell);
      rows.push(row);
      row = [];
      cell = '';
    } else {
      cell += ch;
    }
  }
  if (cell.length > 0 || row.length > 0) {
    row.push(cell);
    rows.push(row);
  }
  return rows;
}

export function previewImport(
  repo: PromptRepository,
  rawContent: string,
  format: 'json' | 'markdown' | 'txt' | 'csv',
  defaultFilename?: string
): ImportPreviewResult {
  const errors: string[] = [];
  const parsedItems: Array<Omit<ImportPreviewItem, 'conflict_with_id' | 'conflict_reason'>> = [];
  const cleaned = rawContent.replace(/^\uFEFF/, '').trim();

  if (!cleaned) {
    return { valid: false, items: [], conflicts: 0, errors: ['导入文件内容为空'] };
  }

  if (format === 'json') {
    try {
      const data = JSON.parse(cleaned) as unknown;
      let rawList: unknown[] = [];
      if (Array.isArray(data)) {
        rawList = data;
      } else if (data && typeof data === 'object' && Array.isArray((data as { items?: unknown[] }).items)) {
        rawList = (data as { items: unknown[] }).items;
      } else if (data && typeof data === 'object' && 'title' in data && 'content' in data) {
        rawList = [data];
      } else {
        errors.push('JSON 数据结构不兼容：需要包含 items 数组或单条提示词对象（含 title 与 content）');
      }

      for (const entry of rawList) {
        if (!entry || typeof entry !== 'object') continue;
        const rec = entry as Record<string, unknown>;
        if (!rec.title || typeof rec.title !== 'string') {
          errors.push('存在缺少 title 字段的记录');
          continue;
        }
        parsedItems.push({
          title: rec.title.trim(),
          kind: rec.kind === 'template' ? 'template' : 'prompt',
          content: typeof rec.content === 'string' ? rec.content : '',
          summary: typeof rec.summary === 'string' ? rec.summary : '',
          tags: Array.isArray(rec.tags) ? rec.tags.map(String) : [],
          variables: Array.isArray(rec.variables) ? (rec.variables as TemplateVariable[]) : [],
          category_id: typeof rec.category_id === 'string' ? rec.category_id : null,
          related_project: typeof rec.related_project === 'string' ? rec.related_project : '',
        });
      }
    } catch (err) {
      errors.push(`JSON 解析失败: ${err instanceof Error ? err.message : '格式错误'}`);
    }
  } else if (format === 'csv') {
    const rows = parseCsvRows(cleaned);
    if (rows.length < 2) {
      errors.push('CSV 文件至少需要表头行和一行数据');
    } else {
      const headers = rows[0].map((h) => h.trim().toLowerCase());
      const titleIdx = headers.indexOf('title');
      const contentIdx = headers.indexOf('content');
      if (titleIdx === -1 || contentIdx === -1) {
        errors.push('CSV 必须包含 title 与 content 列');
      } else {
        for (let i = 1; i < rows.length; i++) {
          const r = rows[i];
          if (!r[titleIdx]?.trim()) continue;
          const kindIdx = headers.indexOf('kind');
          const summaryIdx = headers.indexOf('summary');
          const tagsIdx = headers.indexOf('tags');
          const projIdx = headers.indexOf('related_project');
          parsedItems.push({
            title: r[titleIdx].trim(),
            kind: kindIdx !== -1 && r[kindIdx] === 'template' ? 'template' : 'prompt',
            content: r[contentIdx] ?? '',
            summary: summaryIdx !== -1 ? r[summaryIdx] ?? '' : '',
            tags: tagsIdx !== -1 && r[tagsIdx] ? r[tagsIdx].split(';').map((s) => s.trim()).filter(Boolean) : [],
            variables: [],
            category_id: null,
            related_project: projIdx !== -1 ? r[projIdx] ?? '' : '',
          });
        }
      }
    }
  } else {
    // Markdown or TXT: extract first # heading as title if present, else use filename
    const firstHeading = cleaned.match(/^#\s+(.+)$/m);
    const title = firstHeading?.[1]?.trim() || defaultFilename?.replace(/\.(md|txt)$/i, '') || '导入的提示词';
    parsedItems.push({
      title,
      kind: 'prompt',
      content: cleaned,
      summary: '',
      tags: [],
      variables: [],
      category_id: null,
      related_project: '',
    });
  }

  const existing = repo.listPrompts({ kind: 'all', limit: 2000 }).items;
  const titleMap = new Map(existing.map((p) => [`${p.kind}:${p.title}`, p]));

  let conflicts = 0;
  const items: ImportPreviewItem[] = parsedItems.map((item) => {
    const match = titleMap.get(`${item.kind}:${item.title}`);
    if (match) {
      conflicts++;
      return {
        ...item,
        conflict_with_id: match.id,
        conflict_reason: `已存在同名${item.kind === 'template' ? '模板' : '提示词'}`,
      };
    }
    return {
      ...item,
      conflict_with_id: null,
      conflict_reason: null,
    };
  });

  return {
    valid: errors.length === 0 && items.length > 0,
    items,
    conflicts,
    errors,
  };
}

export function commitImport(
  repo: PromptRepository,
  items: ImportPreviewItem[],
  conflictStrategy: 'skip' | 'overwrite' | 'keep_both'
): { created: number; updated: number; skipped: number } {
  let created = 0;
  let updated = 0;
  let skipped = 0;

  const db = repo.db;
  const validCategoryIds = new Set(repo.listCategories().map((c) => c.id));
  const sanitizeCatId = (cid: string | null) => (cid && validCategoryIds.has(cid) ? cid : null);

  // Single transaction for the whole batch. All repository write helpers used
  // below avoid opening nested transactions, so one failure rolls everything back.
  db.exec('BEGIN TRANSACTION');
  try {
    for (const item of items) {
      if (item.conflict_with_id) {
        if (conflictStrategy === 'skip') {
          skipped++;
          continue;
        }
        if (conflictStrategy === 'overwrite') {
          const existing = repo.getPromptById(item.conflict_with_id);
          if (!existing) {
            skipped++;
            continue;
          }
          if (existing.deleted_at) {
            skipped++;
            continue;
          }
          const snapshotId = randomUUID();
          const nowStamp = new Date().toISOString();
          db.prepare(`
            INSERT INTO prompt_versions (id, prompt_id, version_number, title, content, variables_json, changelog, status, is_stable, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
          `).run(
            snapshotId,
            existing.id,
            existing.current_version,
            existing.title,
            existing.content,
            JSON.stringify(existing.variables),
            '导入覆盖前自动快照',
            existing.version_status,
            existing.is_stable ? 1 : 0,
            nowStamp
          );
          db.prepare(`
            UPDATE prompts SET
              title = ?, content = ?, summary = ?, tags_json = ?, variables_json = ?,
              related_project = ?, version_status = ?, updated_at = ?
            WHERE id = ? AND deleted_at IS NULL
          `).run(
            existing.title,
            item.content,
            item.summary,
            JSON.stringify(item.tags),
            JSON.stringify(item.variables),
            item.related_project,
            existing.version_status,
            nowStamp,
            existing.id
          );
          updated++;
          continue;
        }
        // keep_both
        repo.createPromptInTransaction({
          title: `${item.title}（导入）`,
          kind: item.kind,
          content: item.content,
          summary: item.summary,
          tags: item.tags,
          variables: item.variables,
          category_id: sanitizeCatId(item.category_id),
          related_project: item.related_project,
        });
        created++;
      } else {
        repo.createPromptInTransaction({
          title: item.title,
          kind: item.kind,
          content: item.content,
          summary: item.summary,
          tags: item.tags,
          variables: item.variables,
          category_id: sanitizeCatId(item.category_id),
          related_project: item.related_project,
        });
        created++;
      }
    }
    db.exec('COMMIT');
    return { created, updated, skipped };
  } catch (err) {
    db.exec('ROLLBACK');
    throw err;
  }
}
