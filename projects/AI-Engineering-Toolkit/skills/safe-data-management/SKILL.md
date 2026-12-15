---
name: safe-data-management
description: 数据安全、备份恢复与测试隔离：测试目标按白名单与真实路径核对阻断、活跃库用原生一致性备份、恢复演练在独立临时目录、区分业务写入与测试污染，交付副本与日志凭据脱敏。
version: 0.2.1
status: draft
---

状态：草案（Skill V0.2.1），未经验收，不得用于生产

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
- 交付副本、日志、命令输出中凭据与 token 的脱敏；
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

1. **数据资产盘点（只读）**。列出正式库连接配置、数据文件路径、缓存与用户目录；本步骤禁止修改任何配置。

   ```powershell
   Get-ChildItem "$env:APPDATA\myapp" -Recurse -Include *.db,*.sqlite -ErrorAction SilentlyContinue
   Get-ChildItem "$env:LOCALAPPDATA\myapp" -Directory -ErrorAction SilentlyContinue
   ```

   同时记录**配置来源**：环境变量、`.env`、`settings.*`、框架默认值——后续守卫必须覆盖「配置回落」路径。

2. **建立正式库基线（污染检查的前置，P3）**。测试开始前记录只读基线：文件哈希、mtime、大小、关键表行数、更新时间戳字段值；SQLite 另记 `-wal` / `-shm` 是否存在及其大小。

   ```powershell
   Get-FileHash "<DATA_ROOT>\main.db" -Algorithm SHA256 | Set-Content "$env:TEMP\baseline-hash.txt"
   Get-Item "<DATA_ROOT>\main.db" | Select-Object Length, LastWriteTime
   sqlite3 "file:<DATA_ROOT>\main.db?mode=ro" "PRAGMA integrity_check; SELECT COUNT(*) FROM orders;"
   ```

   【待实现】基线记录与比对脚本（哈希 + 行数 + 时间戳 + WAL 状态四要素自动比对）。

3. **测试目标隔离（P3，硬性步骤）**。测试一律指向独立测试库 / 沙箱目录；隔离手段分级：独立测试实例 > 同实例独立 schema > 沙箱内临时文件库。任何级别都必须有**技术阻断**，且阻断不得依赖 `assert`：

   - 禁止 `assert "test" in DATABASE_URL` 这类写法：①`python -O` / `PYTHONOPTIMIZE=1` 会整体移除 assert，屏障静默消失；②子串匹配可被 `test-prod`、`latest`、路径中任意含 "test" 的字符串绕过；③它只检查一个变量名，不检查「最终生效值」。

   ```python
   # guard_test_target.py —— 白名单 + 真实路径核对（示意，显式退出码，不依赖 assert）
   import os, sqlite3, sys
   from pathlib import Path

   ALLOWED_ROOTS = [Path(os.environ["TEST_ROOT"]).resolve(strict=True)]
   PROD_DB       = (Path(os.environ["DATA_ROOT"]) / "main.db").resolve(strict=True)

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
   sqlite3 "<DATA_ROOT>\main.db" ".backup '<BACKUP_ROOT>\myapp-20261130\main.db'"
   # 或 sqlite3 3.27+：VACUUM INTO '<BACKUP_ROOT>\...\main.db'（目标必须不存在，生成紧凑副本）
   ```

   - **活跃 PostgreSQL / MySQL**：用逻辑一致性备份，禁止直接复制数据目录。

   ```powershell
   pg_dump --format=custom --file="<BACKUP_ROOT>\app-20261130.dump" mydb
   mysqldump --single-transaction --routines --triggers mydb > "<BACKUP_ROOT>\app-20261130.sql"
   ```

   - **非数据库文件树**：用**非破坏性**复制，禁止 `robocopy /MIR`、`/PURGE` 或任何「让目标与源完全一致」的镜像参数——它们会删除备份目录中已有的历史备份，且源端误删会同步传播到备份：

   ```powershell
   robocopy "<DATA_ROOT>" "<BACKUP_ROOT>\myapp-20261130" /E /XJ /R:2 /W:2 /LOG:"<BACKUP_ROOT>\robocopy-20261130.log"
   if ($LASTEXITCODE -ge 8) { throw "备份失败，robocopy 退出码 $LASTEXITCODE" }   # 0~7 为成功
   ```

   `/XJ` 排除联接点，避免跟随重解析点越界。备份必须记录时间戳与校验和。【待实现】备份命名与校验和登记表规范。

