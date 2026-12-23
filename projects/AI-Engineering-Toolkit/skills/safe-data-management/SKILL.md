---
name: safe-data-management
description: 数据安全、备份恢复与测试隔离：测试目标按白名单与真实路径核对阻断、活跃库用原生一致性备份、恢复演练在独立临时目录、区分业务写入与测试污染，备份与日志凭据脱敏。
version: 0.4.1
status: released
trial_authorization: AUTHORIZED_FOR_TRIAL
---

状态：正式开放试用（RELEASED；Skill V0.4.0；集合 V0.4；试用授权 AUTHORIZED_FOR_TRIAL — J-AET-SKILL-TRIAL-01，2026-12-22；独立验收 CONDITIONAL PASS；运行验证 UNVERIFIED；生产使用 NOT_AUTHORIZED）
试用状态：文档状态 RELEASED；试用授权 AUTHORIZED_FOR_TRIAL（J-AET-SKILL-TRIAL-01，2026-12-22），允许在日常工程任务中按需加载和受控试用；运行验证 UNVERIFIED；生产使用 NOT_AUTHORIZED。

# 数据安全、备份恢复及测试隔离（safe-data-management）

本 Skill 规范四类动作的安全做法：测试数据隔离、备份与恢复演练、数据污染检查、敏感信息保护。核心红线：自动化测试不得污染正式数据库（P3），阻断必须靠技术手段（白名单 + 真实路径核对 + 权限层 + 显式中止），而非约定或断言；异常报告必须给出具体原因与后续操作指引（P5）。
判定口径：任何「没有污染」「备份可用」的结论都必须有对应检查动作的实证，禁止只凭「应该没事」。

对应工程原则：P3、P5、P11。

## 前置条件

- 已识别正式数据存储位置：数据库文件 / 实例、连接配置文件、缓存目录、用户数据目录。
- 已确认测试目标的**白名单范围**（沙箱目录或独立测试实例），并写成可被脚本读取的清单。
- 备份目标目录有足够空间，且已确认其中不含将被覆盖的同名文件。
- 所有盘点步骤保持只读；任何写入类操作都在备份之后进行。
- 正式库的恢复 / 回滚已有明确授权人（无授权即禁止执行）。

## 适用范围

适用于：
- 自动化测试、联调、E2E 测试可能接触数据库的项目（P3 隔离设计）；
- 上线前、大改动前、数据迁移前的备份与恢复演练；
- 测试或人工验收后检查正式库是否被误写（污染检查）；
- 活跃数据库（有并发写入 / WAL）的一致性备份；
- 备份文件、日志、命令输出中凭据与 token 的脱敏；
- 数据操作失败后的原因定位与报告（P5）。

不适用于：
- 生产数据库的日常运维与容量规划；
- 灾备体系设计、异地容灾等企业级方案（超出单机工具包范围）；
- 多租户数据隔离架构设计。

## 触发条件

- 准备运行会连接数据库的自动化测试 / E2E 测试 / 人工验收时（P3）。
- 用户要求「备份一下」「做个恢复测试」「回滚到昨天」时。
- 测试或脚本可能对正式数据产生写入时。
- 备份后需要声称「可恢复」、或需要从备份恢复 / 回滚正式库时。
- 备份 / 恢复 / 隔离检查失败，需要定位原因并报告时（P5）。

## 执行流程

1. **数据资产盘点（只读）**。列出正式库连接配置、数据文件路径、缓存与用户目录；本步骤禁止修改任何配置。目录要求完全一致时用 verify_manifest(..., detect_extra=True)，逐项复核新增项，普通模式只核对清单对象。

   ```powershell
   Get-ChildItem "$env:APPDATA\myapp" -Recurse -Include *.db,*.sqlite -ErrorAction SilentlyContinue
   Get-ChildItem "$env:LOCALAPPDATA\myapp" -Directory -ErrorAction SilentlyContinue
   ```

   同时记录**配置来源**：环境变量、`.env`、`settings.*`、框架默认值——后续守卫必须覆盖「配置回落」路径。

