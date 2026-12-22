"""Environment safety checks for paths, text, provider parameters, and processes."""

from __future__ import annotations

import ctypes
import math
import os
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence


ERROR_CATEGORIES = ("deterministic", "transient", "unknown")
MODEL_STATUSES = ("VALID", "UNKNOWN", "INVALID")
PROVIDER_RISK_DIMENSIONS = (
    "model_identity",
    "protocol_compatibility",
    "stability",
    "data_security",
    "parameter_support",
    "measurement_scope",
    "cost_attribution",
)

_WINDOWS_DRIVE = re.compile(r"^[A-Za-z]:[\\/]")
_WINDOWS_DEVICE_PREFIXES = ("\\\\?\\", "\\\\.\\", "\\??\\")
_INVALID_CHARS = frozenset('<>:"|?*')
_ERROR_CODE = r"(?:\bstatus(?:_code|code)?\b\s*[:=#]?\s*|\bhttp(?:/\d(?:\.\d)?)?\b\s*|\berror(?:_code|code)?\b\s*[:=#]?\s*)"


def _failure(reason: str, *, code: str = "invalid_input", guidance: Sequence[str] = (),
             evidence: Mapping[str, Any] | None = None, **values: Any) -> dict[str, Any]:
    result = {
        "ok": False,
        "reason": reason,
        "code": code,
        "guidance": list(guidance),
        "evidence": dict(evidence or {}),
    }
    result.update(values)
    return result


def _path_input(value: str | os.PathLike[str]) -> tuple[Path | None, str, str]:
    if isinstance(value, Path):
        return value, str(value), "path"
    if isinstance(value, (str, os.PathLike)):
        try:
            raw = os.fspath(value)
        except TypeError:
            return None, "", "path"
        if isinstance(raw, bytes):
            try:
                text = raw.decode("utf-8", errors="strict")
            except UnicodeDecodeError:
                return None, "", "bytes"
            return Path(text), text, "bytes"
        return Path(raw), raw, "path"
    return None, "", "path"


def _validate_windows_path(text: str, *, posix: bool) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    if "\x00" in text:
        reasons.append("null_character")
    if not text.strip():
        reasons.append("empty_path")
    if any(ord(char) < 32 for char in text):
        reasons.append("control_character")
    if text.replace("/", "\\").startswith(_WINDOWS_DEVICE_PREFIXES):
        reasons.append("device_path")
    has_drive = bool(_WINDOWS_DRIVE.match(text))
    if re.match(r"^[A-Za-z]:", text) and not has_drive:
        if not text.startswith(("//", "\\\\")):
            reasons.append("invalid_drive_path")
    elif posix and len(text) >= 2 and text[1] == ":":
        reasons.append("invalid_drive_path")
    if not posix and not has_drive:
        if not text.startswith(("\\\\", "//")):
            reasons.append("not_absolute")
    drive_root_only = bool(re.match(r"^[A-Za-z]:[\\/]$", text))
    for index, char in enumerate(text):
        if char in _INVALID_CHARS:
            if char == ":" and has_drive and index == 1:
                continue
            reasons.append("invalid_character")
            break
    if not drive_root_only:
        for part in re.split(r"[\\/]", text):
            if not part or part in (".", ".."):
                continue
            if part.endswith((".", " ")):
                reasons.append("trailing_dot_or_space")
                break
            stem = part.split(".", 1)[0].rstrip().upper()
            if (stem in {"CON", "PRN", "AUX", "NUL", "CLOCK$", "CONIN$", "CONOUT$"}
                    or re.fullmatch(r"(?:COM|LPT)[1-9¹²³]", stem)):
                reasons.append("reserved_name")
                break
    return not reasons, list(dict.fromkeys(reasons))


