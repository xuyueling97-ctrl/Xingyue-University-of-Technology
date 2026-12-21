"""Local structured evidence, basic redaction, hash manifests and comparisons.

Strength of records (never conflate these):
* ordinary log  - an EventLog line; useful for tracing, editable by anyone with file access;
* local hash record - a manifest or evidence digest; detects accidental change, not a
  determined adversary who rewrites both file and digest;
* hash chain (`EventLog(chained=True)`) - detects removal/reordering of earlier lines
  unless the whole chain is rewritten; the chain head must still be published or
  anchored externally to become independent evidence;
* independent evidence - signatures/timestamps/approvals held outside this workspace.
  This module does not create such evidence and does not claim to.
"""

from collections.abc import Mapping
from datetime import datetime, timezone
from hashlib import sha256
import hmac
import json
from math import isfinite
import os
from pathlib import Path
import re
from statistics import median
from threading import RLock


STATUSES = ("PASS", "FAIL", "BLOCKED", "SKIP", "UNVERIFIED")
SOURCE_GRADES = frozenset({"original", "user_report", "summary", "hypothesis", "synthetic", "derived"})
MASK = "[REDACTED]"
_SECRET_FIELDS = (
    r"proxy[-_ ]?authorization|authorization|(?:[a-z0-9]+[_-])*(?:api[-_ ]?key|"
    r"access[-_ ]?token|refresh[-_ ]?token|auth[-_ ]?token|client[-_ ]?secret|"
    r"private[-_ ]?key|password|passwd|credential|secret|token)|"
    r"set[-_ ]?cookie|cookie|user[-_ ]?name|user[-_ ]?id|account[-_ ]?id|email"
)
_KEY = re.compile(r"^(?:" + _SECRET_FIELDS + r")$", re.IGNORECASE)
_PAIR = re.compile(
    r"(?<![\w-])((?:" + _SECRET_FIELDS + r")['\"]?\s*[:=]\s*)"
    r"""("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|(?:Bearer|Basic)\s+\S+|[^\s,;}]+)""",
    re.IGNORECASE,
)
_BARE_AUTH = re.compile(r"\b(Bearer|Basic)\s+[A-Za-z0-9._~+/\-=]+", re.IGNORECASE)
_HOME = re.compile(r"(?:(?:[A-Z]:[\\/]|\\\\[^\\]+\\[^\\]+\\)Users[\\/]|/(?:home|Users)/)"
                   r"""[^\\/\r\n"'<>|:]+""", re.IGNORECASE)
_TOKEN = re.compile(r"\b(?:sk-[A-Za-z0-9_-]{8,}|gh[pousr]_[A-Za-z0-9_]{8,})")
_COOKIE_LINE = re.compile(r"(?im)^(\s*(?:set-)?cookie\s*:\s*).+$")
_URL_CREDENTIALS = re.compile(r"(\b[a-z][a-z0-9+.-]*://)[^/\s@]+:[^/\s@]+@", re.IGNORECASE)


def redact(value, *, identities=()):
    """Mask supported fields and patterns on a copy, including caller-supplied identifiers."""
    identities = tuple(sorted({identity for identity in identities if isinstance(identity, str) and identity},
                              key=len, reverse=True))

    def clean(item):
        if isinstance(item, Path):
            return clean(str(item))
        if isinstance(item, str):
            item = _COOKIE_LINE.sub(lambda match: match[1] + MASK, item)
            item = _PAIR.sub(lambda match: match[1] + MASK, item)
            item = _BARE_AUTH.sub(lambda match: match[1] + " " + MASK, item)
            item = _URL_CREDENTIALS.sub(lambda match: match[1] + MASK + "@", item)
            item = _HOME.sub(MASK, item)
            item = _TOKEN.sub(MASK, item)
            for identity in identities:
                item = re.sub(re.escape(identity), lambda _: MASK, item, flags=re.IGNORECASE)
            return item
        if isinstance(item, Mapping):
            cleaned = {}
            for key, child in item.items():
                name = clean(str(key))
                # Structured objects under a sensitive-sounding key (e.g. an
                # "authorization" verdict layer) are recursed, not blanked; scalar
                # values keep being masked as before.
                if _KEY.fullmatch(str(key)) and not (str(key).lower() == "authorization" and isinstance(child, Mapping) and "status" in child):
                    cleaned[name] = MASK
                else:
                    cleaned[name] = clean(child)
            return cleaned
        if isinstance(item, (tuple, list)):
            return [clean(child) for child in item]
        return item

    return clean(value)


