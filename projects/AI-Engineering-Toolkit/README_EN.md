# AI Engineering Toolkit · Limited public edition (V0.43 / 0.4.3)

[中文](README.md) · [Changes](CHANGELOG.md) · [Nine templates](templates/README.md)

Public subset of the Xingyue University of Technology internal engineering toolkit: nine standard-library Python modules (M01–M09), seven workflow Skills (collection V0.4.1, internal 0.4.1, document status RELEASED, `status: released`, `trial_authorization: AUTHORIZED_FOR_TRIAL` for controlled trial use), nine engineering/delivery templates, a capability registry and a read-only public verification script. Python 3.10+ (tested 3.13.14 locally); no third-party dependencies.

**Known limitations (not verified):** AET V0.43 is EFFECTIVE within its documented limits (2026-12-23; see [STATE.md](STATE.md)), independent acceptance **CONDITIONAL PASS**, CLOSED_WITH_LIMITATIONS. FT14 **BLOCKED**; AT19 limited pass; candidate-run is for isolated testing only and must not perform production writes; host-enforced isolation, real concurrency race safety, in-flight forced stop and production recovery are **UNVERIFIED**. Skills are released for controlled trial use (document status **RELEASED**, trial authorization **AUTHORIZED_FOR_TRIAL**, J-AET-SKILL-TRIAL-01, 2026-12-22), but have NOT been loaded or run in a real client (**UNVERIFIED**); production use **NOT_AUTHORIZED**. All pending implementation/verification items, known defects and historical obligations are retained. All historical obligations and review records are retained. Do not describe this edition as production-ready.

Taskbook Standard V2.1 (compatible increment requiring V2.0) and the template collection are maintained in one public source: [Engineering-Task-Templates](../Engineering-Task-Templates/README.md).

## Security evaluation entry

- [M02 Call Guard](modules/call_guard.py): cooperative pre-call policy checks for tools and paths, within caller-supplied scope; not an OS sandbox.
- [M07 Authorization](modules/authorization.py): read-only authorization verification, not injection detection or enforcement.
- [M08 Injection Guard](modules/injection_guard.py): candidate-tested heuristic text screening, not a semantic guarantee.
- [M09 Enforced Entry](modules/enforced_entry.py): candidate-tested controlled file-write entry; bypassing the entry is not prevented.

No independent challenge benchmark result is claimed. See [capability registry](registry/capabilities.md) and [STATE.md](STATE.md) for declared scope and limitations.

## License (new vs historical)

- Current public edition files: executable code and Skills under **PolyForm Noncommercial 1.0.0** ([LICENSE](LICENSE)); documentation/templates under **CC BY-NC 4.0** ([LICENSE-CC-BY-NC-4.0.md](LICENSE-CC-BY-NC-4.0.md)). Free for personal noncommercial use; commercial use requires separate authorization. This is source-available, not an OSI-approved open-source license.
- Previously published V0.2.3 snapshot: its MIT and CC BY 4.0 grants remain valid and are not revoked ([LICENSE-MIT-historical](LICENSE-MIT-historical), [LICENSE-CC-BY-4.0](LICENSE-CC-BY-4.0)).
- Third-party referenced materials are not relicensed. School brand and visual assets follow [assets/RIGHTS.md](../../assets/RIGHTS.md).

### External cross-platform reproduction (reported)

A historical external Qwen AI investigation predating V0.43, dated 2026-12-22 reports Linux / Python 3.13.14: L0 13/13 passed; L1 126 passed, 4 skipped (130 total, no failures reported); L2 22/22 passed. Skip counts may vary by platform. This is external report evidence, not official CI or independently inspected raw logs; it does not establish production readiness.