2. **建立正式库基线（污染检查的前置，P3）**。测试开始前记录只读基线：文件哈希、mtime、大小、关键表行数、更新时间戳字段值；SQLite 另记 `-wal` / `-shm` 是否存在及其大小。

   ```powershell
   Get-FileHash "D:\data\myapp\main.db" -Algorithm SHA256 | Set-Content "$env:TEMP\baseline-hash.txt"
   Get-Item "D:\data\myapp\main.db" | Select-Object Length, LastWriteTime
   sqlite3 "file:D:\data\myapp\main.db?mode=ro" "PRAGMA integrity_check; SELECT COUNT(*) FROM orders;"
   ```

   【待实现】基线记录与比对脚本（哈希 + 行数 + 时间戳 + WAL 状态四要素自动比对）。

3. **测试目标隔离（P3，硬性步骤）**。测试一律指向独立测试库 / 沙箱目录；隔离手段分级：独立测试实例 > 同实例独立 schema > 沙箱内临时文件库。任何级别都必须有**技术阻断**，且阻断不得依赖 `assert`：

   - 禁止 `assert "test" in DATABASE_URL` 这类写法：①`python -O` / `PYTHONOPTIMIZE=1` 会整体移除 assert，屏障静默消失；②子串匹配可被 `test-prod`、`latest`、路径中任意含 "test" 的字符串绕过；③它只检查一个变量名，不检查「最终生效值」。

   ```python
   # guard_test_target.py —— 白名单 + 真实路径核对（示意，显式退出码，不依赖 assert）
   import os, sqlite3, sys
   from pathlib import Path

   ALLOWED_ROOTS = [Path(r"D:\ci\sandbox").resolve()]
   PROD_DB       = Path(r"D:\data\myapp\main.db")

   def fail(msg, detail=""):
       print(f"[GUARD] 中止：{msg} {detail}", file=sys.stderr)
       sys.exit(2)                      # 显式退出码；-O 不会移除

   def effective_target() -> Path:
       # 必须读取「最终生效」值：显式变量 → 通用变量 → 配置文件默认值（配置回落）
       raw = os.environ.get("TEST_DATABASE_URL") or os.environ.get("DATABASE_URL")
       if not raw:
           raw = read_default_from_config()        # 与业务代码同一份回落逻辑
       if not raw.startswith("sqlite:///"):
           fail("只允许 sqlite:/// 绝对路径测试库", raw)
       try:
           return Path(raw[len("sqlite:///"):]).resolve(strict=True)   # 解析符号链接/联接点/短名
       except OSError:
           fail("目标路径不存在或不可解析（禁止自动创建）", raw)

   def main():
       target = effective_target()
       if not any(target.is_relative_to(r) for r in ALLOWED_ROOTS):
           fail("目标不在测试白名单内", str(target))
       if PROD_DB.exists() and os.path.samefile(target, PROD_DB):
           fail("目标与正式库是同一文件（符号链接/硬链接/短名别名）", str(target))
       con = sqlite3.connect(f"file:{target}?mode=ro", uri=True)   # 只读打开，写操作直接被拒
       con.execute("PRAGMA query_only=ON;")
       print(f"[GUARD] 测试目标允许：{target}")

   if __name__ == "__main__":
       main()
   ```

   - **白名单**用解析后的真实路径 `Path.resolve(strict=True)` 比对，并配合 `os.path.samefile` 识别符号链接、硬链接、Windows 8.3 短名（`PROGRA~1`）与大小写差异别名；路径比较统一 `os.path.normcase`。
   - **配置回落**：测试框架若自动加载 `.env`，守卫必须在加载**之后**读取最终值；或先 `os.environ.pop("DATABASE_URL", None)` 再显式设 `TEST_DATABASE_URL`，避免静默回落到正式库。
   - **权限层（纵深防御）**：测试账号对正式库不授予写权限；连接串强制 `mode=ro` + `PRAGMA query_only=ON`，使绕过守卫的写入也被数据库层拒绝【待验证】。
   - **显式异常**：所有阻断以 `sys.exit(2)` / `raise` + 非零退出码收尾，禁止用 `print` 警告后继续执行。