def _status(value):
    if value not in STATUSES:
        raise ValueError("invalid_audit_status")


def _timestamp():
    return datetime.now(timezone.utc).isoformat()


GENESIS = "0" * 64
TRUST_LEVELS = {
    "ordinary_log": "LOCAL_LOG: trace of operations; no tamper evidence",
    "hash_record": "LOCAL_HASH: digest of a file or manifest; detects accidental change only",
    "hash_chain": "LOCAL_CHAIN: append-only seq/prev_hash/entry_hash; detects local edits unless the whole chain is rewritten",
    "independent_evidence": "EXTERNAL: anchor, signature or approval held outside this workspace (not produced here)",
}


class EventLog:
    """Serialize writes within one instance. Use a separate log per writer.

    With ``chained=True`` every event also carries ``seq``, ``prev_hash`` and
    ``entry_hash`` (adapted from the AET-MIN audit log). The chain is verified when
    an existing file is reopened; a broken chain raises ``ValueError`` instead of
    silently appending to corrupt evidence.
    """

    def __init__(self, path=None, *, identities=(), chained=False):
        self.path = Path(path) if path is not None else None
        self.identities = tuple(identities)
        self.chained = bool(chained)
        self._events = []
        self._lock = RLock()
        if self.chained:
            if self.path is None:
                raise ValueError("chained_log_requires_path")
            existing = self._read_file()
            verdict = verify_chain(existing)
            if verdict["status"] == "FAIL":
                raise ValueError("audit_chain_invalid:" + verdict["reason"])
            self._seq = verdict["count"] - 1
            self._last = verdict["last_hash"]

    def _read_file(self):
        if self.path is None or not self.path.exists():
            return []
        events = []
        with self.path.open("r", encoding="utf-8") as stream:
            for number, line in enumerate(stream, 1):
                if line.strip():
                    try:
                        events.append(json.loads(line))
                    except ValueError as error:
                        raise ValueError(f"audit_line_unreadable:{number}") from error
        return events

    @property
    def events(self):
        with self._lock:
            return json.loads(json.dumps(self._events, ensure_ascii=False))

    def emit(self, task_id, action, status, **details):
        _status(status)
        if any(not isinstance(item, str) or not item.strip() for item in (task_id, action)):
            raise ValueError("task_id_and_action_required")
        event = redact({"schema_version": "1.0", "time": _timestamp(), "task_id": task_id,
                        "action": action, "status": status, "details": details}, identities=self.identities)
        with self._lock:
            if self.chained:
                body = {**event, "seq": self._seq + 1, "prev_hash": self._last}
                event = {**body, "entry_hash": sha256(
                    json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                               allow_nan=False).encode("utf-8")).hexdigest()}
            line = json.dumps(event, ensure_ascii=False, allow_nan=False)
            if self.path is not None:
                with self.path.open("a", encoding="utf-8", newline="\n") as stream:
                    stream.write(line + "\n")
                    if self.chained:
                        stream.flush()
                        os.fsync(stream.fileno())
            self._events.append(event)
            if self.chained:
                self._seq, self._last = event["seq"], event["entry_hash"]
        return json.loads(line)