5. **恢复演练（独立临时目录，禁止覆盖）**。备份完成后必须在**新建的**临时目录完成一次恢复并抽查，之后才允许声称「备份可用」；禁止在正式库上演练，禁止覆盖任何既有文件：

   ```powershell
   $drill = Join-Path $env:TEMP ("restore-drill-" + (Get-Date -Format yyyyMMddHHmmss))
   New-Item -ItemType Directory -Path $drill | Out-Null
   if (Test-Path (Join-Path $drill "main.db")) { throw "目标已存在，禁止覆盖" }
   Copy-Item "<BACKUP_ROOT>\myapp-20261130\main.db" $drill      # 不加 -Force
   sqlite3 "$drill\main.db" "PRAGMA integrity_check; PRAGMA foreign_key_check;"
   ```

   完整性必须**双层**验证：①数据库层 `integrity_check` / `foreign_key_check` / 表数量；②业务层关键表行数、抽样记录内容、业务不变量（如「订单金额合计 = 明细合计」）。只做前者不构成「可恢复」结论。

6. **数据污染检查（P3，测试后强制）**。测试 / 人工验收结束后重查第 2 步基线比对。**不得把任何差异直接判为污染**，先归因：

   | 差异特征 | 判定 | 处理 |
   |---|---|---|
   | 差异落在测试时间窗内，且写入来源为测试连接串 / 测试账号 | 疑似测试污染 | 停止后续测试 → 保留现场 → 按 P5 报告 |
   | 差异落在用户操作时间窗内，有业务日志 / 用户确认佐证 | 正常业务写入 | 登记为「已知业务变更」，更新基线后继续 |
   | 无法归因（时间窗重叠、无日志） | 未归因 | 保持「未归因」状态，不擅自清理、不擅自恢复，按 P5 报告 |

   - 隔离守卫必须被**实测命中**过一次（负向验证见「验收标准」），「断言存在」不等于「阻断有效」（参照 ../../case-studies/INDEX.md#case-001）。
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

8. **敏感信息保护（备份、日志、证据）**。完整规范见 ../../skills/release-readiness/SKILL.md第 7 步「证据分级与脱敏」：完整恢复备份保留原值，加密并限制访问，禁止对外发送；仅对独立交付副本中的凭据使用占位符，映射表单独受控保存；日志与命令输出在归档前做敏感模式扫描【待实现】；报告不得包含密钥、token 等敏感值（见 ../../../Engineering-Task-Templates/docs/acceptance-spec.md 第 10 节）。**不得为测试脱敏能力使用真实凭据**，一律用预置假值（如 `sk-TEST-0000`）。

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
| 交付副本与日志凭据脱敏后才可存放或引用（P11） | 禁止把含明文凭据的备份 / 日志上传、发送或写进报告 |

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

- ../../../Engineering-Task-Templates/docs/engineering-principles.md —— 工程原则 P1~P14 定义
- ../../modules/README.md —— 数据访问相关模块接口
- ../../../Engineering-Task-Templates/docs/acceptance-spec.md —— 自动验收规范（第 8/9/10 节：L2/L3 与报告脱敏要求）
- ../../case-studies/INDEX.md —— 工程案例索引
- 案例要点：../../case-studies/INDEX.md#case-001（自动化全绿但真实入口停止失败）
- 案例要点：../../case-studies/INDEX.md#case-002（正式库混入测试数据与只读基线核对）
- 案例要点：../../case-studies/INDEX.md#case-008（隔离屏障失效模式与备份破坏性参数）
- 案例要点：../../case-studies/INDEX.md#case-009（证据分级与脱敏边界）
- https://www.sqlite.org/backup.html 、https://www.sqlite.org/lang_vacuum.html （外部，稳定）
- https://www.postgresql.org/docs/current/app-pgdump.html （外部，稳定）
- https://learn.microsoft.com/windows-server/administration/windows-commands/robocopy （外部，稳定）

### 本地公共模块用法

M06 可登记隔离副本和授权文件的 SHA-256，并对日志副本进行基础脱敏。由调用方保证真实只读和隔离。写入防护、快照和数据库隔离校验仍沿用现有流程。

接口、测试与限制见 [公共模块说明](../../modules/README.md)。

## 变更记录

- 2026-12-15 公开整理：调整引用与示例，保留 V0.2.1 草案及全部验收门槛。仅在授权测试副本中演练；命令中的尖括号须替换为已核对的测试值。技术边界不足时停止对应动作并记录原因。
