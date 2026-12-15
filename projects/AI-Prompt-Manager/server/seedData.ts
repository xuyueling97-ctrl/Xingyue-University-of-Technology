import { randomUUID } from 'node:crypto';
import type { DatabaseSync } from 'node:sqlite';
import type { TemplateVariable } from '../shared/types.ts';

export const PRESET_CATEGORIES = [
  { id: 'cat-dev', name: '软件开发', description: '全栈开发、架构设计、功能实现任务书' },
  { id: 'cat-audit', name: '代码审计', description: '安全审计、性能排查、架构合规审查' },
  { id: 'cat-bugfix', name: 'BUG 修复', description: '缺陷定位、根因分析与回归测试' },
  { id: 'cat-test', name: '自动化测试', description: '单元测试、集成测试、E2E 与压测规范' },
  { id: 'cat-accept', name: '项目验收', description: '功能验收、交付核对与质量门禁' },
  { id: 'cat-doc', name: '技术文档', description: '架构文档、API 接口说明、README 与交付报告' },
  { id: 'cat-subagent', name: 'AI 子代理调度', description: '多子代理分工、并行开发与独立审阅调度' },
  { id: 'cat-resume', name: '任务续接', description: '中断恢复、上下文交接与断点续传指令' },
  { id: 'cat-creative', name: '创意写作', description: '文案策划、故事构思与长文创作' },
  { id: 'cat-script', name: '剧本创作', description: '影视、游戏剧情及分镜剧本编写' },
  { id: 'cat-script-review', name: '剧本审阅', description: '剧情逻辑、人物弧光与台词润色审阅' },
  { id: 'cat-image', name: '图像生成', description: '文生图、图生图提示词与风格控制' },
  { id: 'cat-3d', name: '3D 建模', description: '3D 资产生成、拓扑规范与材质贴图要求' },
  { id: 'cat-learn', name: '学习辅助', description: '知识拆解、源码导读与概念对比学习' },
  { id: 'cat-general', name: '通用任务', description: '日常办公、分析总结与通用协作提示词' },
];

export const PRESET_MODELS: Array<{
  id: string;
  name: string;
  kind: 'model' | 'client';
  characteristics: string;
  suitable_tasks: string;
  prompt_tips: string;
}> = [
  { id: 'm-chatgpt', name: 'ChatGPT', kind: 'model', characteristics: '通用对话与结构化指令遵循能力均衡', suitable_tasks: '方案设计、日常编码、文档撰写', prompt_tips: '明确角色、输出格式与约束条件' },
  { id: 'm-claude', name: 'Claude', kind: 'model', characteristics: '长上下文理解与代码重构、审阅表现细腻', suitable_tasks: '代码审计、长文档分析、复杂重构', prompt_tips: '适合使用 XML/Markdown 分段结构' },
  { id: 'm-gemini', name: 'Gemini', kind: 'model', characteristics: '多模态与超长上下文处理能力突出', suitable_tasks: '全仓库调研、多文件分析、长任务执行', prompt_tips: '清晰列出文件路径、验收标准与安全边界' },
  { id: 'm-deepseek', name: 'DeepSeek', kind: 'model', characteristics: '逻辑推理与中文技术语境理解深入', suitable_tasks: '算法实现、根因排查、中文开发任务书', prompt_tips: '减少冗余客套，直接给出输入输出与约束' },
  { id: 'm-glm', name: 'GLM', kind: 'model', characteristics: '中文理解与工具调用生态适配良好', suitable_tasks: '中文业务开发、文档整理', prompt_tips: '分步骤列出交付物清单' },
  { id: 'm-kimi', name: 'Kimi', kind: 'model', characteristics: '长文本摘要与中文资料梳理稳定', suitable_tasks: '长篇文档总结、剧本审阅、需求梳理', prompt_tips: '明确要求按章节逐条核对，避免遗漏' },
  { id: 'm-qwen', name: 'Qwen', kind: 'model', characteristics: '开源生态丰富，代码与中文能力兼顾', suitable_tasks: '本地化部署辅助、脚本生成、单元测试', prompt_tips: '指定目标语言版本与边界条件' },
  { id: 'm-grok', name: 'Grok', kind: 'model', characteristics: '响应直接，适合快速头脑风暴与技术讨论', suitable_tasks: '创意发散、快速方案对比', prompt_tips: '明确要求提供可执行结论与反例' },
  { id: 'c-codex', name: 'Codex', kind: 'client', characteristics: '终端/IDE 编程代理，擅长仓库级读写与命令执行', suitable_tasks: '自动化开发、测试修复、多文件重构', prompt_tips: '提供精确目录、测试命令与禁止修改范围' },
  { id: 'c-opencode', name: 'OpenCode', kind: 'client', characteristics: '开源终端编程客户端，支持多模型切换', suitable_tasks: '本地代码开发、脚本自动化', prompt_tips: '明确工作目录与验证命令' },
  { id: 'c-zcode', name: 'Zcode', kind: 'client', characteristics: '工程化编程客户端', suitable_tasks: '项目开发与代码检查', prompt_tips: '分阶段拆解任务，每阶段附验收条件' },
  { id: 'c-antigravity', name: 'Google Antigravity', kind: 'client', characteristics: '支持子代理调度、浏览器验证与长程自主开发', suitable_tasks: '全栈项目开发、并行审计、端到端验收', prompt_tips: '明确子代理分工、安全边界与真实测试要求' },
  { id: 'c-tuanjie', name: 'Tuanjie Cowork', kind: 'client', characteristics: '面向协同与游戏/工程开发的智能工作台', suitable_tasks: '项目协作、游戏开发与测试联动', prompt_tips: '注明引擎版本、场景路径与交付规范' },
  { id: 'c-workbuddy', name: 'WorkBuddy', kind: 'client', characteristics: '桌面办公与研发辅助客户端', suitable_tasks: '日常研发管理、文档汇总与任务跟进', prompt_tips: '指定输出模板与关键检查项' },
];