def verify_chain(events):
    """Check seq continuity and entry hashes of a chained event list or log file."""
    if isinstance(events, (str, os.PathLike)):
        path = Path(events)
        try:
            with path.open("r", encoding="utf-8") as stream:
                events = [json.loads(line) for line in stream if line.strip()]
        except (OSError, ValueError) as error:
            return {"status": "FAIL", "count": 0, "last_hash": GENESIS, "reason": f"unreadable:{error}"}
    previous, count = GENESIS, 0
    if not isinstance(events, (list, tuple)):
        return {"status": "FAIL", "reason": "invalid_events", "count": 0, "last_hash": previous}
    for index, event in enumerate(events):
        if not isinstance(event, Mapping):
            return {"status": "FAIL", "count": count, "last_hash": previous, "reason": f"not_an_object:{index}"}
        body = {key: value for key, value in event.items() if key != "entry_hash"}
        if event.get("seq") != index:
            return {"status": "FAIL", "count": count, "last_hash": previous, "reason": f"seq_gap:{index}"}
        if event.get("prev_hash") != previous:
            return {"status": "FAIL", "count": count, "last_hash": previous, "reason": f"prev_hash_mismatch:{index}"}
        try:
            expected = sha256(json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                                         allow_nan=False).encode("utf-8")).hexdigest()
        except (TypeError, ValueError, OverflowError):
            return {"status":"FAIL", "reason":"invalid_event", "last_hash":previous, "count":count}
        if event.get("entry_hash") != expected:
            return {"status": "FAIL", "count": count, "last_hash": previous, "reason": f"entry_hash_mismatch:{index}"}
        previous = expected
        count += 1
    if not count:
        return {"status": "UNVERIFIED", "count": 0, "last_hash": GENESIS, "reason": "empty"}
    return {"status": "PASS", "count": count, "last_hash": previous, "reason": "chain_intact"}


def _file_hash(path):
    digest = sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


DEFAULT_SKIP = (".git", "__pycache__", ".pytest_cache", ".tmp.drivedownload", ".tmp.driveupload")


def build_manifest(root, *, skip=DEFAULT_SKIP, exclude_relative=()):
    """Digest every regular file below ``root`` (source protection and release baseline)."""
    base = Path(root).resolve()
    if not base.is_dir():
        raise ValueError("manifest root must be an existing directory")
    excluded = tuple(Path(item).as_posix().strip("/") for item in exclude_relative)
    files = {}
    for current, directories, names in os.walk(base, followlinks=False):
        directories[:] = sorted(name for name in directories if name not in skip)
        for name in sorted(names):
            path = Path(current) / name
            relative = path.relative_to(base).as_posix()
            if any(relative == item or relative.startswith(item + "/") for item in excluded):
                continue
            if path.is_symlink():
                files[relative] = {"type": "symlink", "target": os.readlink(path), "bytes": 0, "sha256": None}
                continue
            if not path.is_file():
                continue
            try:
                files[relative] = {"type": "file", "bytes": path.stat().st_size, "sha256": _file_hash(path)}
            except OSError:
                files[relative] = {"type": "file", "bytes": None, "sha256": None}
    return {"schema_version": "1.0", "root": str(base), "file_count": len(files),
            "total_bytes": sum(item["bytes"] or 0 for item in files.values()), "files": files}


def verify_manifest(manifest, root=None, *, detect_extra=False, skip=DEFAULT_SKIP):
    """Compare files on disk with a manifest; changed or missing files make it FAIL."""
    base = Path(root if root is not None else (manifest.get("root") or "") if isinstance(manifest, Mapping) else "")
    files = manifest.get("files") if isinstance(manifest, Mapping) else None
    if (not isinstance(files, dict) or not base.is_dir() or (root is None and not manifest.get("root"))
            or any(not isinstance(k, str) or not k or Path(k).anchor or ".." in Path(k).parts for k in files)):
        return {"status": "UNVERIFIED", "reason": "manifest_or_root_unavailable",
                "checked": 0, "changed": [], "missing": [], "extra": []}
    changed, missing = [], []
    for relative, meta in sorted(files.items()):
        path = base / relative
        if not path.parent.resolve().is_relative_to(base.resolve()):
            changed.append(relative)
        elif not path.exists() and not path.is_symlink():
            missing.append(relative)
        elif isinstance(meta, Mapping) and meta.get("type") == "symlink":
            if (not path.is_symlink() or os.readlink(path) != meta.get("target")
                    or meta.get("bytes") != 0 or meta.get("sha256") is not None):
                changed.append(relative)
        else:
            try:
                if (not isinstance(meta, Mapping) or meta.get("type") != "file" or path.is_symlink()
                        or not path.is_file() or type(meta.get("bytes")) is not int
                        or meta["bytes"] != path.stat().st_size or _file_hash(path) != meta.get("sha256")):
                    changed.append(relative)
            except OSError:
                changed.append(relative)
    extra = []
    if detect_extra:
        current = build_manifest(base, skip=skip)["files"]
        extra = sorted(set(current) - set(files))
    status = "FAIL" if changed or missing or extra else "PASS"
    return {"status": status, "reason": "digest_matches" if status == "PASS" else "baseline_differs",
            "checked": len(files), "changed": changed, "missing": missing, "extra": extra}