def _check_path_syntax(path, expected=None, *, local_only=False):
    target, text, source = _path_input(path)
    evidence: dict[str, Any] = {"source": source, "path": text}
    if target is None:
        return _failure("invalid_path_type", evidence=evidence, path=None, usable_path=None)
    if expected not in {None, "file", "dir"}:
        return _failure("invalid_expected_type", code="invalid_operation",
                        guidance=["Use expected='file' or expected='dir'."],
                        evidence=evidence, path=target, usable_path=None)
    if not text:
        return _failure("empty_path", evidence=evidence, path=target, usable_path=None)
    if "\ufffd" in text:
        evidence["path_reasons"] = ["damaged_unicode"]
        return _failure("damaged_unicode", code="invalid_encoding",
                        guidance=["Recover the original path bytes and decode them strictly."],
                        evidence=evidence, path=target, usable_path=None)
    valid, reasons = _validate_windows_path(text, posix=os.name != "nt")
    if local_only and os.name == "nt" and target.drive.startswith("\\\\"):
        valid = False
        reasons.append("nonlocal_path")
    if not valid:
        evidence["path_reasons"] = reasons
        return _failure("invalid_windows_path", code="invalid_path",
                        guidance=["Supply an absolute Windows path without devices, reserved "
                                  "names, control characters, or trailing dots/spaces."],
                        evidence=evidence, path=target, usable_path=None)
    try:
        resolved = target.absolute()
    except (OSError, ValueError):
        return _failure("invalid_path", code="invalid_path",
                        guidance=["Supply a path that can be made absolute."],
                        evidence=evidence, path=target, usable_path=None)
    evidence["absolute_path"] = str(resolved)
    return {"ok": True, "path": target, "absolute_path": resolved, "evidence": evidence}


def check_path(path: str | os.PathLike[str], *, must_exist: bool = False,
               expected: str | None = None) -> dict[str, Any]:
    """Validate a path and return a reusable Path object when it is usable."""
    syntax = _check_path_syntax(path, expected, local_only=True)
    if not syntax["ok"]:
        return syntax
    target, resolved, evidence = syntax["path"], syntax["absolute_path"], syntax["evidence"]
    try:
        exists = resolved.exists()
        is_file = resolved.is_file() if exists else False
        is_dir = resolved.is_dir() if exists else False
    except (OSError, ValueError) as exc:
        evidence["error_type"] = type(exc).__name__
        return _failure("path_access_error", code="permission_or_io",
                        guidance=["Check permissions and storage, then retry once."],
                        evidence=evidence, path=target, usable_path=None)
    if must_exist and not exists:
        return _failure("path_not_found", code="not_found",
                        guidance=["Create the target or select an existing path."],
                        evidence=evidence, path=target, usable_path=None)
    if expected == "file" and exists and not is_file:
        return _failure("not_a_file", code="wrong_type",
                        guidance=["Select a regular file."],
                        evidence=evidence, path=target, usable_path=None)
    if expected == "dir" and exists and not is_dir:
        return _failure("not_a_directory", code="wrong_type",
                        guidance=["Select a directory."],
                        evidence=evidence, path=target, usable_path=None)
    return {
        "ok": True,
        "reason": "available" if exists else "not_checked",
        "code": "ok",
        "guidance": [],
        "evidence": evidence,
        "path": target,
        "usable_path": target,
        "exists": exists,
        "kind": "dir" if is_dir else "file" if is_file else None if exists else "unknown",
    }


