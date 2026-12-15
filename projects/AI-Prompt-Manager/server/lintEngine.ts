import { randomUUID } from 'node:crypto';
import type { LintIssue, TemplateVariable } from '../shared/types.ts';
import { extractVariableNames, findUnclosedVariableTags } from './templateEngine.ts';

interface SecretPattern {
  name: string;
  regex: RegExp;
}

const SECRET_PATTERNS: SecretPattern[] = [
  { name: 'OpenAI / 通用 sk- 密钥', regex: /\bsk-[A-Za-z0-9_-]{20,}\b/ },
  { name: 'GitHub Token', regex: /\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b/ },
  { name: 'AWS Access Key', regex: /\bAKIA[0-9A-Z]{16}\b/ },
  { name: '私钥块 (Private Key)', regex: /-----BEGIN [A-Z ]*PRIVATE KEY-----/ },
  { name: 'Bearer Token', regex: /\bBearer\s+[A-Za-z0-9\-._~+/]{20,}=*\b/ },
  { name: '硬编码密码/密钥赋值', regex: /\b(password|passwd|api_key|apikey|secret_key|access_token)\s*[:=]\s*['"][^'"\s]{6,}['"]/i },
];

export interface LintOptions {
  content: string;
  title?: string;
  variables?: TemplateVariable[];
  variableValues?: Record<string, string>;
  categoryName?: string;
}

/**
 * Local rule-based prompt quality & safety checker.
 * Explicitly separates deterministic errors ('error') from heuristic suggestions ('warning').
 */
export function lintPrompt(options: LintOptions): LintIssue[] {
  const { content, variables = [], variableValues, categoryName = '' } = options;
  const issues: LintIssue[] = [];
  const lines = content.split(/\r?\n/);

  // 1. Deterministic: Unclosed variable tags
  const unclosed = findUnclosedVariableTags(content);
  for (const u of unclosed) {
    issues.push({
      id: randomUUID(),
      severity: 'error',
      rule_id: 'UNCLOSED_VAR_TAG',
      title: '未闭合的模板变量标记',
      message: `第 ${u.line} 行存在未成对的 {{ 或 }} 标记: ${u.snippet}`,
      line: u.line,
    });
  }

  // 2. Deterministic: Unfilled variables (when variableValues is provided)
  const detectedVars = extractVariableNames(content);
  if (variableValues) {
    for (const varName of detectedVars) {
      const val = variableValues[varName];
      const decl = variables.find((v) => v.name === varName);
      if ((val === undefined || val === '') && (!decl || !decl.default_value)) {
        issues.push({
          id: randomUUID(),
          severity: 'error',
          rule_id: 'UNFILLED_VARIABLE',
          title: '未填写的模板变量',
          message: `变量 {{${varName}}} 尚未填写且无默认值。`,
          line: null,
        });
      }
    }
  } else if (detectedVars.length > 0 && variables.length > 0) {
    const declaredSet = new Set(variables.map((v) => v.name));
    for (const varName of detectedVars) {
      if (!declaredSet.has(varName)) {
        issues.push({
          id: randomUUID(),
          severity: 'warning',
          rule_id: 'UNDECLARED_VARIABLE',
          title: '未声明的模板变量',
          message: `正文中引用了 {{${varName}}}，但变量定义列表中未登记该变量。`,
          line: null,
        });
      }
    }
  }

  // 3. Deterministic: Suspected sensitive credentials
  lines.forEach((lineText, idx) => {
    for (const pat of SECRET_PATTERNS) {
      if (pat.regex.test(lineText)) {
        issues.push({
          id: randomUUID(),
          severity: 'error',
          rule_id: 'SUSPECTED_SECRET',
          title: `疑似包含敏感凭证 (${pat.name})`,
          message: `第 ${idx + 1} 行匹配到敏感凭证模式，请确认是否已脱敏。`,
          line: idx + 1,
        });
      }
    }
  });

  // 4. Heuristic: Empty markdown sections / modules
  for (let i = 0; i < lines.length; i++) {
    const trimmed = lines[i].trim();
    if (/^#{1,4}\s+\S+/.test(trimmed)) {
      let j = i + 1;
      while (j < lines.length && lines[j].trim() === '') {
        j++;
      }
      if (j >= lines.length || /^#{1,4}\s+\S+/.test(lines[j].trim())) {
        issues.push({
          id: randomUUID(),
          severity: 'warning',
          rule_id: 'EMPTY_MODULE',
          title: '疑似空白模块',
          message: `标题 "${trimmed}" 下方未检测到正文内容。`,
          line: i + 1,
        });
      }
    }
  }

  // 5. Heuristic: Duplicate non-trivial lines/paragraphs
  const seenLines = new Map<string, number>();
  lines.forEach((lineText, idx) => {
    const normalized = lineText.trim();
    if (normalized.length >= 28 && !normalized.startsWith('#') && !normalized.startsWith('```')) {
      const prevLine = seenLines.get(normalized);
      if (prevLine !== undefined) {
        issues.push({
          id: randomUUID(),
          severity: 'warning',
          rule_id: 'DUPLICATE_CONTENT',
          title: '检测到重复内容',
          message: `第 ${idx + 1} 行与第 ${prevLine} 行内容完全相同，可检查是否冗余。`,
          line: idx + 1,
        });
      } else {
        seenLines.set(normalized, idx + 1);
      }
    }
  });

  // 6-8. Heuristic engineering checks (only when content looks like a task/dev/agent prompt)
  const isEngineeringPrompt =
    /(开发|代码|审计|BUG|测试|子代理|任务|项目|重构|脚本)/i.test(content + ' ' + categoryName) &&
    content.trim().length >= 60;

  if (isEngineeringPrompt) {
    if (!/(安全|边界|禁止|不得|限制|权限|沙箱|scope|boundary)/i.test(content)) {
      issues.push({
        id: randomUUID(),
        severity: 'warning',
        rule_id: 'MISSING_SECURITY_BOUNDARY',
        title: '建议补充安全边界',
        message: '启发式规则：当前工程类提示词未检测到明确的安全边界或禁止事项描述（如“不得”“禁止”“权限边界”）。',
        line: null,
      });
    }
    if (!/(验收|标准|测试|通过条件|acceptance|criteria)/i.test(content)) {
      issues.push({
        id: randomUUID(),
        severity: 'warning',
        rule_id: 'MISSING_ACCEPTANCE',
        title: '建议补充验收要求',
        message: '启发式规则：未检测到验收标准或测试通过条件说明。',
        line: null,
      });
    }
    if (!/(交付|输出|产物|报告|文档|deliverable|output)/i.test(content)) {
      issues.push({
        id: randomUUID(),
        severity: 'warning',
        rule_id: 'MISSING_DELIVERABLES',
        title: '建议补充交付物说明',
        message: '启发式规则：未检测到明确的交付物或输出产物要求。',
        line: null,
      });
    }
  }

  return issues;
}