def compare_manifests(before, after):
    """Added, removed and changed relative paths between two manifests."""
    old = before.get("files", {}) if isinstance(before, Mapping) else {}
    new = after.get("files", {}) if isinstance(after, Mapping) else {}
    def digest(meta):
        return (meta.get("sha256"), meta.get("target")) if isinstance(meta, Mapping) else (meta, None)
    return {"added": sorted(set(new) - set(old)), "removed": sorted(set(old) - set(new)),
            "changed": sorted(key for key in set(old) & set(new) if digest(old[key]) != digest(new[key])),
            "before_count": len(old), "after_count": len(new)}


def register_evidence(evidence_id, path, *, source_grade, source, derived_from=()):
    """Return a local provenance record with a file digest, or BLOCKED if unreadable."""
    if source_grade not in SOURCE_GRADES:
        raise ValueError("invalid_source_grade")
    if any(not isinstance(item, str) or not item.strip() for item in (evidence_id, source)):
        raise ValueError("evidence_id_and_source_required")
    if isinstance(derived_from, str):
        raise ValueError("derived_from_requires_ids")
    parents = list(derived_from)
    if (source_grade == "derived" and not parents) or any(
            not isinstance(item, str) or not item.strip() or item == evidence_id for item in parents):
        raise ValueError("invalid_evidence_parent")
    target = Path(path)
    if not target.is_absolute():
        raise ValueError("evidence path must be absolute")
    record = {"evidence_id": evidence_id, "path": str(target), "source_grade": source_grade,
              "source": source, "derived_from": parents, "time": _timestamp()}
    try:
        return {**record, "status": "PASS", "sha256": _file_hash(target)}
    except (OSError, ValueError):
        return {**record, "status": "BLOCKED", "reason": "evidence_unreadable", "sha256": None}


def verify_evidence(record):
    expected = record.get("sha256")
    if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
        return {"status": "UNVERIFIED", "reason": "baseline_digest_unavailable"}
    try:
        actual = _file_hash(record["path"])
    except (OSError, ValueError, KeyError, TypeError):
        return {"status": "BLOCKED", "reason": "evidence_unreadable"}
    return {"status": "PASS" if actual == expected else "FAIL",
            "reason": "digest_matches" if actual == expected else "digest_changed", "sha256": actual}


def compare_samples(before, after, *, unit, precision=2):
    groups = (list(before) if before is not None else [], list(after) if after is not None else [])
    result = {"unit": unit, "before_count": len(groups[0]), "after_count": len(groups[1]),
              "before_median": None, "after_median": None, "delta": None}
    if not all(groups) or any(value is None for group in groups for value in group):
        return {**result, "status": "UNVERIFIED", "reason": "samples_missing"}
    if any(type(value) not in (float, int) or not isfinite(value) for group in groups for value in group):
        return {**result, "status": "FAIL", "reason": "invalid_sample"}
    first, second = map(median, groups)
    return {**result, "status": "PASS", "before_median": first, "after_median": second,
            "delta": round(second - first, precision)}


def summarize(events):
    counts = dict.fromkeys(STATUSES, 0)
    for event in events:
        status = event.get("status")
        _status(status)
        counts[status] += 1
    return {"total": sum(counts.values()), "counts": counts}