def decode_text(data: bytes | bytearray | memoryview, *, encoding: str = "utf-8") -> dict[str, Any]:
    """Strictly decode bytes and verify a lossless UTF-8 round trip."""
    if not isinstance(data, (bytes, bytearray, memoryview)):
        return _failure("decode_requires_bytes", code="invalid_encoding",
                        guidance=["Pass the original bytes from the file or command output."],
                        text=None, data=None)
    raw = bytes(data)
    evidence: dict[str, Any] = {
        "encoding": encoding,
        "bytes": len(raw),
        "round_trip": False,
        "nul_bytes": raw.count(b"\x00"),
        "literal_replacement_characters": raw.count("\ufffd".encode("utf-8")),
    }
    try:
        text = raw.decode(encoding, errors="strict")
        encoded = text.encode(encoding, errors="strict")
    except (LookupError, UnicodeError) as exc:
        evidence["error_type"] = type(exc).__name__
        return _failure("invalid_text_encoding", code="invalid_encoding",
                        guidance=["Provide text in the declared encoding or recover the original bytes."],
                        evidence=evidence, text=None, data=None)
    evidence["round_trip"] = encoded == raw
    if encoded != raw:
        return _failure("encoding_round_trip_mismatch", code="invalid_encoding",
                        guidance=["Treat the text as damaged and recover from the original bytes."],
                        evidence=evidence, text=None, data=None)
    try:
        utf8 = text.encode("utf-8", errors="strict").decode("utf-8", errors="strict")
    except UnicodeError:
        return _failure("utf8_round_trip_failed", code="invalid_encoding",
                        guidance=["Preserve the raw bytes and report the encoding failure."],
                        evidence=evidence, text=None, data=None)
    if utf8 != text or "\ufffd" in text or "\x00" in text:
        reason = "nul_text" if "\x00" in text else "damaged_text"
        return _failure(reason, code="invalid_encoding",
                        guidance=["Do not reuse damaged text as a path or identifier."],
                        evidence=evidence, text=None, data=None)
    evidence["utf8_round_trip"] = True
    return {
        "ok": True,
        "reason": "decoded",
        "code": "ok",
        "guidance": [],
        "evidence": evidence,
        "text": text,
        "data": raw,
    }


def _limit_value(profile: Mapping[str, Any], key: str) -> tuple[bool, int | None, str | None]:
    present = key in profile
    value = profile.get(key)
    if isinstance(value, bool):
        return present, None, "boolean_limit"
    if isinstance(value, int):
        return present, value, None if value > 0 else "non_positive_limit"
    return present, None, "invalid_limit"


