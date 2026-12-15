"""Local structured evidence, basic redaction and quantitative comparisons."""

from collections.abc import Mapping
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import isfinite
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
            return {clean(str(key)): MASK if _KEY.fullmatch(str(key)) else clean(child)
                    for key, child in item.items()}
        if isinstance(item, (tuple, list)):
            return [clean(child) for child in item]
        return item

    return clean(value)


def _status(value):
    if value not in STATUSES:
        raise ValueError("invalid_audit_status")


def _timestamp():
    return datetime.now(timezone.utc).isoformat()


class EventLog:
    """Serialize writes within one instance. Use a separate log per writer."""

    def __init__(self, path=None, *, identities=()):
        self.path = Path(path) if path is not None else None
        self.identities = tuple(identities)
        self._events = []
        self._lock = RLock()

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
        line = json.dumps(event, ensure_ascii=False, allow_nan=False)
        with self._lock:
            if self.path is not None:
                with self.path.open("a", encoding="utf-8", newline="\n") as stream:
                    stream.write(line + "\n")
            self._events.append(event)
        return json.loads(line)


def _file_hash(path):
    digest = sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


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
