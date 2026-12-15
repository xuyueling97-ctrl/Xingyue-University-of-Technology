import type { TemplateVariable } from '../shared/types.ts';

export interface RenderResult {
  rendered: string;
  detectedVariables: string[];
  missingVariables: string[];
  unclosedTags: Array<{ line: number; snippet: string }>;
}

const VAR_REGEX = /\{\{\s*([a-zA-Z0-9_\u4e00-\u9fa5.-]+)\s*\}\}/g;

export function extractVariableNames(content: string): string[] {
  const found = new Set<string>();
  let match: RegExpExecArray | null;
  const re = new RegExp(VAR_REGEX.source, 'g');
  while ((match = re.exec(content)) !== null) {
    found.add(match[1]);
  }
  return Array.from(found);
}

export function findUnclosedVariableTags(content: string): Array<{ line: number; snippet: string }> {
  const issues: Array<{ line: number; snippet: string }> = [];
  const lines = content.split(/\r?\n/);

  lines.forEach((lineText, idx) => {
    const stripped = lineText.replace(VAR_REGEX, '');
    if (stripped.includes('{{') || stripped.includes('}}')) {
      issues.push({
        line: idx + 1,
        snippet: lineText.trim().slice(0, 120),
      });
    }
  });

  return issues;
}

/**
 * Pure text replacement for template variables.
 * Never evaluates code, never alters original template outside matched placeholders,
 * and safely handles multi-line values and special `$` characters.
 */
export function renderTemplate(
  content: string,
  values: Record<string, string | number | boolean | undefined | null>,
  declaredVariables: TemplateVariable[] = []
): RenderResult {
  const detectedVariables = extractVariableNames(content);
  const unclosedTags = findUnclosedVariableTags(content);
  const varMetaMap = new Map(declaredVariables.map((v) => [v.name, v]));
  const missingSet = new Set<string>();

  const rendered = content.replace(VAR_REGEX, (fullMatch, varName: string) => {
    const rawVal = values[varName];
    const meta = varMetaMap.get(varName);

    let resolved: string | undefined;
    if (rawVal !== undefined && rawVal !== null && String(rawVal) !== '') {
      if (typeof rawVal === 'boolean') {
        resolved = rawVal ? '是' : '否';
      } else {
        resolved = String(rawVal);
      }
    } else if (meta?.default_value !== undefined && meta.default_value !== '') {
      resolved = meta.default_value;
    }

    if (resolved === undefined) {
      missingSet.add(varName);
      return fullMatch;
    }

    // Function return in replace() prevents `$&`, `$1`, `$$` special replacement interpretation
    return resolved;
  });

  // Also check required declared variables that might not have been filled even if not in body
  for (const v of declaredVariables) {
    if (v.required) {
      const val = values[v.name];
      const hasVal = val !== undefined && val !== null && String(val).trim() !== '';
      const hasDefault = v.default_value !== undefined && v.default_value.trim() !== '';
      if (!hasVal && !hasDefault) {
        missingSet.add(v.name);
      }
    }
  }

  return {
    rendered,
    detectedVariables,
    missingVariables: Array.from(missingSet),
    unclosedTags,
  };
}