def _text_scalar(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _route_key(provider: str, model: str, endpoint: str) -> str:
    return f"{provider.casefold()}|{model.casefold()}|{endpoint}"


def _param_spec(provider: str, model: str, endpoint: str,
                param_profile: Mapping[str, Mapping[str, Any]] | None
                ) -> tuple[Mapping[str, Any] | None, str]:
    if not isinstance(param_profile, Mapping):
        return None, "profile_missing"
    exact = _route_key(provider, model, endpoint)
    for key, profile in param_profile.items():
        if not isinstance(key, str) or not isinstance(profile, Mapping):
            continue
        parts = key.split("|")
        if len(parts) == 3 and _route_key(*(part.strip() for part in parts)) == exact:
            return profile, "exact"
    models = param_profile.get("models")
    if isinstance(models, Mapping):
        provider_profiles = models.get(provider, {})
        if isinstance(provider_profiles, Mapping):
            model_profile = provider_profiles.get(model, {})
            if isinstance(model_profile, Mapping):
                endpoints = model_profile.get("endpoints")
                if isinstance(endpoints, Mapping) and isinstance(endpoints.get(endpoint), Mapping):
                    return endpoints[endpoint], "exact"
    return None, "profile_missing"


def validate_model_params(params: Mapping[str, Any], *, provider: str, model: str,
                          endpoint: str, param_profile: Mapping[str, Mapping[str, Any]] | None
                          ) -> dict[str, Any]:
    """Validate requested parameters only from evidence for this exact route."""
    route = {"provider": provider, "model": model, "endpoint": endpoint}
    if (not isinstance(params, Mapping) or not all(_text_scalar(value)
                                                    for value in (provider, model, endpoint))):
        return _failure("invalid_validation_input",
                        evidence={"route": route}, validation="INVALID",
                        status="INVALID", states={}, limits={}, sources={},
                        problems=["provider/model/endpoint must be non-empty"])
    profile, scope = _param_spec(provider, model, endpoint, param_profile)
    problems: list[str] = []
    states: dict[str, str] = {}
    limits: dict[str, int] = {}
    sources: dict[str, Any] = {}
    for name, value in params.items():
        if not isinstance(name, str) or not name:
            states["parameter_name"] = "INVALID"
            problems.append("invalid_parameter_name")
            continue
        if name not in ("max_tokens", "max_output_tokens", "max_completion_tokens"):
            states[name] = "UNKNOWN"
            continue
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            states[name] = "INVALID"
            problems.append(f"invalid:{name}")
            continue
        if profile is None:
            states[name] = "UNKNOWN"
            continue
        present, limit, problem = _limit_value(profile, name)
        if problem:
            states[name] = "UNKNOWN" if problem == "invalid_limit" else "INVALID"
            problems.append(f"{problem}:{name}")
            continue
        if not present:
            states[name] = "UNKNOWN"
            continue
        limits[name] = int(limit)
        sources[name] = "profile"
        if value > int(limit):
            states[name] = "INVALID"
            problems.append(f"limit_exceeded:{name}:{value}>{limit}")
        else:
            states[name] = "VALID"
    evidence_id = profile.get("evidence_id") if profile is not None else None
    if not _text_scalar(evidence_id):
        states["evidence"] = "UNKNOWN"
        problems.append("evidence_required")
    if "INVALID" in states.values():
        validation = "INVALID"
    elif not states or "UNKNOWN" in states.values():
        validation = "UNKNOWN"
    else:
        validation = "VALID"
    return {
        "ok": validation == "VALID",
        "validation": validation,
        "status": validation,
        "reason": problems[0] if problems else "evidence_missing" if validation == "UNKNOWN" else "within_evidence",
        "code": "invalid_model_params" if validation == "INVALID" else "unknown" if validation == "UNKNOWN" else "ok",
        "guidance": (["Use limits verified for this provider, model, and endpoint."]
                     if validation == "INVALID" else
                     ["Record a verified evidence_id and limit for this route before relying on it."]
                     if validation == "UNKNOWN" else []),
        "evidence": {"route": route, "profile_scope": scope, "evidence_id": evidence_id},
        "states": states,
        "limits": limits,
        "sources": sources,
        "problems": problems,
    }


def _status_number(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def classify_error(error: Any, *, status_code: int | str | None = None) -> dict[str, Any]:
    """Map an exception, text, or structured error into a stable retry category."""
    if isinstance(error, BaseException):
        detail = str(error)
        evidence: dict[str, Any] = {"exception_type": type(error).__name__}
    elif isinstance(error, str):
        detail = error
        evidence = {"source": "text"}
    elif isinstance(error, Mapping):
        status_code = error.get("status_code", error.get("status", status_code))
        detail = " ".join(str(error.get(key, "")) for key in ("message", "error", "detail", "reason"))
        evidence = {"source": "mapping"}
    else:
        detail = repr(error)
        evidence = {"value_type": type(error).__name__}
    code = _status_number(status_code)
    lowered = detail.casefold()
    if code is None:
        match = re.search(_ERROR_CODE + r"([45]\d{2})\b", detail, re.IGNORECASE)
        if match is not None:
            code = int(match[1])
    if code == 408:
        category, reason = "transient", "request_timeout"
    elif code == 429:
        category, reason = "transient", "rate_limited"
    elif code is not None and 500 <= code <= 599:
        category, reason = "transient", "server_error"
    elif code is not None and 400 <= code <= 499:
        category, reason = "deterministic", "invalid_request"
    elif isinstance(error, UnicodeError) or any(token in lowered for token in
                                                ("encoding", "decode", "utf-8", "unicode")):
        category, reason = "deterministic", "encoding_error"
    elif isinstance(error, (FileNotFoundError, NotADirectoryError)) or any(
            token in lowered for token in ("pathnotfound", "path not found", "no such file",
                                             "not a directory", "invalid path", "invalidpath",
                                             "bad path", "not exist")):
        category, reason = "deterministic", "path_error"
    elif any(token in lowered for token in ("max_tokens", "max token", "invalid parameter",
                                             "invalid argument", "parameter validation",
                                             "unsupported parameter", "unknown parameter")):
        category, reason = "deterministic", "invalid_params"
    elif isinstance(error, (TimeoutError, ConnectionError)) or any(
            token in lowered for token in ("timeout", "timed out", "connection reset",
                                           "connection aborted", "temporar", "unavailable")):
        category, reason = "transient", "transient_network"
    else:
        category, reason = "unknown", "unclassified"
    return {
        "category": category,
        "kind": category,
        "reason": reason,
        "retryable": category == "transient",
        "status_code": code,
        "evidence": evidence,
    }


def provider_risk_template(provider: str, endpoint: str) -> dict[str, Any]:
    """Create an explicitly unverified provider risk registration."""
    if not all(_text_scalar(value) for value in (provider, endpoint)):
        raise ValueError("provider and endpoint must be non-empty strings")
    registration: dict[str, Any] = {
        "provider": provider,
        "endpoint": endpoint,
        "evidence": {},
        "verified_at": None,
    }
    registration.update({dimension: "UNKNOWN" for dimension in PROVIDER_RISK_DIMENSIONS})
    return registration


def register_provider_risk(registration: Mapping[str, Any]) -> dict[str, Any]:
    """Normalize a risk registration without promoting missing evidence to pass."""
    if not isinstance(registration, Mapping) or not all(
            _text_scalar(registration.get(key)) for key in ("provider", "endpoint")):
        raise ValueError("registration requires provider and endpoint")
    result = provider_risk_template(registration["provider"], registration["endpoint"])
    evidence = registration.get("evidence", {})
    evidence = dict(evidence) if isinstance(evidence, Mapping) else {}
    for dimension in PROVIDER_RISK_DIMENSIONS:
        value = registration.get(dimension, "UNKNOWN")
        if isinstance(value, bool):
            raise ValueError(f"{dimension} must be a status or evidence note, not bool")
        if isinstance(value, str) and value.casefold() in {"pass", "verified", "confirmed"} and not evidence.get(dimension):
            value = "UNKNOWN"
        result[dimension] = value if _text_scalar(value) else "UNKNOWN"
    result["evidence"] = evidence
    result["verified_at"] = registration.get("verified_at")
    return result


_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_SYNCHRONIZE = 0x00100000
_WAIT_OBJECT_0 = 0x00000000
_WAIT_TIMEOUT = 0x00000102
_ERROR_INVALID_PARAMETER = 87
_ERROR_ACCESS_DENIED = 5
_FILETIME_UNIX_OFFSET = 116_444_736_000_000_000
_MAX_DWORD = 0xFFFFFFFF


class _FileTime(ctypes.Structure):
    _fields_ = [("low", ctypes.c_uint32), ("high", ctypes.c_uint32)]

    def as_100ns(self) -> int:
        return (int(self.high) << 32) | int(self.low)


def _parse_datetime(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        result = value
    elif isinstance(value, str) and value.strip():
        text = value.strip()
        if text.startswith("/Date(") and text.endswith(")/"):
            text = text[6:-2]
        if text.endswith(("Z", "z")):
            text = text[:-1] + "+00:00"
        try:
            result = datetime.fromisoformat(text)
        except ValueError:
            return None
    else:
        return None
    return result if result.tzinfo is not None else result.replace(tzinfo=_UTC)


_UTC = timezone.utc


def query_process_identity(pid: int) -> dict[str, Any]:
    """Read PID creation time and executable path; never signals the process."""
    if os.name != "nt":
        return {"ok": False, "reason": "unsupported_platform"}
    if type(pid) is not int or not 0 < pid <= _MAX_DWORD:
        return {"ok": False, "reason": "invalid_pid"}
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
        kernel32.OpenProcess.restype = ctypes.c_void_p
        kernel32.GetProcessTimes.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(_FileTime),
            ctypes.POINTER(_FileTime),
            ctypes.POINTER(_FileTime),
            ctypes.POINTER(_FileTime),
        ]
        kernel32.GetProcessTimes.restype = ctypes.c_int
        kernel32.QueryFullProcessImageNameW.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint32,
            ctypes.c_wchar_p,
            ctypes.POINTER(ctypes.c_uint32),
        ]
        kernel32.QueryFullProcessImageNameW.restype = ctypes.c_int
        kernel32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        kernel32.WaitForSingleObject.restype = ctypes.c_uint32
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        kernel32.CloseHandle.restype = ctypes.c_int
    except (AttributeError, OSError, ValueError):
        return {"ok": False, "reason": "native_api_unavailable"}
    handle = kernel32.OpenProcess(
        _PROCESS_QUERY_LIMITED_INFORMATION | _SYNCHRONIZE, False, pid
    )
    if not handle:
        error = ctypes.get_last_error()
        reason = "process_not_found" if error == _ERROR_INVALID_PARAMETER else (
            "access_denied" if error == _ERROR_ACCESS_DENIED else "query_failed"
        )
        return {"ok": False, "reason": reason, "pid": pid}
    try:
        wait = kernel32.WaitForSingleObject(ctypes.c_void_p(handle), 0)
        if wait == _WAIT_OBJECT_0:
            return {"ok": False, "reason": "process_not_running", "pid": pid}
        if wait != _WAIT_TIMEOUT:
            return {"ok": False, "reason": "query_failed", "pid": pid}
        creation = _FileTime()
        exit_time = _FileTime()
        kernel_time = _FileTime()
        user_time = _FileTime()
        if not kernel32.GetProcessTimes(
                ctypes.c_void_p(handle), ctypes.byref(creation), ctypes.byref(exit_time),
                ctypes.byref(kernel_time), ctypes.byref(user_time)):
            return {"ok": False, "reason": "query_failed", "pid": pid}
        ticks = creation.as_100ns()
        capacity = 32_768
        buffer = ctypes.create_unicode_buffer(capacity)
        size = ctypes.c_uint32(capacity)
        if not kernel32.QueryFullProcessImageNameW(
                ctypes.c_void_p(handle), 0, buffer, ctypes.byref(size)):
            return {"ok": False, "reason": "query_failed", "pid": pid}
        if not buffer.value:
            return {"ok": False, "reason": "missing_exe_path", "pid": pid}
        return {
            "ok": True,
            "reason": "queried",
            "pid": pid,
            "create_time": (ticks - _FILETIME_UNIX_OFFSET) / 10_000_000,
            "create_time_100ns": ticks,
            "exe_path": buffer.value,
        }
    finally:
        kernel32.CloseHandle(ctypes.c_void_p(handle))


def _normalize_path(value: Any) -> str | None:
    if isinstance(value, Path):
        text = str(value)
    elif isinstance(value, str) and value.strip():
        text = value
    else:
        return None
    return os.path.normcase(os.path.normpath(text))


def _creation_key(value: Any) -> tuple[str, Any] | None:
    if isinstance(value, tuple) and len(value) == 2 and all(
            type(part) is int and 0 <= part <= _MAX_DWORD for part in value):
        return "ticks", (value[0] << 32 | value[1])
    if type(value) is int and _FILETIME_UNIX_OFFSET <= value <= 0x7FFFFFFFFFFFFFFF:
        return "ticks", value
    if type(value) in (int, float):
        return ("seconds", value) if 0 < value < 253_402_300_800 and math.isfinite(value) else None
    parsed = _parse_datetime(value)
    if parsed is None:
        return None
    stamp = parsed.timestamp()
    return ("seconds", stamp) if math.isfinite(stamp) else None


def verify_process_identity(pid: int, expected_create_time: datetime | str | int | float | tuple[int, int],
                            expected_exe: str | os.PathLike[str] | None = None, *,
                            query: Callable[[int], Mapping[str, Any]] | None = None) -> dict[str, Any]:
    """Verify a PID snapshot before any caller considers stopping the process."""
    evidence: dict[str, Any] = {"pid": pid, "query": "injected" if query is not None else "native"}
    if type(pid) is not int or not 0 < pid <= _MAX_DWORD:
        return _failure("invalid_pid", code="invalid_process_identity",
                        guidance=["Use a positive integer PID and a fresh identity snapshot."],
                        evidence=evidence, matched=False)
    expected_key = _creation_key(expected_create_time)
    expected_path = _normalize_path(expected_exe) if expected_exe is not None else None
    if expected_key is not None and expected_key[0] == "ticks":
        evidence["expected_creation_ticks"] = expected_key[1]
    if expected_key is None:
        return _failure("invalid_creation_time", code="invalid_process_identity",
                        guidance=["Record an ISO date-time or Windows creation-time tuple."],
                        evidence=evidence, matched=False)
    if expected_exe is not None and expected_path is None:
        return _failure("invalid_exe", code="invalid_process_identity",
                        guidance=["Record the executable path as a string or Path."],
                        evidence=evidence, matched=False)
    query_function = query if query is not None else query_process_identity
    try:
        observed = query_function(pid)
    except Exception as exc:
        evidence["query_exception"] = type(exc).__name__
        return _failure("process_query_failed", code="process_unverified",
                        guidance=["Treat identity as unknown and leave the process untouched."],
                        evidence=evidence, matched=False)
    if not isinstance(observed, Mapping):
        return _failure("invalid_query_result", code="process_unverified",
                        guidance=["Return an evidence mapping from the injected query."],
                        evidence=evidence, matched=False)
    evidence["observed"] = dict(observed)
    if observed.get("ok") is not True:
        return _failure("process_not_verified", code="process_unverified",
                        guidance=["Re-query the PID; do not stop or retry a terminated PID."],
                        evidence=evidence, matched=False)
    observed_pid = observed.get("pid")
    if isinstance(observed_pid, bool) or not isinstance(observed_pid, int) or observed_pid != pid:
        return _failure("pid_mismatch", code="process_mismatch",
                        guidance=["Discard the stale PID snapshot."],
                        evidence=evidence, matched=False)
    if expected_key[0] == "ticks":
        observed_time = observed.get("create_time_100ns")
    else:
        observed_time = observed.get("create_time", observed.get("creation_time"))
    if _creation_key(observed_time) != expected_key:
        return _failure("creation_time_mismatch", code="process_mismatch",
                        guidance=["PID may have been reused; capture a new identity snapshot."],
                        evidence=evidence, matched=False)
    if expected_exe is not None:
        observed_path = _normalize_path(observed.get("exe_path", observed.get("exe")))
        if observed_path is None or observed_path != expected_path:
            return _failure("exe_path_mismatch", code="process_mismatch",
                            guidance=["Do not stop the process; verify the recorded executable."],
                            evidence=evidence, matched=False)
    return {
        "ok": True,
        "matched": True,
        "reason": "identity_matched",
        "code": "ok",
        "guidance": [],
        "evidence": evidence,
    }


def runtime_survey(*, python_min=(3, 10), probe_tools=(), write_probe_dir=None):
    """Read-only survey of the runtime: OS, Python, tools, write access.

    Writes only one short-lived probe file in the temp directory (or
    ``write_probe_dir``) and removes it. Never installs, upgrades or changes
    system configuration; missing tools are reported, not fixed.
    """
    import platform
    import shutil
    import sys
    import tempfile

    if (not isinstance(python_min, tuple) or len(python_min) != 2
            or not all(type(part) is int and part >= 0 for part in python_min)):
        raise ValueError("python_min must be a (major, minor) tuple")
    current = sys.version_info[:2]
    anomalies = []
    if current < tuple(python_min):
        anomalies.append("python_below_minimum")
    encoding = sys.getfilesystemencoding()
    if encoding.replace("-", "").lower() != "utf8":
        anomalies.append("non_utf8_filesystem_encoding")

    tools = {}
    for name in probe_tools:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("probe_tools entries must be non-empty strings")
        found = shutil.which(name)
        tools[name] = found
        if found is None:
            anomalies.append("tool_missing:" + name)

    probe_dir = Path(write_probe_dir) if write_probe_dir is not None else Path(tempfile.gettempdir())
    try:
        if not probe_dir.is_dir():
            raise NotADirectoryError(str(probe_dir))
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=probe_dir,
                                         prefix=".aet-write-probe-", delete=True) as stream:
            stream.write("probe\n")
        write_check = {"path": str(probe_dir), "writable": True, "error": None}
    except OSError as error:
        write_check = {"path": str(probe_dir), "writable": False, "error": type(error).__name__}
        anomalies.append("probe_dir_not_writable")

    return {
        "schema_version": "1.0",
        "status": "WARN" if anomalies else "PASS",
        "os": {"system": platform.system(), "release": platform.release(),
               "version": platform.version(), "machine": platform.machine()},
        "python": {"version": platform.python_version(), "implementation": platform.python_implementation(),
                   "executable": sys.executable, "min_supported": f"{python_min[0]}.{python_min[1]}",
                   "meets_minimum": current >= tuple(python_min)},
        "filesystem_encoding": encoding,
        "cwd": os.getcwd(),
        "tools": tools,
        "write_access": write_check,
        "anomalies": anomalies,
        "guidance": ["Missing tools are reported only; install them only with separate authorization."
                     ] if anomalies else [],
    }


