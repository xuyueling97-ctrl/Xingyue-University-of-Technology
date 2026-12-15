"""Offline JSON interfaces for preflight, evidence verification, and handoff."""

import argparse
import json
from pathlib import Path
import sys

from .audit import redact, verify_evidence
from .lifecycle import Lifecycle
from .preflight import preflight


def _load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m modules")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("preflight", help="check a local structured taskbook")
    check.add_argument("document", type=Path)
    check.add_argument("--root", type=Path, required=True, help="workspace used for relative input paths")
    check.add_argument("--facts", type=Path, help="JSON object of precondition names and booleans")
    check.add_argument("--external-input", action="append", nargs=2, default=[],
                       metavar=("TASK_ID", "ABSOLUTE_PATH"),
                       help="authorize one external input path for one task; repeat as needed")
    evidence = commands.add_parser("verify-evidence", help="verify a local evidence record")
    evidence.add_argument("record", type=Path)
    handoff = commands.add_parser("handoff", help="read and verify a checkpoint")
    handoff.add_argument("checkpoint", type=Path)
    handoff.add_argument("--task", required=True)
    handoff.add_argument("--version", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "preflight":
            facts = _load(args.facts) if args.facts else {}
            if not isinstance(facts, dict) or any(type(value) is not bool for value in facts.values()):
                raise ValueError("invalid_precondition_facts")
            grants = {}
            for task_id, path in args.external_input:
                grants.setdefault(task_id, []).append(path)
            result = preflight(_load(args.document), root=args.root.absolute(),
                               facts=facts, external_inputs=grants)
            code = 0 if result["ok"] else 1
        elif args.command == "verify-evidence":
            record = _load(args.record)
            if not isinstance(record, dict):
                raise ValueError("invalid_evidence_record")
            result = verify_evidence(record)
            code = 0 if result["status"] == "PASS" else 1
        else:
            result = Lifecycle.load(args.checkpoint.resolve(), args.task, args.version).handoff()
            code = 0
    except (OSError, ValueError) as error:
        print(json.dumps(redact({"ok": False, "reason": str(error), "kind": type(error).__name__}),
                         ensure_ascii=True), file=sys.stderr)
        return 2
    print(json.dumps(redact(result), ensure_ascii=True, indent=2, allow_nan=False))
    return code


if __name__ == "__main__":
    sys.exit(main())
