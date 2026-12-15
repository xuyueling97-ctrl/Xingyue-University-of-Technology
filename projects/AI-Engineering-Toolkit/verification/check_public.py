"""Static checks for the public selection only. Not historical 公开版 acceptance."""
import argparse
import os
import re
import sys

# 让 Windows 控制台正常输出 UTF-8 中文；旧版本 Python 无 reconfigure 方法时忽略。
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# ---------------------------------------------------------------------------
# 检查项常量（公开目录适配，非历史全量验收）
# ---------------------------------------------------------------------------

# C1: 公开目录
REQUIRED_DIRS = [
    "skills",
    "modules",
    "templates",
    "verification",
    "case-studies",
    "docs",
]

# C2 / C3: 七个固定 slug 的 Skill
SKILL_SLUGS = [
    "software-acceptance",
    "local-app-lifecycle",
    "safe-data-management",
    "external-tool-discovery",
    "project-handoff",
    "multi-agent-development",
    "release-readiness",
]

# C4: 必需文档（相对项目根的路径，统一使用 / 分隔）
REQUIRED_DOCS = ['README.md', 'README_EN.md', 'docs/skill-authoring-spec.md', 'docs/decisions.md', 'docs/limitations.md', 'modules/README.md', 'case-studies/INDEX.md', 'skills/skill-index.json', 'verification/examples.py', 'LICENSE', 'LICENSE-CC-BY-4.0', 'modules/audit.py', 'modules/budget.py', 'modules/call_guard.py', 'modules/environment.py', 'modules/lifecycle.py', 'modules/preflight.py', 'modules/__init__.py', 'modules/__main__.py']

# C5: 必需模板（V0.1 三份，保持不变）
REQUIRED_TEMPLATES = [
    "templates/skill-template/SKILL.md",
    "templates/acceptance-report-template.md",
    "templates/handoff-note-template.md",
]

# C9: V0.2 新增必需模板（六份；与 docs/acceptance-spec.md §4 同步）
REQUIRED_TEMPLATES_V2 = [
    "templates/checkpoint-template.md",
    "templates/phase-report-template.md",
    "templates/multi-agent-assignment-template.md",
    "templates/subagent-delivery-template.md",
    "templates/audit-report-template.md",
    "templates/release-checklist-template.md",
]

# C7: 工程原则总数（V0.2 起为 P1~P14）
PRINCIPLE_TOTAL = 14

# C10: 每个 SKILL.md 参考资料中必须列出且可解析的标准相对引用
# 注意：从 skills/<slug>/SKILL.md 出发，docs/ 与 case-studies/ 均在项目根下，
# 需要两级向上（../../），一级向上（../）只能到达 skills/ 本身。
STANDARD_SKILL_REFS = [
    "../../../Engineering-Task-Templates/docs/engineering-principles.md",
    "../../modules/README.md",
    "../../../Engineering-Task-Templates/docs/acceptance-spec.md",
    "../../case-studies/INDEX.md",
]

# C13: 验收标准章节下必须逐字出现的四个三级标题（V0.2.1，审计 AU-02 F-03 防回归）
# 与 docs/skill-authoring-spec.md §3.3 的四级结构一致。
REQUIRED_ACCEPTANCE_SUBSECTIONS = [
    "### L-A 自动化测试通过",
    "### L-B 真实入口验证通过",
    "### L-C 人工验收通过",
    "### L-D 正式发布就绪",
]

# C11: Skill 草案批次独立于工具箱版本。
# 与 docs/skill-authoring-spec.md §2 / §3.1 保持一致，三处（规范/checker/Skill）同步。
SKILL_VERSION = "0.2.1"
SKILL_BANNER = "状态：草案（Skill V0.2.1），未经验收，不得用于生产"

# C12: 模板版本行前缀（DEC-13：模板本体统一增加版本字段）
TEMPLATE_VERSION_PREFIX = "> 模板版本："
TEMPLATE_VERSION = "0.2.1"

# C3: 六个必备章节标题（必须逐字、整行出现；行首尾空白忽略）
REQUIRED_SECTIONS = [
    "## 适用范围",
    "## 触发条件",
    "## 执行流程",
    "## 安全边界",
    "## 验收标准",
    "## 参考资料",
]