class OperationJournal:
    """Single-owner journal. The host must retain and authenticate the latest head out of band."""
    def __init__(self, directory, pin, task):
        self.directory, self.pin, self.task = directory, pin, task

    def _path(self, index, suffix):
        from .environment import exact_path
        return exact_path(self.directory.parent, "ledger/%06d.%s" % (index, suffix))

    @staticmethod
    def _encode(payload):
        import json
        return json.dumps(payload, sort_keys=True, separators=(",",":"), allow_nan=False,
                          ensure_ascii=False).encode("utf8")

    @staticmethod
    def _hash(data):
        from hashlib import sha256
        return sha256(data).hexdigest()

    def _store(self, path, payload):
        import os
        from .environment import verify_open_file
        data = self._encode(payload)
        with path.open("x+b") as out:
            identity = verify_open_file(out, path)
            if out.write(data) != len(data):
                raise OSError("audit_short_write")
            out.flush()
            os.fsync(out.fileno())
            verify_open_file(out, path, identity)
            out.seek(0)
            if out.read() != data:
                raise OSError("audit_readback_failed")

    def checkpoint(self, count, head):
        return dict(task=self.task, pin=self.pin, count=count, head=head)

    def verify_pairs(self, pairs, anchor):
        """Pure verification also supports immutable evidence supplied in memory."""
        import json
        if (not isinstance(anchor,dict) or type(anchor.get("count")) is not int
                or anchor["count"] != len(pairs)):
            raise ValueError("tail_missing_or_count_mismatch")
        previous, ids = [], set()
        head = "0"*64
        for i,(raw,receipt) in enumerate(pairs):
            intent, result = json.loads(raw), json.loads(receipt)
            if (raw != self._encode(intent) or receipt != self._encode(result)
                    or intent["previous"] != head or intent["pin"] != self.pin
                    or intent["task"] != self.task or intent["index"] != i
                    or intent["operation_id"] in ids or not intent["operation_id"]
                    or result["intent_digest"] != self._hash(raw)
                    or result["after"] != intent["expected"]
                    or any(result[k] != intent[k] for k in
                           ("operation_id","index","target","stage","start","deadline","reserved"))
                    or not intent["start"] <= intent["reserved"] <= result["finished"] < intent["deadline"]
                    or result["elapsed"] != result["finished"] - result["start"]
                    or result["remaining"] != result["deadline"] - result["finished"]):
                raise ValueError("journal_mismatch")
            ids.add(intent["operation_id"])
            head = self._hash(receipt)
            previous.append(result)
        if anchor != self.checkpoint(len(pairs), head):
            raise ValueError("independent_head_mismatch")
        return previous

    def replay(self, anchor):
        entries = {p.name for p in self.directory.iterdir()}
        if len(entries) % 2:
            raise ValueError("unsettled_operation")
        expected = {"%06d.%s" % (i,k) for i in range(len(entries)//2) for k in ("intent","result")}
        if entries != expected:
            raise ValueError("journal_sequence")
        pairs = [(self._path(i,"intent").read_bytes(), self._path(i,"result").read_bytes())
                 for i in range(len(entries)//2)]
        return self.verify_pairs(pairs, anchor)

    def begin(self, lease, plan, before, anchor):
        import uuid
        if len(self.replay(anchor)) != lease["index"]:
            raise ValueError("history_changed")
        intent = dict(lease, task=self.task, pin=self.pin, operation_id=uuid.uuid4().hex,
                      previous=anchor["head"], stage=plan["stage"], operation=plan["operation"],
                      target=plan["target"], ref=plan["record"]["authorization_ref"],
                      before=before, expected=plan["sha256"])
        self._store(self._path(lease["index"], "intent"), intent)
        return intent

    def commit(self, intent, after, settlement):
        raw = self._path(intent["index"], "intent").read_bytes()
        if raw != self._encode(intent) or after != intent["expected"]:
            raise ValueError("intent_changed")
        result = dict(settlement, operation_id=intent["operation_id"], target=intent["target"],
                      after=after, stage=intent["stage"], intent_digest=self._hash(raw))
        self._store(self._path(intent["index"], "result"), result)
        return result, self.checkpoint(intent["index"]+1, self._hash(self._encode(result)))
