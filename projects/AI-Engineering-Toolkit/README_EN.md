# AI Engineering Toolkit · Limited public edition

[中文](README.md) · [Changes](CHANGELOG.md) · [Nine engineering and delivery templates](templates/README.md)

Seven workflows and six local Python modules illustrate permission checks, evidence handling and handoffs. **All V0.2.1 skills are unaccepted drafts. Do not use in production.** This selection from the V0.2.3 workspace does not confer final acceptance on the full toolkit.

## Start with a handoff

Keep [Engineering-Task-Templates](../Engineering-Task-Templates/README.md) alongside this directory under projects. From projects/AI-Engineering-Toolkit use Python 3.11. No pip packages are needed. Check the public structure, run seven offline examples, then preflight a sample task in its own workspace.

```sh
python -B verification/check_public.py
python -B verification/examples.py
python -B -m modules preflight ../Engineering-Task-Templates/Taskbook-Templates/examples/t3-multi-agent.json --root ../Engineering-Task-Templates
```

|Skill|模块 Modules|Example and decision|
|---|---|---|
|[Tool discovery](skills/external-tool-discovery/SKILL.md)|M05 M02|Decode a fixture and limit repeated checks. A path alone is only a lead.|
|[Local app lifecycle](skills/local-app-lifecycle/SKILL.md)|M05 M03|Reject a mismatched creation time on a synthetic PID within a budget. No process is stopped.|
|[Multi-agent work](skills/multi-agent-development/SKILL.md)|M03 M02|Reserve capacity for a simulated worker and prevent duplicate dispatch with a one-call policy.|
|[Project handoff](skills/project-handoff/SKILL.md)|M01 M04|Preflight a sample input and compare the saved and reloaded checkpoints.|
|[Release readiness](skills/release-readiness/SKILL.md)|M06|Change a fixture and reject its obsolete digest.|
|[Data protection](skills/safe-data-management/SKILL.md)|M06|Edit only a copy and verify the source digest. Apply release checks before distribution.|
|[Software acceptance](skills/software-acceptance/SKILL.md)|M06|Log a skipped check and confirm that it is not a pass.|

## Loading and composition

Open one SKILL.md as read-only guidance in an authorized test workspace. Supply the goal, allowed paths, exclusions, budget and acceptance criteria. Do not run embedded commands automatically. If your client supports project skill directories, select the individual folder while preserving its relative references. Otherwise load the document manually. The examples use temporary files. No global installation or elevated access is needed.

Each workflow can be read independently. Keep the modules package together. M01 and M02 import M05. Other integrations are explicit. M06 logs evidence, not permission. Combine handoff with acceptance and release checks. Review data boundaries before sharing. Stop affected steps on missing inputs or authorization and record evidence and next steps. Expect FAIL=0 and seven tests OK. A zero preflight exit is only a static result. Check runtime_admission separately.

[Interfaces](modules/README.md) · [Index](skills/skill-index.json) · [Task standard](../Engineering-Task-Templates/Taskbook-Standard/README.md) · [Task templates](../Engineering-Task-Templates/Taskbook-Templates/README.md)

## Verification and terms

Local interfaces, structure and synthetic examples checked on Windows with Python 3.11.9. No real agent discovery or execution, other platforms, live providers, production safeguards, process actions or full L2/L3 acceptance were verified. M02 defaults to four consecutive calls. One example explicitly selects one. Internal reviews, raw cases, later research and the full acceptance environment are excluded. Detailed materials are in Chinese.

[MIT](LICENSE) covers skills, modules and verification. [CC BY 4.0](LICENSE-CC-BY-4.0) covers other original documentation, case notes and templates including the skill skeleton. Credit 许月绫 (xuyueling97-ctrl), link the source and indicate changes. Third-party rights remain unchanged.

[Issues](https://github.com/xuyueling97-ctrl/Xingyue-University-of-Technology/issues)