# 状态前缀
OK = "OK"
FAIL = "FAIL"
WARN = "WARN"


class CheckItem(object):
    """单条检查结果：status（OK/FAIL/WARN）+ code（检查项编号）+ message（具体说明）。"""

    def __init__(self, status, code, message):
        self.status = status
        self.code = code
        self.message = message

    def __repr__(self):
        return "CheckItem(status=%r, code=%r, message=%r)" % (self.status, self.code, self.message)


def parse_frontmatter(text):
    """解析 Markdown 开头的 YAML frontmatter（仅支持简单的“键: 值”行）。

    规则刻意保持简单，避免引入 YAML 解析带来的误报：
    * 文本（去除 BOM 与首部空白后）必须以单独一行 “---” 开头；
    * 之后再次出现单独一行 “---” 视为 frontmatter 闭合；
    * 区域内每行按第一个 “:” 切分为 key / value，
      value 去除首尾空白与成对引号；无 “:” 的行忽略。
    无合法 frontmatter 时返回 None（不抛异常）。
    """
    if not text:
        return None
    stripped = text.lstrip("\ufeff \t\r\n")
    lines = stripped.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    data = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return data  # frontmatter 正常闭合
        if ":" in line:
            key, value = line.split(":", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key:
                data[key] = value
    return None  # 未找到闭合 “---”，视为非法 frontmatter


def _read_text(path):
    """以 UTF-8 读取文本文件（errors=replace 容忍坏字节）；失败返回 None。"""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return None


def check_skill_md(skill_dir, slug):
    """检查单个 skills/<slug>/SKILL.md 的内容（检查项 C3，共 4 条结果）。

    返回 (items, draft_ok):
    * items:    该文件的 C3 检查结果列表（frontmatter / name / status / 章节）；
    * draft_ok: 是否满足草案纪律（文件可读、frontmatter 合法且 status == draft）。
    """
    items = []
    path = os.path.join(skill_dir, "SKILL.md")
    text = _read_text(path)
    if text is None:
        items.append(CheckItem(FAIL, "C3", "skills/%s/SKILL.md 存在但无法读取" % slug))
        return items, False

    fm = parse_frontmatter(text)

    # C3-a: frontmatter 存在且合法
    if fm is None:
        items.append(CheckItem(
            FAIL, "C3",
            "skills/%s/SKILL.md 缺少合法 YAML frontmatter"
            "（应以单独一行 --- 开头并以 --- 闭合）" % slug))
        # frontmatter 缺失时 name 与 status 均无法校验，各记一条 FAIL 并说明原因（P5）
        items.append(CheckItem(
            FAIL, "C3",
            "skills/%s/SKILL.md 无法校验 frontmatter name 与目录名一致性"
            "（frontmatter 缺失）" % slug))
        items.append(CheckItem(
            FAIL, "C3",
            "skills/%s/SKILL.md 无法校验 status: draft（frontmatter 缺失）" % slug))
        draft_ok = False
    else:
        items.append(CheckItem(OK, "C3", "skills/%s/SKILL.md frontmatter 合法" % slug))
        # C3-b: frontmatter name 与目录名一致
        name = fm.get("name")
        if name is None:
            items.append(CheckItem(
                FAIL, "C3", "skills/%s/SKILL.md frontmatter 缺少 name 字段" % slug))
        elif name == slug:
            items.append(CheckItem(
                OK, "C3", "skills/%s/SKILL.md frontmatter name 与目录名一致" % slug))
        else:
            items.append(CheckItem(
                FAIL, "C3",
                "skills/%s/SKILL.md frontmatter name=%s 与目录名不一致（应为 %s）"
                % (slug, name, slug)))
        # C3-c: status 必须为 draft（草案纪律，P7）
        status = fm.get("status")
        if status is None:
            items.append(CheckItem(
                FAIL, "C3", "skills/%s/SKILL.md frontmatter 缺少 status 字段" % slug))
            draft_ok = False
        elif status == "draft":
            items.append(CheckItem(OK, "C3", "skills/%s/SKILL.md status: draft" % slug))
            draft_ok = True
        else:
            items.append(CheckItem(
                FAIL, "C3",
                "skills/%s/SKILL.md status=%s 应为 draft（草案纪律，P7）" % (slug, status)))
            draft_ok = False

    # C3-d: 六个必备章节标题逐字匹配（整行出现，忽略行首尾空白）
    body_lines = [line.strip() for line in text.splitlines()]
    missing = [heading for heading in REQUIRED_SECTIONS if heading not in body_lines]
    if missing:
        items.append(CheckItem(
            FAIL, "C3",
            "skills/%s/SKILL.md 缺少必备章节标题：%s" % (slug, "、".join(missing))))
    else:
        items.append(CheckItem(
            OK, "C3", "skills/%s/SKILL.md 六个必备章节标题齐全" % slug))

    return items, draft_ok


def check_principles(root):
    """C7: 检查 docs/engineering-principles.md 是否包含 P1~P14 全部原则章节。"""
    items = []
    path = os.path.join(root, "..", "Engineering-Task-Templates", "docs", "engineering-principles.md")
    text = _read_text(path)
    if text is None:
        items.append(CheckItem(
            FAIL, "C7",
            "缺少 docs/engineering-principles.md，无法检查原则完整性（P1~P%d）" % PRINCIPLE_TOTAL))
        return items
    found = set()
    for line in text.splitlines():
        m = re.match(r"^###\s+P(\d+)", line.strip())
        if m:
            found.add(int(m.group(1)))
    missing = ["P%d" % n for n in range(1, PRINCIPLE_TOTAL + 1) if n not in found]
    if missing:
        items.append(CheckItem(
            FAIL, "C7",
            "engineering-principles.md 缺少原则章节：%s" % "、".join(missing)))
    else:
        items.append(CheckItem(
            OK, "C7",
            "engineering-principles.md 包含 P1~P%d 全部 %d 条原则" % (PRINCIPLE_TOTAL, PRINCIPLE_TOTAL)))
    return items


def _existing_case_ids(root):
    index = _read_text(os.path.join(root, "case-studies", "INDEX.md")) or ""
    return set(re.findall(r"^### case-([0-9]{3})$", index, re.M))


def check_case_refs(root, skill_texts):
    """C8: 检查各 SKILL.md 引用的案例编号是否真实存在；无任何案例引用记 WARN。

    skill_texts: [(slug, SKILL.md 全文), ...]（文件缺失的 slug 不在其中，
    其存在性问题已由 C2/C3 单独报告，避免重复计数）。
    """
    items = []
    existing = _existing_case_ids(root)
    for slug, text in skill_texts:
        refs = sorted(set(re.findall(r"case-(\d{3})", text)))
        dead = [r for r in refs if r not in existing]
        if dead:
            items.append(CheckItem(
                FAIL, "C8",
                "skills/%s/SKILL.md 引用了不存在的案例编号：%s（案例索引缺编号）"
                % (slug, "、".join("case-" + d for d in dead))))
        elif not refs:
            items.append(CheckItem(
                WARN, "C8",
                "skills/%s/SKILL.md 正文未引用任何真实案例编号（V0.2 目标：每 Skill 至少一个）" % slug))
        else:
            items.append(CheckItem(
                OK, "C8",
                "skills/%s/SKILL.md 案例引用有效：%s" % (slug, "、".join("case-" + r for r in refs))))
    return items


def check_standard_refs(root, skill_texts):
    """C10: 检查各 SKILL.md 参考资料中的标准相对引用是否列出且可解析到真实文件。"""
    items = []
    for slug, text in skill_texts:
        # 只扫描「参考资料」章节，避免正文其他位置出现相同路径造成误报或漏报
        in_refs = False
        section_lines = []
        for line in text.splitlines():
            s = line.strip()
            if s == "## 参考资料":
                in_refs = True
                continue
            if in_refs and s.startswith("## "):
                break
            if in_refs:
                section_lines.append(line)
        section = "\n".join(section_lines)
        problems = []
        for ref in STANDARD_SKILL_REFS:
            if ref not in section:
                problems.append(ref + "（参考资料中未列出）")
                continue
            resolved = os.path.normpath(os.path.join(root, "skills", slug, ref))
            if not os.path.exists(resolved):
                problems.append(ref + "（指向的文件不存在）")
        if problems:
            items.append(CheckItem(
                FAIL, "C10",
                "skills/%s/SKILL.md 标准引用存在问题：%s" % (slug, "；".join(problems))))
        else:
            items.append(CheckItem(
                OK, "C10", "skills/%s/SKILL.md 四个标准引用全部可解析" % slug))
    return items


def check_acceptance_subsections(skill_texts):
    """C13: 检查每个 SKILL.md「验收标准」章节下四个三级标题是否逐字齐全。

    审计 AU-20261130-02 F-03 发现：四份 Skill 仍用旧两层标题，而 C3 只校验
    六个二级标题，故 97 项全绿仍漏过。本检查专门覆盖该缺口，每个 slug
    输出一条；只扫描「## 验收标准」到下一个二级标题之间，避免正文其他
    位置的同名词造成误判。
    """
    items = []
    for slug, text in skill_texts:
        in_acceptance = False
        section_lines = []
        for line in text.splitlines():
            s = line.strip()
            if s == "## 验收标准":
                in_acceptance = True
                continue
            if in_acceptance and s.startswith("## "):
                break
            if in_acceptance:
                section_lines.append(s)
        missing = [h for h in REQUIRED_ACCEPTANCE_SUBSECTIONS if h not in section_lines]
        if missing:
            items.append(CheckItem(
                FAIL, "C13",
                "skills/%s/SKILL.md 验收标准缺少逐字四层标题：%s"
                % (slug, "、".join(missing))))
        else:
            items.append(CheckItem(
                OK, "C13",
                "skills/%s/SKILL.md 验收标准四层标题齐全（L-A~L-D）" % slug))
    return items


def check_skill_version(skill_texts):
    """C11: 检查每个 SKILL.md 的 frontmatter version 与正文状态横幅是否与统一口径一致。

    判定依据（docs/skill-authoring-spec.md §2、§3.1、§9 第 1/2/10 条）：
    * frontmatter 必须含 version 字段，且等于 SKILL_VERSION；
    * 正文第一个非空行必须逐字等于状态横幅 SKILL_BANNER。
    每个 slug 输出一条结果，FAIL 信息写明具体不符项（P5）。
    """
    items = []
    for slug, text in skill_texts:
        fm = parse_frontmatter(text)
        problems = []
        version = (fm or {}).get("version")
        if version is None:
            problems.append("frontmatter 缺少 version 字段（应为 %s）" % SKILL_VERSION)
        elif version != SKILL_VERSION:
            problems.append("version=%s 与统一口径 %s 不一致" % (version, SKILL_VERSION))
        lines = iter(text.lstrip("\ufeff \t\r\n").splitlines())
        if fm is not None:
            next(lines, None)
            for line in lines:
                if line.strip() == "---":
                    break
        first_body_line = next((line for line in lines if line.strip()), "")
        if first_body_line != SKILL_BANNER:
            problems.append("正文首个非空行应为状态横幅「%s」" % SKILL_BANNER)
        if problems:
            items.append(CheckItem(
                FAIL, "C11",
                "skills/%s/SKILL.md 版本/横幅不一致：%s" % (slug, "；".join(problems))))
        else:
            items.append(CheckItem(
                OK, "C11",
                "skills/%s/SKILL.md 版本 %s 与状态横幅一致" % (slug, SKILL_VERSION)))
    return items


def check_template_versions(root):
    """C12: 检查九份模板是否含统一格式的版本行（DEC-13）。

    判定依据（templates/README.md 使用规则「模板本体修改视为接口变更」+ DEC-13）：
    每个模板文件必须含一行以 `> 模板版本：` 开头且版本值等于 TEMPLATE_VERSION。
    """
    items = []
    all_templates = list(REQUIRED_TEMPLATES) + list(REQUIRED_TEMPLATES_V2)
    for rel in all_templates:
        path = os.path.join(root, rel.replace("/", os.sep))
        text = _read_text(path)
        if text is None:
            # 文件缺失/不可读已由 C5/C9 报告，这里只记一条避免重复计数
            items.append(CheckItem(
                FAIL, "C12", "模板不可读，无法校验版本字段：%s" % rel))
            continue
        found = None
        for line in text.splitlines():
            s = line.strip()
            if s.startswith(TEMPLATE_VERSION_PREFIX):
                found = s[len(TEMPLATE_VERSION_PREFIX):].strip()
                break
        if found is None:
            items.append(CheckItem(
                FAIL, "C12",
                "模板缺少版本行「%s%s」：%s"
                % (TEMPLATE_VERSION_PREFIX, TEMPLATE_VERSION, rel)))
        elif found != TEMPLATE_VERSION:
            items.append(CheckItem(
                FAIL, "C12",
                "模板版本 %s 与统一口径 %s 不一致：%s"
                % (found, TEMPLATE_VERSION, rel)))
        else:
            items.append(CheckItem(
                OK, "C12", "模板版本字段一致（%s）：%s" % (TEMPLATE_VERSION, rel)))
    return items


def check_skeleton(root):
    """对给定根目录执行全部 公开版 检查，返回 CheckItem 列表（每项检查一条）。"""
    items = []
    root = os.path.abspath(root)

    # C0: 根目录有效性（异常入口，只输出一条 FAIL）
    if not os.path.isdir(root):
        items.append(CheckItem(FAIL, "C0", "根目录不存在或不是目录：%s" % root))
        return items

    # C1: 公开目录
    for name in REQUIRED_DIRS:
        path = os.path.join(root, name)
        if os.path.isdir(path):
            items.append(CheckItem(OK, "C1", "目录存在：%s" % name))
        else:
            items.append(CheckItem(FAIL, "C1", "缺少必需目录：%s" % name))

    # C2 + C3: 七个 Skill 的 SKILL.md 存在性与内容
    skills_dir = os.path.join(root, "skills")
    draft_flags = []
    for slug in SKILL_SLUGS:
        skill_dir = os.path.join(skills_dir, slug)
        skill_md = os.path.join(skill_dir, "SKILL.md")
        if not os.path.isfile(skill_md):
            # 文件缺失：只记存在性一条 FAIL 并跳过内容检查，避免重复计数
            items.append(CheckItem(FAIL, "C2", "缺少 skills/%s/SKILL.md" % slug))
            draft_flags.append(False)
            continue
        items.append(CheckItem(OK, "C2", "skills/%s/SKILL.md 存在" % slug))
        sub_items, draft_ok = check_skill_md(skill_dir, slug)
        items.extend(sub_items)
        draft_flags.append(draft_ok)

    # C6: 草案纪律汇总（全部 SKILL.md 可读且 status: draft 才算通过）
    bad_slugs = [slug for slug, ok in zip(SKILL_SLUGS, draft_flags) if not ok]
    if bad_slugs:
        items.append(CheckItem(
            FAIL, "C6",
            "草案纪律未满足（SKILL.md 缺失、不可读或 status 非 draft）：%s"
            % "、".join(bad_slugs)))
    else:
        items.append(CheckItem(
            OK, "C6",
            "草案纪律检查通过：%d 个 SKILL.md 均为 status: draft" % len(SKILL_SLUGS)))

    # C4: 必需文档（缺失 FAIL；存在但为空 WARN）
    for rel in REQUIRED_DOCS:
        path = os.path.join(root, rel.replace("/", os.sep))
        if not os.path.isfile(path):
            items.append(CheckItem(FAIL, "C4", "缺少必需文档：%s" % rel))
        elif os.path.getsize(path) == 0:
            items.append(CheckItem(WARN, "C4", "必需文档存在但内容为空：%s（建议补充）" % rel))
        else:
            items.append(CheckItem(OK, "C4", "必需文档存在：%s" % rel))

    # C5: 必需模板（缺失 FAIL；存在但为空 WARN）
    for rel in REQUIRED_TEMPLATES:
        path = os.path.join(root, rel.replace("/", os.sep))
        if not os.path.isfile(path):
            items.append(CheckItem(FAIL, "C5", "缺少必需模板：%s" % rel))
        elif os.path.getsize(path) == 0:
            items.append(CheckItem(WARN, "C5", "必需模板存在但内容为空：%s（建议补充）" % rel))
        else:
            items.append(CheckItem(OK, "C5", "必需模板存在：%s" % rel))

    # C7: 工程原则完整性（P1~P14，V0.2 新增）
    items.extend(check_principles(root))

    # C8 + C10: 案例引用有效性 / 标准引用存在性（V0.2 新增，需要各 SKILL.md 正文）
    skill_texts = []
    for slug in SKILL_SLUGS:
        text = _read_text(os.path.join(skills_dir, slug, "SKILL.md"))
        if text is not None:
            skill_texts.append((slug, text))
    items.extend(check_case_refs(root, skill_texts))
    items.extend(check_standard_refs(root, skill_texts))

    # C11: SKILL.md 版本字段与状态横幅一致性（V0.2.1 新增）
    items.extend(check_skill_version(skill_texts))

    # C13: 验收标准四层子标题（V0.2.1 审计 F-03 防回归）
    items.extend(check_acceptance_subsections(skill_texts))

    # C9: V0.2 新增必需模板（缺失 FAIL；存在但为空 WARN）
    for rel in REQUIRED_TEMPLATES_V2:
        path = os.path.join(root, rel.replace("/", os.sep))
        if not os.path.isfile(path):
            items.append(CheckItem(FAIL, "C9", "缺少必需模板：%s" % rel))
        elif os.path.getsize(path) == 0:
            items.append(CheckItem(WARN, "C9", "必需模板存在但内容为空：%s（建议补充）" % rel))
        else:
            items.append(CheckItem(OK, "C9", "必需模板存在：%s" % rel))

    # C12: 模板版本字段（V0.2.1 新增，DEC-13）
    items.extend(check_template_versions(root))

    # W1: skills/ 下的额外目录（不阻塞验收，仅提示，不影响退出码）
    if os.path.isdir(skills_dir):
        for entry in sorted(os.listdir(skills_dir)):
            if entry not in SKILL_SLUGS and os.path.isdir(os.path.join(skills_dir, entry)):
                items.append(CheckItem(
                    WARN, "W1",
                    "skills/ 下存在非规划内的目录：%s"
                    "（不影响退出码，请确认是否有意添加）" % entry))

    return items


def summarize(items):
    """统计 PASS / FAIL / WARN 数量。"""
    counts = {"PASS": 0, "FAIL": 0, "WARN": 0}
    for item in items:
        if item.status == OK:
            counts["PASS"] += 1
        elif item.status == FAIL:
            counts["FAIL"] += 1
        else:
            counts["WARN"] += 1
    return counts


def main(argv=None):
    """CLI 入口。返回退出码：FAIL == 0 时为 0，否则为 1。"""
    default_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser(
        prog="check_public.py",
        description="AI Engineering Toolkit 骨架自检（公开版 静态骨架检查，V0.2.3，纯标准库）",
    )
    parser.add_argument(
        "--root",
        default=default_root,
        help="项目根目录（默认：本脚本所在目录的上级，即 %s）" % default_root,
    )
    args = parser.parse_args(argv)

    root = os.path.abspath(args.root)
    print("AI Engineering Toolkit 骨架自检（公开版 静态骨架检查，V0.2.3）")
    print("根目录: %s" % root)
    print("-" * 64)

    items = check_skeleton(root)
    for item in items:
        print("[%s] (%s) %s" % (item.status, item.code, item.message))

    counts = summarize(items)
    print("SUMMARY: PASS=%d FAIL=%d WARN=%d" % (counts["PASS"], counts["FAIL"], counts["WARN"]))
    if counts["FAIL"] == 0:
        print("结论: 公开版 静态骨架检查通过。注意：这只代表骨架完整，"
              "不代表真实环境验收通过（P1/P7）。")
        return 0
    print("结论: 公开版 检查存在 FAIL 项。请按上方各 FAIL 行的具体原因修复后重跑；"
          "请按公开包 README 核对版本和相邻模板目录。")
    return 1


if __name__ == "__main__":
    sys.exit(main())
