<p align="center"><img src="website/src/brand/readme-banner.png" alt="TitanSkills: Same model. Greater power. One skill pack. Every AI agent." width="100%"></p>

# TitanSkills

[![ci](https://github.com/avivgerz-hue/TitanSkills/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/avivgerz-hue/TitanSkills/actions/workflows/ci.yml) Linux CI: unit tests and validators. Windows test status: [release readiness](docs/release-readiness.md).

**Same model. Greater power.**

TitanSkills is an independent, open-source skill pack for AI agents: **Grok Build**, **Grok Bot** and any other agent that reads [Agent Skills](https://agentskills.io/specification) (Claude Code, Cursor and more; see [use with any agent](docs/installation/other-agents.md)). It changes *how the agent works*, not the model: nine Agent Skills (Markdown plus small local Python tools) for design, engineering, verification, research, product thinking, context efficiency, project memory and workflows.

> **Status: technical preview, version 0.12.1-preview.1 (unsigned).** See the [releases](https://github.com/avivgerz-hue/TitanSkills/releases) and the [website](https://avivgerz-hue.github.io/TitanSkills/).
>
> TitanSkills is a community project. It is not affiliated with, endorsed by or supported by xAI / SpaceXSI.

## What you get

| Skill | In one line |
|---|---|
| `titan-core` (Core) | Sizes the task, picks a profile (ECO / BALANCED / APEX) and the minimum skills, verifies with checks that can fail, ends with an honest completion status |
| `titan-design` | Art direction, type and colour, layout and accessibility, evidence-typed critique, bounded refinement; optional local layout and interaction probes |
| `titan-engineering` | Repository understanding, sized workflows, a debugging loop, refactoring, a bounded repository map and pattern retrieval |
| `titan-verify` | Acceptance contracts, typed evidence, false-completion review |
| `titan-research` | Source hierarchy, version-pinned verification, stated confidence |
| `titan-product` | Compact briefs, prioritised scope, complete user journeys |
| `titan-flux` | Staged context loading, honest tool-output compaction |
| `titan-memory` | Opt-in, local, reviewable project memory and hand-offs |
| `titan-workflow` | Documents, reports, data and procedures, with approval before consequential steps |

Each specialist works alone. Details and statuses: [docs/components.md](docs/components.md). The profiles are **workflow policies for the agent**: they do not change the agent's model, reasoning settings or usage limits, and none promises savings or better output ([profiles](docs/execution-profiles.md)).

## Install

Start with **[docs/getting-started.md](docs/getting-started.md)**: pick a distribution, check prerequisites, preview, apply, check. The short version (run from a checkout of this repository; `~/my-project` is your project):

```bash
python3 tools/install.py plan --scope agents-project --project ~/my-project
python3 tools/install.py install --scope agents-project --project ~/my-project --apply
python3 tools/doctor.py check --scope agents-project --project ~/my-project
```

On Windows PowerShell use `python` and a Windows path:

```powershell
python tools/install.py install --scope agents-project --project "$HOME\my-project" --apply
```

Use `--scope claude-project`, `cursor-project` or `terminal-project` instead of `agents-project` if your agent reads that folder, or `--dest "<folder>"` for any other.

<p align="center"><img src="website/src/brand/install-demo.gif" alt="Terminal recording: preview the install, apply it, run the doctor, then uninstall with no files remaining. Lines are an excerpt of the real installer output." width="100%"></p>

Nothing is written without `--apply`; your own files are never overwritten silently; `uninstall` removes only what the installer put there and you did not edit.

| You use | Page |
|---|---|
| Any AI agent that reads Agent Skills (Claude Code, Cursor, OpenCode and more) | [installation/other-agents.md](docs/installation/other-agents.md) |
| Grok Build Terminal UI | [installation/grok-build-terminal.md](docs/installation/grok-build-terminal.md) |
| Grok Build Agents Window (skills or native plugin) | [installation/grok-build-agents-window.md](docs/installation/grok-build-agents-window.md) |
| Grok Build Cloud Agents | [installation/grok-build-cloud.md](docs/installation/grok-build-cloud.md) |
| Grok Bot (text kit, not an install) | [installation/grok-bot.md](docs/installation/grok-bot.md) |
| By hand, or from release files | [installation/manual.md](docs/installation/manual.md) |
| Something went wrong | [installation/troubleshooting.md](docs/installation/troubleshooting.md) |

Five distribution formats exist (plain skills, native plugin, portable agent plugin, marketplace layout, Bot kit); install **one** per skill. Settings are listed in [docs/configuration.md](docs/configuration.md): there is no config file.

## Try it without a model

```bash
echo '{"category":"bugfix","risk":"high"}' | python3 tools/route.py -
python3 skills/titan-design/scripts/contrast.py "#767676" "#ffffff"
python3 tools/context_plan.py benchmarks/context/routes.json
```

These are deterministic local tools; no model takes part. More in [docs/examples.md](docs/examples.md). Questions: [FAQ](docs/faq.md).

## Architecture and evidence

Core classifies and routes; specialists load references on demand (progressive disclosure); deterministic helpers handle mechanical rules; everything is generated into distributions from one source tree ([architecture](docs/architecture.md), [decisions](docs/architecture-decisions.md)). Local technical evidence (tests, 23 benchmark tasks with frozen acceptance material, executable local suites, negative controls) is described in [comprehensive evaluation](docs/comprehensive-evaluation.md) and the [claims registry](docs/claims-registry.json) with each claim's status. The APEX routes exceed their advisory context targets (IR-03, open).

## Compatibility

TitanSkills uses the standard Agent Skills format, so it installs wherever an agent reads skill folders: `.agents/skills/` (the shared cross-tool folder), `.claude/skills/`, `.cursor/skills/`, `.grok/skills/` or any folder you pass with `--dest`. Agents with no skills folder can use the pasted-text kit. Folder locations and sources: [use with any agent](docs/installation/other-agents.md), [COMPATIBILITY.md](COMPATIBILITY.md), [matrix](docs/compatibility-matrix.md).

## Security and privacy

No telemetry, no network calls from the tools, no credential access; the installer previews first and keeps ownership by manifest. **No sandbox exists** for running benchmark candidate code, release files are **unsigned**, and secret detection is heuristic. This is an internal review, not an independent audit: [SECURITY.md](SECURITY.md), [security audit](docs/security-audit.md).

## Contributing

No paid tools or model access are needed. [CONTRIBUTING.md](CONTRIBUTING.md), [skill authoring](docs/skill-authoring.md), [release process](docs/release-process.md), [changelog](CHANGELOG.md), [roadmap](ROADMAP.md).

## Audit any skills repo

`tools/skillcost.py` is a standalone, standard-library Python 3.11+ file that works on any folder of Agent Skills, not only this project's. It estimates the context cost of each skill (characters / 4, an estimate and not a tokenizer count), compares each `SKILL.md` with a word budget, and lists broken relative references and frontmatter problems. It runs locally and makes no network calls.

```bash
python3 tools/skillcost.py skills
```

Add `--markdown` or `--json` for shareable output. Details and limits: [skillcost](docs/skillcost.md).

## Develop (command reference)

```bash
python3 tools/validate_skills.py          # validate skills/*
```

```bash
python3 tools/titan_registry.py           # validate the capability registry
```

```bash
python3 tools/context_audit.py            # context cost per level (estimates)
```

```bash
echo '{"category":"bugfix","risk":"high"}' | python3 tools/route.py -
```

```bash
python3 skills/titan-design/scripts/design.py refs --mode new-surface --profile balanced
```

```bash
python3 skills/titan-design/scripts/contrast.py "#767676" "#ffffff"
```

```bash
node skills/titan-design/scripts/layout_probe.mjs benchmarks/fixtures/defective-storefront/index.html --viewports 390x844
```

```bash
python3 skills/titan-engineering/scripts/repo_inventory.py . --max-files 2000
```

```bash
python3 skills/titan-verify/scripts/artifacts.py evidence record.json
```

```bash
python3 benchmarks/run_acceptance.py eng-b-bugfix-billing /path/to/workdir --candidate-code-acknowledged   # candidate code: only in an environment you isolate (no sandbox is provided)
```

```bash
python3 tools/context_plan.py benchmarks/context/routes.json   # planned context per route (estimates)
```

```bash
python3 benchmarks/efficiency/run.py      # efficiency fixtures F1-F6
```

```bash
python3 skills/titan-flux/scripts/compact_output.py build.log --exit-code 1
```

```bash
python3 skills/titan-memory/scripts/memory.py validate memory.json
```

```bash
python3 skills/titan-workflow/scripts/workflow.py profile-csv data.csv --key id
```

```bash
python3 -m unittest discover -s tests -v  # run the test suite
```

Python standard library only, with no third-party dependencies. The tests pass on Python 3.11, 3.12 and 3.13.

## Documentation

- Start: [getting started](docs/getting-started.md) · [skillcost](docs/skillcost.md) · [configuration](docs/configuration.md) · [examples](docs/examples.md) · [FAQ](docs/faq.md) · [troubleshooting](docs/installation/troubleshooting.md)
- Release: [release process](docs/release-process.md) · [provenance](docs/provenance.md) · [release notes](docs/release-notes-0.12.1-preview.1.md)
- Website (built locally, not deployed): [how it is built](docs/website.md) · [deployment](docs/website-deployment.md) · [brand](docs/brand-guidelines.md) · [website handoff](docs/website-handoff.md)
- [Architecture](docs/architecture.md) · [Decisions](docs/architecture-decisions.md)
- Titan Core: [overview](docs/titan-core.md) · [profiles](docs/execution-profiles.md) ·
  [registry and routing](docs/capability-registry.md) · [context policy](docs/context-policy.md) ·
  [quality governor](docs/quality-governor.md) · [platform capabilities](docs/platform-capabilities.md)
- Specialist skills: [Design](docs/titan-design.md) · [Engineering](docs/titan-engineering.md) ·
  [Verify](docs/titan-verify.md) · [Research](docs/titan-research.md) · [Product](docs/titan-product.md) ·
  [Flux](docs/titan-flux.md) · [Memory](docs/titan-memory.md) · [Workflow](docs/titan-workflow.md) ·
  [coordination](docs/capability-coordination.md) · [evidence contract](docs/verification-evidence.md)
- Unification (M09): [report](docs/unification-report.md) · [context benchmarking](docs/context-benchmarking.md)
- Shield (M11): [security audit](docs/security-audit.md)
- Evidence (M10): [comprehensive evaluation](docs/comprehensive-evaluation.md) · [community evaluation](docs/community-evaluation.md)
- Advanced capabilities (M08): [overview](docs/advanced-intelligence.md)
- Evaluation (M07): [framework](docs/evaluation-framework.md) · [protocol](docs/benchmark-protocol.md) · [local report](docs/local-evaluation-report.md) · [claims policy](docs/claims-policy.md) · [improvement register](docs/improvement-register.md) · [resource measurement](docs/resource-measurement.md) · [context benchmarking](docs/context-benchmarking.md) · [benchmark security](docs/benchmark-security.md) · [manual import](docs/manual-result-import.md) · [design evaluation](docs/design-evaluation.md)
- [Benchmark methodology](docs/benchmark-methodology.md) · [engineering benchmarks](docs/engineering-benchmarks.md) ·
  [context efficiency report](docs/context-efficiency-report.md)
- Titan Connect: [overview](docs/titan-connect.md) · [plugin architecture](docs/plugin-architecture.md) · [compatibility matrix](docs/compatibility-matrix.md) · [runtime validation](docs/runtime-validation.md) · [installation](docs/installation/manual.md) · [platform research](docs/research/platform-integration.md)
- [Security architecture](docs/security-architecture.md) · [SECURITY.md](SECURITY.md)
- Research: [Grok ecosystem](docs/research/grok-ecosystem.md) ·
  [Compatibility matrix](docs/research/compatibility-matrix.md) ·
  [Competitive analysis](docs/research/competitive-analysis.md) ·
  [Opportunities](docs/research/technical-opportunities.md) ·
  [Licensing](docs/research/licensing.md) ·
  [Evidence](docs/research/evidence-and-methodology.md) ·
  [Engineering research](docs/research/engineering-research.md) ·
  [Context engineering](docs/research/context-engineering.md)

## License

MIT for original project material ([LICENSE](LICENSE)). Third-party material, if any
is ever included, is listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