def exact_path(root, relative):
    """Only canonical relative components under an existing, unaliased host root.

    V0.42 compatibility note: the public dc13a4d fix switched the reserved-name
    check to ntpath.isreserved, but that changes path-adjudication behaviour on
    some hosts and regressed existing valid cases in the V0.42 verification
    suite (see XUT-AET-V042-01/05_测试与证据). To preserve effective behaviour
    while remaining Python 3.13 compatible, this candidate keeps the original
    PureWindowsPath.is_reserved() semantics and suppresses the deprecation
    warning locally. This is an intentional, documented deviation from dc13a4d.
    """
    import pathlib
    import stat
    import warnings
    base = pathlib.Path(root)
    if not base.is_absolute() or not base.is_dir() or base.resolve() != base:
        raise ValueError("unsafe_root")
    if not isinstance(relative, str) or any(c in relative for c in ":\\\x00"):
        raise ValueError("path_alias")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        is_reserved = lambda part: pathlib.PureWindowsPath(part).is_reserved()
        for part in relative.split("/"):
            if (not part or part[-1] in " ." or is_reserved(part)
                    or any(ord(c) < 32 or c in '<>"|?*' for c in part)):
                raise ValueError("path_alias")
    path = base / relative
    for item in [*reversed(path.parents), path]:
        try:
            info = item.lstat()
        except FileNotFoundError:
            if item == path:
                break
            raise
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
            raise ValueError("link")
        if item == path and (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1):
            raise ValueError("not_single_regular_file")
    if path.exists() and path.name not in {p.name for p in path.parent.iterdir()}:
        raise ValueError("noncanonical_name")
    if str(path.resolve()) != str(path) or not path.is_relative_to(base):
        raise ValueError("outside_or_alias")
    return path


def file_identity(path):
    import stat
    st = path.lstat()
    if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or not st.st_ino
            or getattr(st, "st_file_attributes", 0) & 1024):
        raise ValueError("unsafe_identity")
    return st.st_dev, st.st_ino


def verify_open_file(stream, path, expected=None):
    import os
    current = file_identity(path)
    handle = os.fstat(stream.fileno())
    if current != (handle.st_dev, handle.st_ino) or (expected is not None and expected != current):
        raise ValueError("identity_changed")
    if os.name == "nt":
        import ctypes
        import msvcrt
        buf = ctypes.create_unicode_buffer(32768)
        size = ctypes.windll.kernel32.GetFinalPathNameByHandleW(
            ctypes.c_void_p(msvcrt.get_osfhandle(stream.fileno())), buf, len(buf), 0)
        if not 0 < size < len(buf) or buf.value[4:] != str(path):
            raise ValueError("final_path_changed")
    if str(path.resolve(strict=True)) != str(path):
        raise ValueError("path_changed")
    return current
