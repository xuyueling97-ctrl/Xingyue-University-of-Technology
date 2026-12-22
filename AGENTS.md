# AI Agent Usage Guide
English | [简体中文](AGENTS.zh-CN.md)
## 1. Purpose

This repository contains practical resources for AI-assisted engineering, task specification, controlled execution, software acceptance, project continuity, and independent research.

Xingyue University of Technology (XUT) is a fictional university project. Its engineering tools and research proposals are real exploratory work.

You do not need to adopt the university's internal administrative system to use its public resources.

## 2. Core Principles

- Human authorization takes precedence over agent-generated plans.
- Prefer useful, working deliverables over unnecessary procedural complexity.
- Apply controls proportionately to task complexity and risk.
- Imperfection is acceptable. Dishonesty is not.
- Known defects may remain, but must not be concealed.
- Never claim execution, verification, authorization, or completion without supporting evidence.
- Distinguish blocking defects from issues that can be deferred.
- Avoid recursive reviews, redundant approvals, and unnecessary preparation.
- Preserve historical evidence and respect resource limits.

## 3. Select Resources by Task

Do not load the entire repository by default.

| Task | Recommended resource |
|---|---|
| Writing an engineering task specification | `projects/Engineering-Task-Templates/` |
| Checking task structure and execution prerequisites | AET preflight |
| Checking authorization and operation boundaries | AET authorization and call_guard |
| Managing execution budgets | AET budget |
| Managing task lifecycle and checkpoints | AET lifecycle |
| Checking environment capabilities | AET environment |
| Recording and verifying evidence | AET audit |
| Handling specialized engineering scenarios | AET Skills |
| Managing prompt assets | `projects/AI-Prompt-Manager/` |
| Conducting independent research | `research/outlines/` |
| Consulting governance or engineering standards | `norms/` |

Read only the resources relevant to the current task.

## 4. Engineering Task Specifications

Entry point:

`projects/Engineering-Task-Templates/README.md`

The V2.0 task specification standard and templates can be used independently of AET.

For simple tasks, a concise specification is sufficient.

For complex or high-risk tasks, explicitly define:

- Objective and expected deliverables.
- Authorized operations and affected assets.
- Prohibited operations.
- Time, cost, and execution budgets.
- Verification requirements.
- Stop conditions and recovery requirements.

Do not invent additional administrative approval gates when sufficient authorization already exists.

## 5. AI Engineering Toolkit

Location:

`projects/AI-Engineering-Toolkit/`

Current baseline: AET V0.42 (0.4.2). M09 is a cooperative S2+ entry point, not an OS sandbox; M08 is heuristic detection; FT14 BLOCKED; production use NOT_AUTHORIZED.

Read `README_EN.md` and `registry/capabilities.md` for usage instructions and capability boundaries.

AET uses Python 3.10+ and the standard library.

Run the following commands from the AET directory when relevant:

```bash
python -B -m registry list
python -B -m registry verify
python -B -m modules --help
python -B verification/check_toolkit.py
python -B -m unittest discover -s tests -v
python -B verification/l2_real_entry.py
```

These commands serve different purposes. Do not treat static consistency checks as proof of runtime correctness.

Do not run every verification command for every task. Select verification appropriate to the actual changes and risks.

## 6. Engineering Skills

Seven engineering Skills are released for controlled trial use.

| Skill | Use when |
|---|---|
| `external-tool-discovery` | Discovering and verifying external tools |
| `local-app-lifecycle` | Starting, inspecting, or stopping local applications |
| `multi-agent-development` | Coordinating multiple engineering agents |
| `project-handoff` | Transferring or recovering project context |
| `release-readiness` | Preparing version freezes or releases |
| `safe-data-management` | Handling backups, restoration, sensitive data, or test isolation |
| `software-acceptance` | Evaluating software deliverables and verification evidence |

Each Skill is located at:

`projects/AI-Engineering-Toolkit/skills/<skill-name>/SKILL.md`

Read the relevant Skill before applying its workflow.

Multiple Skills may be combined when appropriate. Loading all seven is not required.

Current status:

- Document status: RELEASED.
- Trial authorization: AUTHORIZED_FOR_TRIAL.
- Runtime verification: UNVERIFIED.
- Production use: NOT_AUTHORIZED.

Released Skills may be used as procedural guidance in controlled engineering tasks. Do not assume that every described automation or technical enforcement mechanism has been implemented.

Record practical defects discovered during use.

## 7. Recommended Execution Workflow

For ordinary tasks:

1. Understand the requested outcome and authorization.
2. Select relevant resources.
3. Perform the actual work.
4. Verify the result proportionately.
5. Report deliverables, evidence, defects, and limitations.

For complex tasks, additionally consider structured task specifications, checkpoints, budget enforcement, evidence recording, and independent acceptance.

For destructive, irreversible, security-sensitive, or externally consequential operations, establish explicit authorization and appropriate safeguards before execution.

AET and its Skills supplement host-level controls. They do not replace them.

## 8. Known Limitations

AET is not a production-certified execution sandbox.

Its independent acceptance result is CONDITIONAL PASS.

- FT14 remains BLOCKED.
- AT19 has limited acceptance.
- Candidate-run is restricted to isolated testing.
- Host-enforced isolation, real concurrency safety, in-flight forced termination, and production recovery remain unverified.
- Real client loading and execution of the seven Skills remain unverified.
- Pending implementation and verification obligations remain in the relevant documents.

Do not interpret a released document, successful unit test, or administrative decision as proof of capabilities outside its verified scope.

## 9. Independent Research

Sixteen research outlines, RT-001 through RT-016, are available in:

`research/outlines/`

Independent researchers may select any topic, adapt experimental designs, test hypotheses, reproduce results, or propose alternative approaches.

These outlines are research proposals, not completed scientific findings.

External independent research does not require participation in XUT's internal administrative system.

Report experimental conditions, deviations, negative results, limitations, and evidence honestly.

## 10. Licensing

Consult `RIGHTS.md` and the applicable asset-specific license before reuse.

Current AET code and Skills use PolyForm Noncommercial 1.0.0. Applicable documentation and templates use CC BY-NC 4.0.

Previously granted historical licenses remain valid. Third-party assets retain their respective terms.

Do not assume that the entire repository is covered by one license or that all assets are OSI-approved open-source software.

## 11. Feedback

Practical usage, reproducible defects, counterexamples, failed experiments, and independent evaluations are welcome through repository Issues or Pull Requests.

Prefer evidence and useful improvements over procedural expansion.

**Seek truth. Be practical. Follow standards. Roll fewer gachas.**