4. **执行备份并留痕（P3/P11）**。备份分三类，禁止混用（详见 release-readiness）：

   - **活跃 SQLite 库**：用原生一致性备份，禁止直接复制 `main.db`（会丢掉 `-wal` 中已提交事务，回滚到旧状态）：

   ```powershell
   sqlite3 "D:\data\myapp\main.db" ".backup 'E:\backup\myapp-20261130\main.db'"
   # 或 sqlite3 3.27+：VACUUM INTO 'E:\backup\...\main.db'（目标必须不存在，生成紧凑副本）
   ```

   - **活跃 PostgreSQL / MySQL**：用逻辑一致性备份，禁止直接复制数据目录。

   ```powershell
   pg_dump --format=custom --file="E:\backup\app-20261130.dump" mydb
   mysqldump --single-transaction --routines --triggers mydb > "E:\backup\app-20261130.sql"
   ```

   - **非数据库文件树**：用**非破坏性**复制，禁止 `robocopy /MIR`、`/PURGE` 或任何「让目标与源完全一致」的镜像参数——它们会删除备份目录中已有的历史备份，且源端误删会同步传播到备份：

   ```powershell
   robocopy "D:\data\myapp" "E:\backup\myapp-20261130" /E /XJ /R:2 /W:2 /LOG:"E:\backup\robocopy-20261130.log"
   if ($LASTEXITCODE -ge 8) { throw "备份失败，robocopy 退出码 $LASTEXITCODE" }   # 0~7 为成功
   ```

   `/XJ` 排除联接点，避免跟随重解析点越界。备份必须记录时间戳与校验和。【待实现】备份命名与校验和登记表规范。

5. **恢复演练（独立临时目录，禁止覆盖）**。备份完成后必须在**新建的**临时目录完成一次恢复并抽查，之后才允许声称「备份可用」；禁止在正式库上演练，禁止覆盖任何既有文件：

   ```powershell
   $drill = Join-Path $env:TEMP ("restore-drill-" + (Get-Date -Format yyyyMMddHHmmss))
   New-Item -ItemType Directory -Path $drill | Out-Null
   if (Test-Path (Join-Path $drill "main.db")) { throw "目标已存在，禁止覆盖" }
   Copy-Item "E:\backup\myapp-20261130\main.db" $drill      # 不加 -Force
   sqlite3 "$drill\main.db" "PRAGMA integrity_check; PRAGMA foreign_key_check;"
   ```

   完整性必须**双层**验证：①数据库层 `integrity_check` / `foreign_key_check` / 表数量；②业务层关键表行数、抽样记录内容、业务不变量（如「订单金额合计 = 明细合计」）。只做前者不构成「可恢复」结论。

6. **数据污染检查（P3，测试后强制）**。测试 / 人工验收结束后重查第 2 步基线比对。**不得把任何差异直接判为污染**，先归因：

   | 差异特征 | 判定 | 处理 |
   |---|---|---|
   | 差异落在测试时间窗内，且写入来源为测试连接串 / 测试账号 | 疑似测试污染 | 停止后续测试 → 保留现场 → 按 P5 报告 |
   | 差异落在用户操作时间窗内，有业务日志 / 用户确认佐证 | 正常业务写入 | 登记为「已知业务变更」，更新基线后继续 |
   | 无法归因（时间窗重叠、无日志） | 未归因 | 保持「未归因」状态，不擅自清理、不擅自恢复，按 P5 报告 |

   - 隔离守卫必须被**实测命中**过一次（负向验证见「验收标准」），「断言存在」不等于「阻断有效」（参照 ../../case-studies/case-001-stopbat-false-negative.md）。
   - 结论写入测试报告：「比对无差异」/「差异 + 归因 + 处理记录」，不得省略。
   更多案例见 ../../case-studies/INDEX.md。

7. **隔离范围扩展**。隔离不止于数据库连接串，以下同样属于测试面：

   | 面 | 隔离要求 |
   |---|---|
   | 数据库连接配置 | `.env` / `settings.*` / 框架默认值均指向沙箱，守卫校验最终生效值 |
   | 应用配置 | 测试用独立配置目录或环境变量前缀，禁止读写用户正式配置 |
   | 缓存 | `%LOCALAPPDATA%\<app>\Cache`、`~/.cache/<app>` 指向临时目录 |
   | 用户目录 | `%APPDATA%`、文档目录、桌面快捷方式不在测试中落盘 |
   | 外部服务 | 只连测试端点或本地 mock；**禁止用正式 API key 调正式服务**（P3/P11） |
   | 日志与临时文件 | 写入临时目录，含凭据的日志按第 8 步脱敏 |

