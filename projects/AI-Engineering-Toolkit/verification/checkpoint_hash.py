# -*- coding: utf-8 -*-
"""AET V0.43：交接检查点 SHA-256 登记与自动核验（CLOSE-01 最小安全补正版，仅标准库）。

用法:
  python -B verification/checkpoint_hash.py register --name <编号> --root <项目根> --files <相对路径>...
  python -B verification/checkpoint_hash.py verify   --name <编号> --root <项目根>

安全规则（RC-F01 / F01-01—10；FRV-05 / FRV-06 最小安全补正）：
  - 检查点名称仅允许 [A-Za-z0-9][A-Za-z0-9._-]{0,63}，禁止绝对路径、路径分隔符、父目录跳转及非法字符；
  - 根目录在 resolve 前逐组件检查原始路径，拒绝符号链接、Windows reparse point/目录联接点；
  - 不使用 os.replace 覆盖回退：仅 os.link 原子不覆盖创建成功方可视为登记成功，否则失败关闭；
  - 登记与验证共用同一路径安全规则；清单输出位置执行真实路径边界核验；
  - 拒绝符号链接、Windows 目录联接点（reparse point）及任何导致越界的路径结构；
  - 临时文件使用 tempfile.mkstemp 安全唯一名称，失败时清理，不遗留越界或不完整正式清单；
  - 默认禁止覆盖已有检查点清单；结束标记须唯一且位于最后一行。

退出码（统一约定）：
  0 = 登记成功 / 指纹一致；
  1 = 参数错误、名称或路径被拒绝、清单损坏、指纹不一致、清单已存在；
  2 = 环境写入或读取失败（权限不足等，不作为成功返回）。

局限：仅证明此刻内容一致性，不证明历史顺序，不防同权限篡改，不替代 Git 提交语义；
      不提供操作系统级沙箱，无法完全消除并发路径替换与 TOCTOU 风险。
"""
import argparse
import hashlib
import os
import re
import stat
import sys
import tempfile
from pathlib import Path

END_MARK = "<!-- CHECKPOINT-END -->"
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
REPARSE_ATTR = 0x400  # Windows FILE_ATTRIBUTE_REPARSE_POINT

EXIT_OK = 0
EXIT_REJECTED = 1
EXIT_IO = 2


class CheckpointError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def is_link_or_reparse(path):
    """检测符号链接及 Windows 目录联接点/重解析点（使用 lstat，不解引用）。"""
    try:
        st = os.lstat(path)
    except OSError:
        return False
    if stat.S_ISLNK(st.st_mode):
        return True
    attrs = getattr(st, "st_file_attributes", 0)
    return bool(attrs & REPARSE_ATTR)


def ensure_no_links_self(path):
    if is_link_or_reparse(path):
        raise CheckpointError(EXIT_REJECTED, f"link/reparse point rejected: {path}")


def ensure_no_links_raw_components(path):
    """FRV-06：在 resolve 之前对原始路径逐级 lstat，拒绝任何链接/重解析点组件。"""
    p = Path(os.path.abspath(str(path)))
    chain = [p, *p.parents]
    for item in reversed(chain):
        # 跳过盘符根（如 C:\\），其 lstat 不代表用户创建的链接
        if len(item.parts) <= 1:
            continue
        if is_link_or_reparse(item):
            raise CheckpointError(EXIT_REJECTED, f"raw path link/reparse point rejected: {item}")


def ensure_no_links(root, target):
    """从 root 到 target 的每一级路径组件均不得为符号链接或重解析点。"""
    try:
        rel = target.relative_to(root)
    except ValueError:
        raise CheckpointError(EXIT_REJECTED, f"out of root: {target}")
    ensure_no_links_self(root)
    cur = root
    for part in rel.parts:
        cur = cur / part
        if is_link_or_reparse(cur):
            raise CheckpointError(EXIT_REJECTED, f"link/reparse point rejected: {cur.relative_to(root).as_posix()}")


def validate_name(name):
    if not isinstance(name, str) or not NAME_RE.fullmatch(name) or ".." in name:
        raise CheckpointError(EXIT_REJECTED, f"unsafe checkpoint name: {name!r}")
    return name


def safe_manifest_path(root, name):
    """登记与验证一致的清单路径安全规则。"""
    validate_name(name)
    checkpoints = root / "checkpoints"
    ensure_no_links(root, checkpoints)
    real_root = os.path.realpath(root)
    real_dir = os.path.realpath(checkpoints)
    if os.path.commonpath([real_root, real_dir]) != real_root:
        raise CheckpointError(EXIT_REJECTED, f"checkpoints dir outside root: {checkpoints}")
    target = checkpoints / (name + ".sha256")
    if os.path.lexists(target):
        ensure_no_links(root, target)
    real_target = os.path.realpath(target)
    if os.path.commonpath([real_root, real_target]) != real_root:
        raise CheckpointError(EXIT_REJECTED, f"manifest outside root: {target}")
    return target