export const PRESET_MODULES = [
  {
    id: 'mod-bg',
    name: '项目背景说明',
    module_type: '项目背景',
    description: '交代业务背景、当前系统状态与开发目的',
    content: '## 项目背景\n\n当前项目为 {{project_name}}（路径：`{{project_path}}`），目标是在现有基础上实现稳定、可维护的本地化能力升级。',
  },
  {
    id: 'mod-role',
    name: '资深工程师角色设定',
    module_type: '角色设定',
    description: '明确 AI 扮演的工程角色与工作态度',
    content: '## 角色设定\n\n你是一名经验丰富的全栈工程师与系统架构师，注重代码质量、数据安全与真实可验证的工程交付。',
  },
  {
    id: 'mod-goal',
    name: '核心任务目标',
    module_type: '任务目标',
    description: '清晰定义本次任务要达成的核心结果',
    content: '## 任务目标\n\n{{task_goal}}\n\n请确保所有核心功能在本地环境下可完整运行并通过验证。',
  },
  {
    id: 'mod-req',
    name: '功能需求清单',
    module_type: '功能需求',
    description: '结构化列出功能点与交互要求',
    content: '## 功能需求\n\n1. 核心业务流程完整闭环，无占位符或空按钮。\n2. 提供清晰的错误提示、空状态与加载反馈。\n3. 保持模块间低耦合，数据结构清晰。',
  },
  {
    id: 'mod-tech',
    name: '技术栈与架构约束',
    module_type: '技术约束',
    description: '限定技术选型、依赖原则与兼容要求',
    content: '## 技术约束\n\n- 目标技术栈：{{tech_stack}}\n- 优先使用稳定、无额外全局依赖的本地化方案。\n- 保留清晰的类型定义与接口文档。',
  },
  {
    id: 'mod-safety',
    name: '安全与操作边界',
    module_type: '安全边界',
    description: '防止越权修改、密钥泄露与危险操作',
    content: '## 安全与操作边界\n\n- 不得修改当前项目目录之外的任何文件。\n- 不得读取或上传敏感凭证、API Key 或私有数据。\n- 不得执行破坏性命令，不得安装全局依赖或推送远程仓库。',
  },
  {
    id: 'mod-subagent',
    name: '子代理调度规则',
    module_type: '子代理调度规则',
    description: '定义主代理与子代理的职责边界与并行策略',
    content: '## 子代理调度规则\n\n- 独立模块调研、代码审计与专项测试可委派子代理并行执行。\n- 主代理负责任务拆解、上下文对齐、代码集成与最终验收。\n- 子代理需返回精确文件路径、行号与实测结果，禁止编造输出。',
  },
  {
    id: 'mod-test',
    name: '测试与回归要求',
    module_type: '测试要求',
    description: '规定单元测试、集成测试与边界用例标准',
    content: '## 测试要求\n\n- 所有测试必须在独立测试数据环境中运行，严禁污染正式数据。\n- 覆盖正常路径、异常输入、空状态与边界条件。\n- 如实报告测试执行结果，未执行的用例必须说明原因。',
  },
  {
    id: 'mod-accept',
    name: '项目验收标准',
    module_type: '验收标准',
    description: '明确任务完成的客观判定条件',
    content: '## 验收标准\n\n{{acceptance_criteria}}\n\n所有功能均须通过真实运行验证，禁止以静态检查替代运行测试。',
  },
  {
    id: 'mod-deliverable',
    name: '交付物清单',
    module_type: '交付物清单',
    description: '列出任务结束时必须提交的文件与报告',
    content: '## 交付物清单\n\n{{deliverables}}\n\n请附带启动方式说明与已知问题清单。',
  },
  {
    id: 'mod-error',
    name: '异常处理与容错规则',
    module_type: '异常处理规则',
    description: '规定遇到阻塞、报错或外部限制时的处理方式',
    content: '## 异常处理规则\n\n- 遇到环境阻塞或权限受限时，先记录完整错误信息与复现步骤。\n- 不得绕过安全校验或伪造成功状态。\n- 优先保障已完成代码与数据的安全落盘。',
  },
  {
    id: 'mod-resume',
    name: '任务中断与续接要求',
    module_type: '任务续接要求',
    description: '确保长任务中断后可快速恢复上下文',
    content: '## 任务续接要求\n\n- 若任务因额度或中断暂停，必须输出当前进度摘要、已修改文件清单及下一步待办指令。\n- 续接时优先检查现有文件与测试状态，避免重复覆盖已完成工作。',
  },
];