8. **敏感信息保护（备份、日志、证据）**。完整规范见 ../../skills/release-readiness/SKILL.md「证据保护与脱敏」：备份中的凭据以占位符替代，真实值移入受控存储（环境变量 / 凭据管理器）；日志与命令输出在归档前做敏感模式扫描【待实现】；报告不得包含密钥、token 等敏感值（见 ../../docs/acceptance-spec.md 第 10 节）。**不得为测试脱敏能力使用真实凭据**，一律用预置假值（如 `sk-TEST-0000`）。

9. **失败报告与清理（P5）**。失败报告必须含：命令、**退出码**、错误消息、数据是否受影响、下一步。退出码语义不可想当然：

   | 工具 | 语义 |
   |---|---|
   | robocopy | 0~7 成功（1=有复制、2=有额外、3=两者），**≥8 才是失败** |
   | pytest | 0 通过、1 有失败、**5=未收集到测试（不是通过）** |
   | sqlite3 CLI | 0 成功；SQL 错误非 0，但需同时看 stderr |
   | Bash 管道 | 未开 `set -o pipefail` 时只看管道末段退出码 |
   | PowerShell | 外部程序用 `$LASTEXITCODE`，`$?` 只反映最后一条命令 |

   演练产生的临时库 / 副本，删除前列出清单并经确认；备份保留策略按用户要求执行，不擅自决定。

## 安全边界

| 必须做 | 禁止做 |
| --- | --- |
| 测试目标按白名单 + 真实路径核对 + 显式非零退出码阻断（P3） | 禁止用 `assert` 或「变量名含 test」之类子串判断做安全屏障（`-O` 会移除、可被绕过） |
| 守卫读取最终生效配置，覆盖环境变量回落与配置文件默认值（P3） | 禁止只检查某一个环境变量名就宣布「已隔离」 |
| 用 `resolve(strict=True)` + `samefile` 识别符号链接、硬链接、短名与大小写别名 | 禁止用字符串前缀比较代替真实路径比对 |
| 活跃库用原生一致性备份（`.backup` / `VACUUM INTO` / `pg_dump` / `mysqldump`） | 禁止直接复制活跃库数据文件或数据目录当备份 |
| 文件备份用非破坏性复制，并正确判读 robocopy 0~7 成功语义 | 禁止使用 `/MIR`、`/PURGE` 等会删除既有备份的镜像参数 |
| 恢复演练在新建临时目录进行，目标存在即中止 | 禁止覆盖任何既有文件，禁止在正式库上做恢复演练 |
| 完整性双层验证：数据库层 + 业务层（P5） | 禁止只跑 `integrity_check` 就宣称「备份可恢复」 |
| 差异先归因（测试污染 / 正常业务写入 / 未归因）再处置（P3） | 禁止把所有基线差异一律当污染，也禁止把疑似污染当业务写入放过 |
| 正式库恢复 / 回滚须用户明确授权并留痕 | 禁止未经授权对正式库执行恢复、回滚、覆盖 |
| 隔离范围覆盖配置、缓存、用户目录、外部服务（P3/P11） | 禁止用正式 API key 或正式账号跑测试 |
| 备份与日志凭据脱敏后才可存放或引用（P11） | 禁止把含明文凭据的备份 / 日志上传、发送或写进报告 |

## 验收标准

### L-A 自动化测试通过