def safe_file_path(root, rel):
    """待登记/核验文件的安全路径规则：仅允许根内相对路径且无链接结构。"""
    if not isinstance(rel, str) or not rel or os.path.isabs(rel):
        raise CheckpointError(EXIT_REJECTED, f"invalid relative path: {rel!r}")
    p = Path(rel)
    if ".." in p.parts or "." in p.parts:
        raise CheckpointError(EXIT_REJECTED, f"path component rejected: {rel}")
    candidate = root.joinpath(*p.parts)
    ensure_no_links(root, candidate)
    real_root = os.path.realpath(root)
    real_file = os.path.realpath(candidate)
    if os.path.commonpath([real_root, real_file]) != real_root:
        raise CheckpointError(EXIT_REJECTED, f"out of root: {rel}")
    if not candidate.is_file() or is_link_or_reparse(candidate):
        raise CheckpointError(EXIT_REJECTED, f"not a regular file or link rejected: {rel}")
    return candidate


def sha256_file(path):
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_write_manifest(target, text):
    """安全唯一临时文件 + 默认禁止覆盖 + 失败清理。"""
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise CheckpointError(EXIT_IO, f"cannot create checkpoints dir: {exc}")
    ensure_no_links(target.parent.parent, target.parent)
    if os.path.lexists(target):
        raise CheckpointError(EXIT_REJECTED, f"checkpoint already exists (overwrite refused): {target.name}")
    fd, tmp_name = tempfile.mkstemp(prefix="." + target.stem + ".", suffix=".tmp", dir=str(target.parent))
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        if os.path.lexists(target):
            raise CheckpointError(EXIT_REJECTED, f"checkpoint already exists (overwrite refused): {target.name}")
        try:
            os.link(tmp, target)  # FRV-05：仅原子不覆盖创建；不支持/失败即关闭
        except (OSError, AttributeError) as exc:
            raise CheckpointError(EXIT_IO, f"atomic no-overwrite link failed (fail-closed, no os.replace fallback): {exc}")
    except CheckpointError:
        raise
    except OSError as exc:
        raise CheckpointError(EXIT_IO, f"write failed: {exc}")
    finally:
        try:
            if os.path.lexists(tmp):
                tmp.unlink()
        except OSError:
            pass


def parse_manifest(text):
    lines = text.splitlines()
    if not lines or lines[-1].strip() != END_MARK:
        raise CheckpointError(EXIT_REJECTED, "CHECKPOINT-END marker missing or not last line (partial write)")
    if lines.count(END_MARK) != 1:
        raise CheckpointError(EXIT_REJECTED, "duplicate CHECKPOINT-END marker")
    rows = [ln for ln in lines[:-1] if ln.strip()]
    if not rows:
        raise CheckpointError(EXIT_REJECTED, "empty_manifest")
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description="AET checkpoint SHA-256 register / verify (safe)")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("register", "verify"):
        p = sub.add_parser(name)
        p.add_argument("--name", required=True, help="checkpoint id: [A-Za-z0-9][A-Za-z0-9._-]{0,63}")
        p.add_argument("--root", type=Path, required=True)
        if name == "register":
            p.add_argument("--files", nargs="+", required=True)
    args = parser.parse_args(argv)
    try:
        ensure_no_links_raw_components(args.root)  # FRV-06：先检查原始路径组件再 resolve
        root = args.root.resolve()
        ensure_no_links_self(root)
        target = safe_manifest_path(root, args.name)
        if args.cmd == "register":
            lines = []
            for rel in args.files:
                f = safe_file_path(root, rel)
                lines.append(f"{sha256_file(f)}  {rel}")
            safe_write_manifest(target, "\n".join(lines) + "\n" + END_MARK + "\n")
            print(f"[OK] registered {len(lines)} files -> {target.relative_to(root).as_posix()}")
            return EXIT_OK
        if not target.is_file():
            raise CheckpointError(EXIT_REJECTED, f"manifest missing: {target.name}")
        try:
            text = target.read_text(encoding="utf-8")
        except OSError as exc:
            raise CheckpointError(EXIT_IO, f"read failed: {exc}")
        rows = parse_manifest(text)
        bad = []
        for row in rows:
            parts = row.split("  ", 1)
            if len(parts) != 2:
                bad.append(f"malformed:{row}")
                continue
            digest, rel = parts
            try:
                f = safe_file_path(root, rel)
            except CheckpointError:
                bad.append(f"unsafe_or_missing:{rel}")
                continue
            if sha256_file(f) != digest:
                bad.append(f"hash_mismatch:{rel}")
        if bad:
            print("[FAIL] " + "; ".join(bad))
            return EXIT_REJECTED
        print(f"[OK] verified {len(rows)} files, end marker present")
        return EXIT_OK
    except CheckpointError as exc:
        print(f"[FAIL] {exc}")
        return exc.code
    except OSError as exc:
        print(f"[FAIL] io error: {exc}")
        return EXIT_IO


if __name__ == "__main__":
    sys.exit(main())