interface PresetTemplateDef {
  id: string;
  title: string;
  category_id: string;
  summary: string;
  tags: string[];
  variables: TemplateVariable[];
  content: string;
}

const COMMON_DEV_VARS: TemplateVariable[] = [
  { name: 'project_name', label: '项目名称', type: 'text', required: true, default_value: '', description: '目标软件或项目名称' },
  { name: 'project_path', label: '项目路径', type: 'text', required: true, default_value: '', description: '本地工作区绝对路径' },
  { name: 'version', label: '开发版本', type: 'text', required: false, default_value: 'V0.1.0', description: '当前迭代版本号' },
  { name: 'tech_stack', label: '技术栈', type: 'text', required: false, default_value: 'TypeScript + React + Node.js', description: '主要开发语言与框架' },
  { name: 'task_goal', label: '任务目标', type: 'textarea', required: true, default_value: '', description: '核心开发或改造目标' },
  { name: 'acceptance_criteria', label: '验收标准', type: 'textarea', required: false, default_value: '核心功能可完整运行，单元测试与类型检查全部通过。', description: '客观验收条件' },
];

export const PRESET_TEMPLATES: PresetTemplateDef[] = [
  {
    id: 'tpl-software-dev',
    title: '软件项目开发任务书',
    category_id: 'cat-dev',
    summary: '用于向 AI 下发完整的本地软件项目开发任务，包含背景、需求、边界与验收标准。',
    tags: ['开发任务书', '全栈', '工程规范'],
    variables: COMMON_DEV_VARS,
    content: `# {{project_name}} 开发任务书（{{version}}）

## 一、项目信息
- 项目名称：{{project_name}}
- 工作目录：\`{{project_path}}\`
- 目标版本：{{version}}
- 建议技术栈：{{tech_stack}}

## 二、核心任务目标
{{task_goal}}

## 三、工程与安全边界
1. 严格在 \`{{project_path}}\` 目录内开展开发与测试，不得修改外部项目文件。
2. 不得硬编码任何敏感密钥或自动上传本地数据。
3. 不得安装全局依赖，所有依赖控制在项目本地。

## 四、验收标准
{{acceptance_criteria}}

## 五、交付物要求
1. 完整可运行的源代码与本地启动方式。
2. README 使用说明与架构设计文档。
3. 真实执行的测试报告与已知问题清单。`,
  },
  {
    id: 'tpl-game-dev',
    title: '游戏开发任务书',
    category_id: 'cat-dev',
    summary: '面向小型/独立游戏项目的开发任务书，涵盖玩法循环、资源规范与可玩性验收。',
    tags: ['游戏开发', '玩法循环', '任务书'],
    variables: [
      { name: 'project_name', label: '游戏名称', type: 'text', required: true, default_value: '' },
      { name: 'engine', label: '引擎/框架', type: 'select', required: true, default_value: 'Web Canvas / Phaser', options: ['Web Canvas / Phaser', 'Unity / Tuanjie', 'Godot 4', 'Cocos Creator'] },
      { name: 'genre', label: '游戏类型', type: 'text', required: true, default_value: '轻量休闲益智' },
      { name: 'core_loop', label: '核心玩法循环', type: 'textarea', required: true, default_value: '' },
      { name: 'target_platform', label: '目标平台', type: 'text', required: false, default_value: 'Windows 11 / 桌面浏览器' },
    ],
    content: `# 《{{project_name}}》游戏开发任务书

## 一、基础设定
- 游戏名称：{{project_name}}
- 开发引擎：{{engine}}
- 游戏类型：{{genre}}
- 目标平台：{{target_platform}}

## 二、核心玩法循环
{{core_loop}}

## 三、体验与技术要求
1. 必须包含完整的“开始界面 -> 核心游玩 -> 胜负/结算 -> 重新开始”闭环。
2. 帧率稳定，输入响应及时，无阻塞主线程的死循环或内存泄漏。
3. 所有音效/美术占位资源须明确标注，不得使用侵权资源。

## 四、测试与验收
1. 验证键盘/鼠标操作流畅度及不同窗口分辨率适配。
2. 验证异常退出或重开后状态重置是否干净。`,
  },
  {
    id: 'tpl-code-audit',
    title: '全面代码审计',
    category_id: 'cat-audit',
    summary: '针对现有代码库进行安全性、可靠性、性能与可维护性的只读或修复前审计。',
    tags: ['代码审计', '安全检查', '质量评估'],
    variables: [
      { name: 'project_name', label: '项目名称', type: 'text', required: true, default_value: '' },
      { name: 'project_path', label: '项目路径', type: 'text', required: true, default_value: '' },
      { name: 'audit_scope', label: '审计范围', type: 'textarea', required: true, default_value: '全部核心源码、数据库访问层与 API 路由' },
      { name: 'allow_edit', label: '是否允许直接修改代码', type: 'boolean', required: false, default_value: 'false' },
    ],
    content: `# {{project_name}} 全面代码审计指令

## 一、审计目标
对项目 \`{{project_path}}\` 进行深度代码审计，覆盖范围：{{audit_scope}}。
允许直接修改代码：{{allow_edit}}（若为“否”，则仅输出审计报告，不得改动任何源码）。

## 二、重点检查维度
1. **安全漏洞**：SQL 注入、XSS、路径穿越、命令注入、未校验输入、敏感信息硬编码。
2. **数据一致性**：并发写入、事务边界、异常中断恢复、数据覆盖风险。
3. **逻辑与边界**：空值处理、数组越界、异步竞争、错误处理缺失。
4. **性能瓶颈**：N+1 查询、大列表渲染阻塞、内存泄漏。

## 三、输出格式要求
按严重程度（Critical / High / Medium / Low）分级列出问题，每条必须包含：
- 精确文件路径与行号
- 问题描述与触发路径
- 复现或验证依据
- 具体修复建议`,
  },
  {
    id: 'tpl-bugfix',
    title: 'BUG 修复与回归测试',
    category_id: 'cat-bugfix',
    summary: '标准化的缺陷定位、最小化修复与回归验证提示词。',
    tags: ['BUG修复', '根因分析', '回归测试'],
    variables: [
      { name: 'project_path', label: '项目路径', type: 'text', required: true, default_value: '' },
      { name: 'bug_desc', label: '缺陷现象描述', type: 'textarea', required: true, default_value: '' },
      { name: 'repro_steps', label: '复现步骤', type: 'textarea', required: true, default_value: '' },
      { name: 'expected_behavior', label: '期望行为', type: 'textarea', required: true, default_value: '' },
    ],
    content: `# BUG 修复与回归测试任务

## 一、问题现场
- 项目路径：\`{{project_path}}\`
- 缺陷现象：{{bug_desc}}

## 二、复现步骤
{{repro_steps}}

## 三、期望行为
{{expected_behavior}}

## 四、执行要求
1. 先定位根因，禁止仅在表层加 try-catch 掩盖异常。
2. 保持改动范围最小化，不破坏无关模块与已有注释。
3. 编写或更新对应的回归测试用例，并在修复后运行完整相关测试套件。
4. 报告根因、修改文件清单及实测结果。`,
  },
  {
    id: 'tpl-acceptance',
    title: '软件功能验收',
    category_id: 'cat-accept',
    summary: '用于项目交付前的端到端功能核查与客观验收报告生成。',
    tags: ['项目验收', 'QA', '交付检查'],
    variables: [
      { name: 'project_name', label: '项目名称', type: 'text', required: true, default_value: '' },
      { name: 'version', label: '验收版本', type: 'text', required: true, default_value: 'V0.1.0' },
      { name: 'checklist', label: '核心验收清单', type: 'textarea', required: true, default_value: '' },
    ],
    content: `# {{project_name}}（{{version}}）功能验收指令

## 一、验收原则
- 必须基于真实运行结果与实测输出进行判定，严禁凭代码猜测或跳过失败项。
- 发现未实现、空按钮或运行报错项，必须如实记录为未通过或部分通过。

## 二、验收清单
{{checklist}}

## 三、验收输出
请逐项给出：验收状态（通过 / 未通过 / 阻塞）、实测证据（命令输出或界面表现）、遗留问题及上线建议。`,
  },
  {
    id: 'tpl-subagent-parallel',
    title: '多子代理并行开发',
    category_id: 'cat-subagent',
    summary: '协调多个子代理同时处理互不冲突的模块调研、实现或独立测试。',
    tags: ['子代理', '并行开发', '任务编排'],
    variables: [
      { name: 'project_path', label: '项目路径', type: 'text', required: true, default_value: '' },
      { name: 'overall_goal', label: '总体目标', type: 'textarea', required: true, default_value: '' },
      { name: 'work_streams', label: '并行子任务划分', type: 'textarea', required: true, default_value: '1. 子代理 A：后端引擎与测试\n2. 子代理 B：前端页面与交互\n3. 子代理 C：独立代码审计' },
    ],
    content: `# 多子代理并行开发调度指令

## 一、总控目标
工作目录：\`{{project_path}}\`
总体目标：{{overall_goal}}

## 二、任务划分与隔离原则
{{work_streams}}

## 三、调度约束
1. 明确每个子代理的文件所有权，避免同时修改同一文件导致冲突。
2. 子代理完成任务后，主代理必须亲自核对接口契约、运行集成测试并完成最终验收。
3. 禁止将子代理未核实的结论直接作为最终交付结论。`,
  },
  {
    id: 'tpl-long-autonomous',
    title: '长时间自主开发任务',
    category_id: 'cat-dev',
    summary: '适合复杂长程开发任务，内置阶段推进、持久化进度与容错规范。',
    tags: ['长程任务', '自主开发', '阶段推进'],
    variables: [
      { name: 'project_name', label: '项目名称', type: 'text', required: true, default_value: '' },
      { name: 'milestones', label: '阶段里程碑', type: 'textarea', required: true, default_value: '' },
      { name: 'deadline', label: '目标完成节点', type: 'date', required: false, default_value: '' },
    ],
    content: `# {{project_name}} 长时间自主开发指令

## 一、阶段里程碑（目标日期：{{deadline}}）
{{milestones}}

## 二、长程执行准则
1. 按阶段顺序推进，每完成一个阶段即执行构建与测试验证，不堆积错误到最后。
2. 及时更新项目内的开发进度记录文档，确保随时可中断、可续接。
3. 如遇外部环境或额度限制，优先保证核心主链路可运行并完整提交阶段产物。`,
  },
  {
    id: 'tpl-resume',
    title: '任务中断与续接',
    category_id: 'cat-resume',
    summary: '用于上下文切换或意外中断后，让 AI 快速接手并继续未完成的工程任务。',
    tags: ['任务续接', '断点恢复', '上下文交接'],
    variables: [
      { name: 'project_path', label: '项目路径', type: 'text', required: true, default_value: '' },
      { name: 'completed_summary', label: '已完成内容摘要', type: 'textarea', required: true, default_value: '' },
      { name: 'remaining_tasks', label: '待续接任务', type: 'textarea', required: true, default_value: '' },
      { name: 'known_blockers', label: '已知问题/阻塞点', type: 'textarea', required: false, default_value: '无' },
    ],
    content: `# 任务中断续接指令

## 一、工作区与现状
- 项目路径：\`{{project_path}}\`
- 已完成部分：
{{completed_summary}}

## 二、待续接任务
{{remaining_tasks}}

## 三、已知阻塞或注意事项
{{known_blockers}}

## 四、续接要求
1. 先检查当前文件状态与已有测试结果，不要推翻重做已完成且正常工作的部分。
2. 直接从第一个未完成项继续推进，完成后运行全量回归测试。`,
  },
  {
    id: 'tpl-readonly-survey',
    title: '项目只读调查',
    category_id: 'cat-audit',
    summary: '严格只读模式下的仓库结构、依赖关系与技术债务调查指令。',
    tags: ['只读调查', '架构摸底', '无修改'],
    variables: [
      { name: 'project_path', label: '目标项目路径', type: 'text', required: true, default_value: '' },
      { name: 'survey_questions', label: '重点调研问题', type: 'textarea', required: true, default_value: '梳理技术栈、目录结构、核心数据流与潜在风险点。' },
    ],
    content: `# 项目只读调查指令

## 一、严格只读约束
本次任务仅允许读取和检索 \`{{project_path}}\` 中的文件，**严禁创建、修改、删除任何项目文件或运行写入型命令**。

## 二、调研问题
{{survey_questions}}

## 三、输出要求
所有结论必须附带具体文件路径与符号名称作为依据，禁止凭空推测未读取文件的内容。`,
  },
  {
    id: 'tpl-github-release',
    title: 'GitHub 发布准备',
    category_id: 'cat-doc',
    summary: '检查开源发布前的文档完整性、敏感信息脱敏、版本号与 Release Notes 草拟。',
    tags: ['发布准备', '开源检查', 'Release'],
    variables: [
      { name: 'project_name', label: '项目名称', type: 'text', required: true, default_value: '' },
      { name: 'release_version', label: '发布版本号', type: 'text', required: true, default_value: 'v0.1.0' },
      { name: 'highlights', label: '核心更新亮点', type: 'textarea', required: true, default_value: '' },
    ],
    content: `# {{project_name}} {{release_version}} 发布准备检查

## 一、更新亮点
{{highlights}}

## 二、发布前必查项
1. 扫描仓库内是否存在本地绝对路径、测试私钥、Token 或未脱敏配置。
2. 核对 \`README.md\`、\`LICENSE\`、\`.gitignore\` 及版本号一致性。
3. 确认构建命令与测试命令在干净环境下可通过。
4. **操作边界**：仅生成本地 Release Notes 与检查清单，不得擅自执行 \`git push\` 或创建远程仓库。`,
  },
  {
    id: 'tpl-multi-model-review',
    title: '多模型独立审阅',
    category_id: 'cat-subagent',
    summary: '设计用于让不同 AI 模型从各自视角独立审阅同一方案或代码，汇总分歧与共识。',
    tags: ['多模型审阅', '交叉验证', '方案评审'],
    variables: [
      { name: 'review_target', label: '待审阅对象（文档/代码路径）', type: 'text', required: true, default_value: '' },
      { name: 'focus_areas', label: '重点关注维度', type: 'textarea', required: true, default_value: '架构合理性、边界漏洞、长期维护成本' },
    ],
    content: `# 多模型独立审阅模板

## 一、审阅对象
\`{{review_target}}\`

## 二、审阅维度
{{focus_areas}}

## 三、独立审阅要求
1. 不迎合既有方案，必须主动寻找反例、隐含假设与潜在失败模式。
2. 明确区分“确定性缺陷”与“主观优化建议”。
3. 最终输出：核心风险 Top 5、可保留的设计亮点、具体修改建议。`,
  },
  {
    id: 'tpl-script-writing',
    title: '剧本创作与修订',
    category_id: 'cat-script',
    summary: '用于影视、短剧或游戏剧情的分场剧本创作与节奏修订。',
    tags: ['剧本创作', '剧情设计', '台词'],
    variables: [
      { name: 'title', label: '剧本/章节标题', type: 'text', required: true, default_value: '' },
      { name: 'characters', label: '主要角色与设定', type: 'textarea', required: true, default_value: '' },
      { name: 'plot_outline', label: '本场剧情梗概与冲突', type: 'textarea', required: true, default_value: '' },
      { name: 'tone', label: '基调风格', type: 'text', required: false, default_value: '紧凑写实、悬疑张力' },
    ],
    content: `# 《{{title}}》剧本创作与修订

## 一、角色设定
{{characters}}

## 二、剧情梗概与核心冲突
{{plot_outline}}

## 三、基调与格式要求
- 整体基调：{{tone}}
- 采用标准分场格式（场号 / 场景 / 时间 / 人物 / 动作描写 / 对白）。
- 对白需符合人物性格，避免大段说教式独白，突出动作与潜台词。`,
  },
  {
    id: 'tpl-image-gen',
    title: '图像生成需求',
    category_id: 'cat-image',
    summary: '结构化编写文生图/视觉概念设计提示词，明确主体、构图、光影与负面约束。',
    tags: ['图像生成', '视觉设计', 'Prompt'],
    variables: [
      { name: 'subject', label: '画面主体', type: 'textarea', required: true, default_value: '' },
      { name: 'style', label: '艺术风格', type: 'text', required: true, default_value: '赛博朋克写实插画 / 电影级光影' },
      { name: 'aspect_ratio', label: '画幅比例', type: 'select', required: false, default_value: '16:9', options: ['16:9', '9:16', '1:1', '4:3', '21:9'] },
      { name: 'negative_prompt', label: '负面排除项', type: 'text', required: false, default_value: '低分辨率、畸形手部、杂乱水印、模糊文字' },
    ],
    content: `# 图像生成需求描述

## 一、核心画面描述
- **主体与动作**：{{subject}}
- **艺术风格**：{{style}}
- **画幅比例**：{{aspect_ratio}}

## 二、构图与光影细节
- 景别与机位：清晰的主视觉焦点，层次分明的前中后景。
- 光照与色彩：主光源方向明确，冷暖对比自然。

## 三、负面排除约束
避免出现：{{negative_prompt}}`,
  },
  {
    id: 'tpl-3d-modeling',
    title: '3D 建模任务',
    category_id: 'cat-3d',
    summary: '规范 3D 资产建模的拓扑、面数预算、UV 与 PBR 贴图交付标准。',
    tags: ['3D建模', 'PBR', '资产规范'],
    variables: [
      { name: 'asset_name', label: '资产名称', type: 'text', required: true, default_value: '' },
      { name: 'poly_budget', label: '面数预算（Tris）', type: 'number', required: false, default_value: '15000' },
      { name: 'texture_res', label: '贴图分辨率', type: 'select', required: false, default_value: '2048x2048', options: ['1024x1024', '2048x2048', '4096x4096'] },
      { name: 'detail_spec', label: '结构与材质说明', type: 'textarea', required: true, default_value: '' },
    ],
    content: `# 3D 资产建模任务书：{{asset_name}}

## 一、技术规格
- 资产名称：{{asset_name}}
- 三角面预算上限：{{poly_budget}} Tris
- 贴图规格：{{texture_res}}（PBR 金属度/粗糙度工作流）

## 二、造型与材质要求
{{detail_spec}}

## 三、交付标准
1. 模型轴心归零（底面居中对齐世界原点），比例单位统一为米（m）。
2. 四边面为主，无非流形几何体、重面或法线翻转。
3. UV 展开合理，无严重拉伸，贴图命名规范（BaseColor / Normal / ORM）。`,
  },
  {
    id: 'tpl-final-delivery',
    title: '项目最终交付报告',
    category_id: 'cat-doc',
    summary: '用于项目收尾阶段生成结构化、可审计的最终交付与验收总结报告。',
    tags: ['交付报告', '项目总结', 'V0.1.0'],
    variables: [
      { name: 'project_name', label: '项目名称', type: 'text', required: true, default_value: '' },
      { name: 'version', label: '交付版本', type: 'text', required: true, default_value: 'V0.1.0' },
      { name: 'completed_features', label: '已完成功能概览', type: 'textarea', required: true, default_value: '' },
      { name: 'test_summary', label: '测试与审计结论', type: 'textarea', required: true, default_value: '' },
    ],
    content: `# {{project_name}}（{{version}}）最终交付报告

## 一、交付概览
- 项目名称：{{project_name}}
- 交付版本：{{version}}

## 二、已完成核心功能
{{completed_features}}

## 三、质量验证与审计结论
{{test_summary}}

## 四、已知问题与后续规划
1. 如实列出当前版本的已知局限性与非阻塞问题。
2. 给出下一版本的演进路线图建议。`,
  },
];

