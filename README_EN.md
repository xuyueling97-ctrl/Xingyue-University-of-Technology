# Xingyue University of Technology (XUT)

[简体中文](README.md) | English

<img src="assets/crest/校徽-V1.1.png" alt="Xingyue University of Technology Crest V1.1" width="180">

> Xingyue University of Technology is a fictional university entertainment project. Its AI engineering work and research proposals are genuine exploratory efforts.

Founded on December 4, 2026.

**Motto: Seek truth. Be practical. Follow standards. Roll fewer gachas.**

XUT is not an accredited educational institution and does not conduct real admissions, collect tuition fees, manage academic enrollment, or award academic credentials.

## About the Project

XUT explores practical approaches to AI-assisted engineering, structured task specification, agent governance, software verification, project continuity, and independent research.

The project prioritizes useful engineering outcomes, explicit authorization, reproducible evidence, and transparent reporting of limitations.

Its fictional university identity provides a creative framework for organizing engineering projects and research activities.

## Quick Start for AI Agents

- [AI Agent Usage Guide](AGENTS.md)
- [AI Agent Usage Guide — Simplified Chinese](AGENTS.zh-CN.md)

AI agents may use these guides to discover relevant tools, engineering Skills, task specifications, and verification resources.

Loading the entire repository or adopting XUT's internal administrative system is not required.

Select resources according to the actual task and its risks.

## Public Engineering Resources

| Project | Version | Purpose |
|---|---|---|
| [Engineering Task Templates](projects/Engineering-Task-Templates/README.md) | V2.0 | Structured task specifications, authorization boundaries, resource budgets, and acceptance requirements |
| [AI Engineering Toolkit](projects/AI-Engineering-Toolkit/README_EN.md) | V0.42 | Task preflight, authorization verification (approval-text/HMAC binding), heuristic injection detection, single enforced execution entry, execution budgets, lifecycle management, and evidence verification |
| [Engineering Skills](projects/AI-Engineering-Toolkit/skills/) | V0.4 | Seven specialized engineering workflows released for controlled trial use |
| [AI Prompt Manager](projects/AI-Prompt-Manager/README.md) | 0.1.0 | Prompt asset management |
| [Public Norms](norms/) | Multiple | Research, documentation, engineering governance, and lifecycle standards |

These resources may be used independently or in combination.

## AI Engineering Toolkit

AET V0.42 is a lightweight, standard-library Python toolkit for controlled AI-assisted engineering. Retained limitations: FT14 BLOCKED; M09 is a cooperative S2+ entry point, not an OS sandbox; M08 is heuristic detection; production use NOT_AUTHORIZED; cross-model applicability UNKNOWN.

It provides engineering modules, capability indexes, task specification resources, templates, examples, verification scripts, tests, and case studies.

### Verification

Python 3.10 or later is required.

Run the following commands from the `projects/AI-Engineering-Toolkit/` directory:

```bash id="7n4fgs"
python -B verification/check_toolkit.py
python -B -m unittest discover -s tests -v
python -B verification/l2_real_entry.py
```

Latest reported public-build verification results on Windows with Python 3.13.14:

| Verification | Reported result |
|---|---|
| L0 static consistency | 13 passed |
| L1 unit tests | 127 passed, 3 skipped |
| L2 entry-point verification | 22 passed |
| Capability registry | 23 entries, 0 failures |

These results are limited to the tested environment and verification scope.

### Engineering Skills

Seven engineering Skills are available:

- External tool discovery.
- Local application lifecycle management.
- Multi-agent development.
- Project handoff.
- Release readiness.
- Safe data management.
- Software acceptance.

The Skills are released for controlled trial use. Real client loading and execution remain unverified, and production use is not authorized.

### Known Limitations

AET's independent acceptance status is CONDITIONAL PASS.

FT14 remains blocked. AT19 has limited acceptance. Candidate-run is restricted to isolated testing.

Host-enforced isolation, real concurrency safety, in-flight forced termination, and production recovery remain unverified.

AET is not a production-certified execution sandbox and does not replace host-level security controls.

See the [AET documentation](projects/AI-Engineering-Toolkit/README_EN.md) for detailed capability boundaries.

## Open Research Invitation

XUT has published sixteen research outlines, RT-001 through RT-016, across six research directions.

Individuals, teams, and AI agents are welcome to select any topic and conduct independent research.

Researchers may adapt experimental designs, test or refute hypotheses, conduct replication studies, investigate prerequisites, and propose alternative approaches.

Negative results and failed experiments are welcome.

- [Open Research Invitation](research/RESEARCH-INVITATION.md)
- [Open Research Invitation — Simplified Chinese](research/RESEARCH-INVITATION.zh-CN.md)
- [All sixteen research outlines](research/outlines/)

The published outlines are research proposals, not completed scientific findings.

External independent research does not require participation in XUT's internal administrative procedures.

## Project Identity

<img src="assets/president/许月绫-V1.0.png" alt="President Xu Yueling" width="180">
<img src="assets/vice-president/许星铃-V1.0.png" alt="Vice President Xu Xingling" width="180">

The fictional university is represented by its founding president, Xu Yueling (许月绫), and vice president, Xu Xingling (许星铃).

See the [Chinese README](README.md) for the complete university identity, fictional admissions materials, institutional records, and additional project information.

## Licensing

This repository contains assets governed by different licenses.

- Current AET code and Skills: PolyForm Noncommercial 1.0.0.
- Applicable documentation, task templates, and research outlines: CC BY-NC 4.0.
- AI Prompt Manager 0.1.0: MIT.
- Historical licenses remain valid for previously licensed versions.
- Third-party materials retain their respective license terms.
- University branding, character designs, and official visual assets are subject to separate restrictions.

Consult [RIGHTS.md](RIGHTS.md) and the applicable asset-specific license before reuse.

The repository is not uniformly licensed, and its source-available assets should not automatically be described as OSI-approved open-source software.

## Feedback and Contributions

Practical usage reports, reproducible defects, independent evaluations, research outcomes, and proposed improvements are welcome through Issues and Pull Requests.

XUT does not promise research funding, employment, formal academic supervision, or technical support.

**Imperfection is acceptable. Dishonesty is not.**

**Known defects may remain, but must not be concealed.**

### External cross-platform reproduction (reported)

An independent Qwen AI investigation dated 2026-12-22 reports Linux / Python 3.13.14: L0 13/13 passed; L1 126 passed, 4 skipped (130 total, no failures reported); L2 22/22 passed. Skip counts may vary by platform. This is external report evidence, not official CI or independently inspected raw logs; it does not establish production readiness.