- 守卫拦截：`TEST_DATABASE_URL` 指向正式库 → 退出码=2，stderr 含解析后的真实路径，正式库哈希与 mtime 不变（判定依据：退出码 + 前后哈希比对）【待实现】【待验证】。
- 符号链接 / 硬链接绕过：沙箱内建指向正式库的链接 → `samefile` 命中并中止（判定依据：退出码=2 且日志出现「同一文件」）【待实现】【待验证】。
- 配置回落：仅设 `DATABASE_URL` 指向正式库、不设 `TEST_DATABASE_URL` → 仍中止（判定依据：退出码=2；仅检查变量名的实现会在此用例失败）【待实现】【待验证】。
- `-O` 模式：`python -O guard_test_target.py` 下违规目标仍中止（判定依据：退出码=2，证明不依赖 assert）【待实现】【待验证】。
- 破坏性参数扫描：仓库备份脚本中 `/MIR`、`/PURGE` 命中数为 0（判定依据：正则扫描结果）【待实现】。
- 恢复演练不覆盖：演练目录已存在同名文件时脚本非 0 退出且原文件哈希不变（判定依据：退出码 + 哈希）【待实现】【待验证】。
- 备份完整性：备份副本 `integrity_check=ok` 且关键表行数与源一致（判定依据：两值相等）【待验证】。
- 退出码语义：robocopy 返回 1 判成功、返回 8 判失败（判定依据：单元测试断言退出码分类结果）【待实现】。
- 脱敏扫描能检出预置假密钥并确认报告无明文残留（判定依据：扫描命中 + 报告回读）【待实现】【待验证】。

### L-B 真实入口验证通过

- 一次真实测试套件运行：守卫生效，正式库基线比对无差异，结论留痕（P3）。
- 一次活跃库原生备份 + 独立临时目录恢复演练，数据库层与业务层双核对通过（P5）。
- 一次人工验收在隔离副本 / 隔离实例上进行，正式库未被写入（case-002 教训）。

### L-C 人工验收通过

- 如发生正式库恢复 / 回滚：有用户书面授权、恢复前快照、授权人与时间记录。

### L-D 正式发布就绪

- 由 release-readiness Skill 判定；本 Skill 只输出分层结论，不自行宣布发布就绪（P7）。

## 常见故障

- 现象：测试跑完正式库被改 → 原因：配置回落到 `DATABASE_URL` 默认值，守卫只查了变量名 → 处理：守卫改读最终生效值，补一条「仅设 DATABASE_URL」负向用例。
- 现象：守卫从未中止过 → 原因：子串判断 / assert 被 `-O` 移除 → 处理：改用白名单 + 真实路径 + 显式退出码，并人为构造违规目标验证。
- 现象：备份恢复了三天前的数据 → 原因：活跃 SQLite 只复制了 `main.db`，WAL 中已提交事务丢失 → 处理：改用 `.backup` / `VACUUM INTO`，或先 checkpoint 再连同 `-wal`、`-shm` 一并复制【待验证】。
- 现象：备份目录里更早的历史备份消失 → 原因：`robocopy /MIR` 让目标与源一致，删除了源端不存在的历史目录 → 处理：立即停止使用该脚本，用非破坏性参数重做，并核查是否有其他历史备份被删。
- 现象：恢复演练时把正式库覆盖了 → 原因：演练目标误写为正式库路径，且未加「目标存在即中止」检查 → 处理：保留现场、按 P5 报告、走授权流程用已验证备份恢复。
- 现象：基线全部报差异 → 原因：把用户正常业务写入当成污染 → 处理：按时间窗与业务日志归因，登记「已知业务变更」后更新基线。

## 参考资料

- ../../docs/engineering-principles.md —— 工程原则 P1–P18 定义
- ../../modules/README.md —— V0.41 公共模块接口、命令与边界
- ../../registry/capabilities.md —— 当前工具及能力索引
- ../../docs/acceptance-spec.md —— 自动验收规范（第 8/9/10 节：L2/L3 与报告脱敏要求）
- ../../case-studies/INDEX.md —— 工程案例索引
- 真实案例：../../case-studies/case-001-stopbat-false-negative.md（自动化全绿但真实入口停止失败）
- 真实案例：../../case-studies/case-002-apm-prod-db-test-data.md（正式库混入测试数据与只读基线核对）
- 真实案例：../../case-studies/case-008-data-isolation-safety.md（隔离屏障失效模式与备份破坏性参数）
- 真实案例：../../case-studies/case-009-evidence-redaction.md（证据分级与脱敏边界）
- https://www.sqlite.org/backup.html 、https://www.sqlite.org/lang_vacuum.html （外部，稳定）
- https://www.postgresql.org/docs/current/app-pgdump.html （外部，稳定）
- https://learn.microsoft.com/windows-server/administration/windows-commands/robocopy （外部，稳定）

### 公共模块用法（V0.41 校核）

