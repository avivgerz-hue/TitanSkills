# TitanSkills 0.12.1-preview.1: release notes

**Same model. Greater power.** An independent, community, open-source skill pack for any AI agent that reads Agent Skills (Grok Build, Grok Bot, Claude Code, Cursor, OpenCode and more). Not affiliated with, endorsed by or supported by xAI or SpaceXSI. This is a **technical preview**. It has not been published, tagged or signed, and these notes are a local draft.

## What is new since 0.12.0-preview.1

- The project is now **TitanSkills**, with a new banner, and is positioned for any agent that reads Agent Skills.
- The core skill is renamed to `titan-core` (slash command `/titan-core`).
- New install scopes `claude-project` and `claude-user`, `--dest` for any other folder, and a guide: `docs/installation/other-agents.md`.
- Windows PowerShell and macOS/Linux quick starts; the installer prints the right commands for your platform.
- `tools/skillcost.py`: a standalone audit of any folder of Agent Skills.
- A project website on GitHub Pages: https://avivgerz-hue.github.io/TitanSkills/

## What it is

Nine Agent Skills (Markdown plus small Python helpers): **Titan Core** (task classification, ECO / BALANCED / APEX workflow policies, stopping rules) and eight specialists: **Design**, **Engineering**, **Verify**, **Research**, **Product**, **Flux** (context efficiency), **Memory** (opt-in, local) and **Workflow**. They change how the agent works, not the model.

## What is in the box

- Advanced local mechanisms: strategy-change and planning records, a bounded read-only repository map with change impact, reviewed engineering patterns, source-level design checks, evidence freshness and record consistency checks. All deterministic, local, standard library only.
- Packaging: five distributions (plain skills, native plugin, portable agent plugin, marketplace layout, Grok Bot text kit) built from one source tree, with a plan-first installer, a read-only doctor and reproducible release zips with checksums.
- Local evaluation infrastructure: 23 benchmark tasks with frozen acceptance material, executable local suites, negative controls, replay records, a claims registry and an improvement register.
- Security work from an internal review: installer ownership and re-verification, a lock file, process launching in one place with bounded output, a secret scan that reports what it could not scan.

## What has actually been validated

With Python 3.11, 3.12 and 3.13, on synthetic fixtures: the automated test suite, strict skill validation, registry and reference checks, benchmark integrity, the comprehensive local suite, byte-identical rebuilds of every distribution, and a fresh-clone reproduction of the CI commands.

## Known limits

- Signatures: artifacts are unsigned.

## Install

See [getting started](getting-started.md). In short: preview with `python3 tools/install.py plan --scope agents-project --project ~/my-project`, apply with `--apply`, then `python3 tools/doctor.py check --scope agents-project --project ~/my-project`.

## Known limitations

No candidate-code sandbox (acknowledging a flag is not isolation); heuristic secret detection; filesystem race windows remain; APEX routes exceed their advisory context targets; the generic broken-control blind spot remains (only written expectations are checked). Full list: [release readiness](release-readiness.md).

## Contributing

Tests and checks need no paid service and no model access. See [CONTRIBUTING.md](../CONTRIBUTING.md), [skill authoring](skill-authoring.md) and [community evaluation](community-evaluation.md). Concrete open work: live discovery evidence, a first agent benchmark run, Windows and macOS runs, signing, and the open entries in the [improvement register](improvement-register.md).