export function seedDatabaseIfNeeded(db: DatabaseSync): void {
  const alreadySeeded = db
    .prepare("SELECT value FROM app_settings WHERE key = 'presets_seeded_v1'")
    .get() as { value?: string } | undefined;

  if (alreadySeeded?.value === '1') {
    return;
  }

  const now = new Date().toISOString();

  db.exec('BEGIN TRANSACTION');
  try {
    const insertCat = db.prepare(`
      INSERT OR IGNORE INTO categories (id, name, parent_id, is_preset, sort_order, description)
      VALUES (?, ?, NULL, 1, ?, ?)
    `);
    PRESET_CATEGORIES.forEach((cat, idx) => {
      insertCat.run(cat.id, cat.name, idx + 1, cat.description);
    });

    const insertModel = db.prepare(`
      INSERT OR IGNORE INTO ai_models (id, name, kind, characteristics, suitable_tasks, prompt_tips, actual_performance, is_preset, created_at, updated_at)
      VALUES (?, ?, ?, ?, ?, ?, '', 1, ?, ?)
    `);
    for (const m of PRESET_MODELS) {
      insertModel.run(m.id, m.name, m.kind, m.characteristics, m.suitable_tasks, m.prompt_tips, now, now);
    }

    const insertMod = db.prepare(`
      INSERT OR IGNORE INTO prompt_modules (id, name, module_type, content, description, is_preset, sort_order, created_at, updated_at)
      VALUES (?, ?, ?, ?, ?, 1, ?, ?, ?)
    `);
    PRESET_MODULES.forEach((mod, idx) => {
      insertMod.run(mod.id, mod.name, mod.module_type, mod.content, mod.description, idx + 1, now, now);
    });

    const insertTpl = db.prepare(`
      INSERT OR IGNORE INTO prompts (
        id, kind, is_preset, title, content, summary, category_id, subcategory_id,
        tags_json, target_models_json, target_clients_json, current_version,
        version_status, is_stable, is_favorite, is_archived, needs_improvement,
        usage_count, last_used_at, manual_rating, effectiveness_note, known_limitations,
        related_project, notes, variables_json, deleted_at, created_at, updated_at
      ) VALUES (
        ?, 'template', 1, ?, ?, ?, ?, NULL,
        ?, '[]', '[]', 'v1.0.0',
        'published', 1, 0, 0, 0,
        0, NULL, NULL, '', '',
        '', '系统预置原创示例模板', ?, NULL, ?, ?
      )
    `);
    const insertVer = db.prepare(`
      INSERT OR IGNORE INTO prompt_versions (
        id, prompt_id, version_number, title, content, variables_json, changelog, status, is_stable, created_at
      ) VALUES (?, ?, 'v1.0.0', ?, ?, ?, '初始预置模板版本', 'published', 1, ?)
    `);

    for (const tpl of PRESET_TEMPLATES) {
      const varsJson = JSON.stringify(tpl.variables);
      insertTpl.run(
        tpl.id,
        tpl.title,
        tpl.content,
        tpl.summary,
        tpl.category_id,
        JSON.stringify(tpl.tags),
        varsJson,
        now,
        now
      );
      insertVer.run(randomUUID(), tpl.id, tpl.title, tpl.content, varsJson, now);
    }

    db.prepare("INSERT OR REPLACE INTO app_settings (key, value) VALUES ('presets_seeded_v1', '1')").run();
    db.exec('COMMIT');
  } catch (err) {
    db.exec('ROLLBACK');
    throw err;
  }
}