`MOD-M06` 提供 `build_manifest`、`verify_manifest(..., detect_extra=True)`、`compare_manifests`、`register_evidence`、`verify_evidence`、`redact`、`compare_samples`：用于本地哈希清单、证据摘要登记／复核与模式化脱敏；不创建数据库备份、不做系统快照、不隔离数据库，也不防有写权限者整体重写。`MOD-M05` 提供 `check_path`；`MOD-M07` 仅只读核验授权。写入防护、原生备份、恢复演练与数据库层只读设置仍按本 Skill 流程由执行者落实。

接口、测试与限制见 [公共模块说明](../../modules/README.md) 与 [能力索引](../../registry/capabilities.md)。

## V0.4 执行契约与工具索引（有限生效）

> 本表承接 AET V0.41 与学校现行规范；数据隔离、备份与恢复的真实有效性仍由实际工具、环境和演练证据决定。

| 契约项 | 本 Skill 的规定 |
|---|---|
| 职责与边界 | 规范测试数据隔离、一致性备份、独立目录恢复演练、污染归因与敏感信息保护；不承担生产数据库日常运维、灾备架构设计，不自动安装数据库客户端。写入真实数据的授权与操作责任不因流程文本转移（P3、P5、P11、P15）。 |
| 输入与输出 | 输入：正式数据位置与配置回落链、测试白名单、备份目标与空间、恢复／回滚授权人、要保护的敏感字段。输出：生效目标守卫结果、测试前后基线与差异归因、备份文件及 SHA-256、独立目录恢复演练的数据库层与业务层核验、脱敏回读结果、失败报告。 |
| 任务书与授权 | 正式库恢复／回滚、覆盖或清理备份、写正式数据须明确授权人与范围；测试隔离优先，备份不能替代隔离；清理演练副本须先列清单并确认。不得用真实凭据测试脱敏，不得把历史授权或「已备份」当作本次写入许可（P3、P15）。 |
| 状态分层 | 执行状态按任务实际记录；「备份可用」仅指本次恢复演练双层核验通过的结果，不等于独立验收或发布就绪。本 Skill 不作出验收 `PASS`、行政裁决、成果 `EFFECTIVE` 或关闭；AET `M04` 状态只用于工具内记录；本 Skill 文档状态 RELEASED、试用授权 AUTHORIZED_FOR_TRIAL（2026-12-22），运行验证仍 UNVERIFIED、生产使用 NOT_AUTHORIZED。 |
| AET 现行能力与限制 | 可用 `MOD-M06`：`build_manifest`／`verify_manifest(..., detect_extra=True)`／`compare_manifests`、`register_evidence`／`verify_evidence`、`redact`、`compare_samples`；`MOD-M05` 的 `check_path`；`MOD-M07` 只读授权核验。M06 只做本地摘要、清单与模式脱敏，不创建数据库备份、不做系统快照、不设置数据库权限，不保证识别所有自定义机密格式，也不防有写权限者整体重写。 |
| 时间、资源与停止 | 备份／恢复须在任务预算与绝对截止内；发现空间不足、数据库锁定、备份不一致、恢复核验失败、疑似污染或归因不清、授权过期即停止，保留原始文件与日志。实际耗时、容量、资源消耗无法确认记 `UNKNOWN`，不以估算冒充（P10、P16）。 |
| 证据、历史与缺陷 | 测试前记录哈希、mtime、行数、WAL 等基线，测试后先归因再处置；差异不一律判污染，也不把疑似污染当业务写入。恢复演练只在新建临时目录、目标存在即中止；哈希一致只证明核验时点字节一致。历史备份与原件不覆盖；N1／N2 登记延期，污染扩散、恢复失败、备份破坏为 B1／B2（P3、P7、P16、P17）。 |
| 未知、异常与接管 | 页面损坏、锁超时、备份工具不可用、恢复后业务不变量不符或写入来源不明时停止受影响操作，报告命令、退出码、错误与数据影响面；人工接管须核对最新基线、备份校验值、未决写入与恢复授权，禁止在原因不明时反复回滚。 |
| 与其他 Skill 衔接 | 为 `software-acceptance` 提供隔离与基线证据，为 `release-readiness` 提供可恢复备份与回滚依据；若备份需停止应用，请求 `local-app-lifecycle` 在单独授权下执行启停，完成后再继续备份，不自动互相调用。 |
| 验证状态 | 结构／静态自检与独立验收 CONDITIONAL PASS 见本专项归档与验证记录；真实数据库备份恢复演练、真实客户端加载与权限层阻断 **UNVERIFIED**。 |

