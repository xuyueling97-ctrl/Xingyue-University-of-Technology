"""AET V0.41 internal CLI. candidate-run writes only in the isolated test root.

Commands:
    python -B -m modules preflight <taskbook.json> --root <dir> ...
    python -B -m modules verify-evidence <evidence.json>
    python -B -m modules handoff <checkpoint.json> --task ID --version VER
    python -B -m modules authorization <record.json> [--anchor F] [--now EPOCH] ...
    python -B -m modules environment [--python-min 3.10] [--probe-tool git] ...
    python -B -m modules budget <time_spec.json> [--now-epoch EPOCH]

Exit codes: 0 success/allowed/within budget; 1 blocked, denied, failed or
warning; 2 invalid input; 3 unverified (authorization without anchor).
Every command prints one JSON document; legacy commands write only the
short-lived environment write probe in the temp directory.
"""

import argparse
import json
from pathlib import Path
import sys
import time

from .audit import redact, verify_evidence
from .authorization import evaluate_authorization
from .budget import evaluate_time_spec
from .environment import runtime_survey
from .lifecycle import Lifecycle
from .preflight import preflight


def _load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _print(result):
    print(json.dumps(redact(result), ensure_ascii=True, indent=2, allow_nan=False))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m modules")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("preflight", help="check a local structured taskbook")
    check.add_argument("document", type=Path)
    check.add_argument("--root", type=Path, required=True, help="workspace used for relative input paths")
    check.add_argument("--facts", type=Path, help="JSON object of precondition names and booleans")
    check.add_argument("--now-epoch", type=float, help="current epoch seconds for authorization expiry")
    check.add_argument("--external-input", action="append", nargs=2, default=[],
                       metavar=("TASK_ID", "ABSOLUTE_PATH"),
                       help="authorize one external input path for one task; repeat as needed")
    evidence = commands.add_parser("verify-evidence", help="verify a local evidence record")
    evidence.add_argument("record", type=Path)
    handoff = commands.add_parser("handoff", help="read and verify a checkpoint")
    handoff.add_argument("checkpoint", type=Path)
    handoff.add_argument("--task", required=True)
    handoff.add_argument("--version", required=True)
    authz = commands.add_parser("authorization", help="evaluate an authorization record read-only")
    authz.add_argument("record", type=Path)
    authz.add_argument("--anchor", type=Path)
    authz.add_argument("--revocation", type=Path)
    authz.add_argument("--now", type=float, help="epoch seconds; defaults to current time")
    authz.add_argument("--stage")
    authz.add_argument("--operation")
    authz.add_argument("--target")
    authz.add_argument("--strict-approval", action="store_true",
                       help="V0.42: require verifiable approval binding before ALLOWED")
    authz.add_argument("--approval-key-file", type=Path,
                       help="V0.42: file holding the host-held HMAC key for approval binding")
    env = commands.add_parser("environment", help="survey the local runtime read-only")
    env.add_argument("--python-min", default="3.10")
    env.add_argument("--probe-tool", action="append", default=[])
    env.add_argument("--write-dir", type=Path)
    budget = commands.add_parser("budget", help="evaluate a time budget document")
    budget.add_argument("spec", type=Path)
    budget.add_argument("--now-epoch", type=float)
    run = commands.add_parser("candidate-run", help="isolated verification only")
    for key in ("document", "policy", "request"):
        run.add_argument(key, type=Path)
    validate = commands.add_parser("validate-v2")
    validate.add_argument("document", type=Path)
    validate.add_argument("--root", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "candidate-run":
            from .execution_entry import execute
            result = execute(args.document.read_bytes(), args.policy.read_bytes(), _load(args.request))
            code = 0 if result["status"] == "COMMITTED" else 1
        elif args.command == "validate-v2":
            from .preflight import validate_v2
            try:
                validate_v2(_load(args.document), root=args.root.absolute())
                result, code = {"status": "VALID", "execution_allowed": False}, 0
            except (KeyError, IndexError, ValueError, TypeError, AttributeError, OSError) as error:
                result, code = {"status": "INVALID", "reason": str(error)}, 1
        elif args.command == "preflight":
            facts = _load(args.facts) if args.facts else {}
            if not isinstance(facts, dict) or any(type(value) is not bool for value in facts.values()):
                raise ValueError("invalid_precondition_facts")
            grants = {}
            for task_id, path in args.external_input:
                grants.setdefault(task_id, []).append(path)
            result = preflight(_load(args.document), root=args.root.absolute(),
                               facts=facts, external_inputs=grants, now_epoch=args.now_epoch)
            # A structurally valid taskbook under an explicitly ineffective authorization is not a usable result.
            refused = any(task["runtime_admission"]["status"] == "BLOCKED" for task in result["tasks"].values())
            code = 1 if refused or not result["ok"] else 3
            result["execution_allowed"] = False
        elif args.command == "verify-evidence":
            record = _load(args.record)
            if not isinstance(record, dict):
                raise ValueError("invalid_evidence_record")
            result = verify_evidence(record)
            code = 0 if result["status"] == "PASS" else 1
        elif args.command == "handoff":
            result = Lifecycle.load(args.checkpoint.resolve(), args.task, args.version).handoff()
            code = 0
        elif args.command == "authorization":
            record = _load(args.record)
            anchor = _load(args.anchor) if args.anchor else None
            revocation = _load(args.revocation) if args.revocation else None
            now = time.time() if args.now is None else args.now
            approval_key = None
            if args.approval_key_file:
                approval_key = args.approval_key_file.read_text(encoding="utf-8")
            result = evaluate_authorization(record, anchor, now=now, stage=args.stage,
                                            operation=args.operation, target=args.target,
                                            revocation=revocation, approval_key=approval_key,
                                            strict_approval=args.strict_approval)
            code = {"ALLOWED": 0, "DENIED": 1, "UNVERIFIED": 3}[result["status"]]
        elif args.command == "environment":
            parts = args.python_min.split(".")
            if len(parts) != 2 or not all(part.isdigit() for part in parts):
                raise ValueError("python-min must look like 3.10")
            result = runtime_survey(python_min=(int(parts[0]), int(parts[1])),
                                    probe_tools=args.probe_tool, write_probe_dir=args.write_dir)
            code = 0 if result["status"] == "PASS" else 1
        else:
            result = evaluate_time_spec(_load(args.spec), now_epoch=args.now_epoch)
            code = 0 if result["can_continue"] else 1
    except (OSError, ValueError) as error:
        print(json.dumps(redact({"ok": False, "reason": str(error), "kind": type(error).__name__}),
                         ensure_ascii=True), file=sys.stderr)
        return 2
    _print(result)
    return code


if __name__ == "__main__":
    sys.exit(main())
