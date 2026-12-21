# 示例：运行 V0.3 骨架自检（L0）、单元测试（L1）与真实入口（L2）

> 状态：使用示例（对应 `docs/acceptance-spec.md` 的 L0/L1/L2 分级）。以下输出为格式示意，实际数值以运行时刻为准。

## 1. 前置条件

- Windows + Git Bash（或任意带终端的系统），Python 3.10+，命令为 `python`，无需安装任何依赖。

## 2. 运行骨架自检（L0）

在工程根目录执行：

```bash
python -B verification/check_toolkit.py
# 或显式指定目录：
python -B verification/check_toolkit.py --root D:/path/to/another-checkout
```

输出形如：

```text
[OK] C01 根目录必需文件齐全
[OK] C02 必需目录齐全
...
[OK] C13 无缓存/探针残留
SUMMARY: PASS=13 FAIL=0 WARN=0
```

## 3. 运行单元测试（L1）与真实入口（L2）

```bash
python -B -m unittest discover -s tests -p "test_*.py"
python -B verification/l2_real_entry.py
```

末行分别形如 `Ran 88 tests` / `OK (skipped=1)` 与 `SUMMARY: PASS=15 FAIL=0 TOTAL=15`。

## 4. 如何解读结果与退出码

| 输出 | 含义 | 处理 |
|---|---|---|
| L0 `FAIL=0` 且退出码 `0` | 骨架与一致性通过 | 可进入 L1/L2；仍不代表真实环境验收通过（P1） |
| L0 `FAIL>0` 且退出码 `1` | 有检查项未通过 | 按 FAIL 行的具体原因修复后重跑（P5） |
| L1 `OK` / `FAILED` | 单元测试通过/失败 | `FAILED` 需修复；`skipped` 需在报告中如实登记原因 |
| L2 `FAIL=0` 且退出码 `0` | 真实 CLI 入口通过 | 只覆盖本机环境；L3 独立验收仍未执行 |

Git Bash 中读取退出码：执行后运行 `echo $?`。

## 5. 注意

- 检查项与判定规则以 `docs/acceptance-spec.md` 为准；
- L0/L1/L2 全绿不等于独立验收通过；独立验收由非施工方执行；
- 异常按三段式（现象 / 具体原因 / 后续操作指引，P5）记录进报告。