## V0.4.1 增量（AET V0.43 建设 候选 · 证据优先）

- 本 Skill 无 RC 阻断或口径冲突；V0.4.1 仅同步集合版本与状态分层，白名单 + `resolve(strict=True)` + `samefile` 目标核对与活跃库原生一致性备份等条款直接继承 V0.4.0，不机械改写正文。真实备份恢复演练仍为 UNVERIFIED。

## 变更记录

- 2026-11-29 V0.1 骨架初稿（子代理 A）。
- 2026-11-30 V0.2 内容迭代：新增正式库基线与污染检查流程、凭据脱敏（备份与日志）、权限最小化隔离、「断言必须实测命中」纪律、case-001 引用（子代理 A）。
- 2026-11-30 案例回填：参考资料补充 case-002 引用（主代理整合）。
- 2026-11-30 V0.2.1 R09 整改：删除 `assert "test" in DATABASE_URL` 安全示例；改为白名单 + `resolve(strict=True)` + `samefile` + 显式退出码守卫，覆盖配置回落、符号链接、硬链接、短名别名；移除 `robocopy /MIR`，改用非破坏性复制并明确 0~7 退出码语义；活跃库改用原生一致性备份并处理 WAL/SHM；恢复演练固定独立临时目录且禁止覆盖；污染检查增加「业务写入 vs 测试污染 vs 未归因」三分类；完整性双层验证；正式库恢复需授权；隔离范围扩展至配置、缓存、用户目录、外部服务（数据安全与证据保护子代理）。
- 2026-12-20 V0.3.0 候选更新（XUT-AET-V03-R1，SKILL-06）：版本标注 0.3.0；新增「V0.3 工具与能力索引关联」，登记可调用模块/CLI、实际边界与未验证状态；正文流程与安全边界沿用 V0.2.1，未冒充实测。
- 2026-12-21 V0.4.0 候选更新（XUT-AET-SKILL-01，集合 V0.4）：版本升 0.4.0；按 AET V0.41 与学校现行规范新增「V0.4 执行契约与工具索引」，校准职责、输入输出、任务书授权、状态分层、工具能力限制、时间预算停止、证据历史、缺陷延期与接管条件；旧版 0.3.2 只读归档，候选未验收、NOT_EFFECTIVE。
- 版本记录说明：旧文登记为 0.3.2，但变更记录止于 0.3.0，0.3.1／0.3.2 修订说明缺失；本轮不改写旧档、不补造历史，按实际登记将 0.3.2 作为前版。
- 2026-12-21 V0.4.0 有限生效（XUT-AET-SKILL-01-CLOSE-01，J-SKILL-RV-01—06）：文档集合 V0.4 登记 EFFECTIVE（独立验收 CONDITIONAL PASS，行政裁决 APPROVED），专项 CLOSED_WITH_LIMITATIONS；frontmatter `draft` 保留，真实客户端加载及运行仍 UNVERIFIED，公开发布 NOT_AUTHORIZED；N2-01—04、N1-01 与 U-01—07 保留。
- 2026-12-22 正式开放试用（J-AET-SKILL-TRIAL-01）：文档状态由草案阶段调整为 RELEASED，试用授权 AUTHORIZED_FOR_TRIAL；允许在日常工程任务中按需加载和受控试用；运行验证仍 UNVERIFIED，生产使用仍 NOT_AUTHORIZED；全部【待实现】【待验证】、已知缺陷与能力限制保留；原 2026-12-21 记录保留为历史状态。
- 2026-12-23 V0.4.1 候选增量（AET V0.43 建设 / AET V0.43 建设授权，未生效）：同步七项 Skills 集合版本至 0.4.1；按前置调查 RC 逐项补入口径消歧、工具入口、发布门槛与证据分离提示；V0.4.0 历史正文与安全边界保留，真实客户端加载与运行仍 UNVERIFIED。
