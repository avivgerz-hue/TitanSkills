---
title: "TitanSkills: one skill pack for any AI coding agent"
published: false
description: "Nine open-source Agent Skills that route tasks, check design, verify work and plan context, with an installer that previews every file before it writes."
tags: ai, opensource, productivity, python
cover_image: https://raw.githubusercontent.com/avivgerz-hue/TitanSkills/main/website/src/brand/readme-banner.png
---

AI coding agents are good at writing code and uneven at the rest: sizing a task, checking their own UI work, saying plainly what they did and did not finish, and keeping context small. I built **TitanSkills** to give any agent a shared set of habits for that.

It is a pack of nine [Agent Skills](https://agentskills.io/specification). An Agent Skill is a folder with a `SKILL.md` that an agent loads when a task matches it, plus optional references and small scripts. Because the format is open, the same folders work in any agent that reads it. TitanSkills is an independent community project and is not affiliated with any agent vendor.

## What is in the pack

| Skill | What it does |
|---|---|
| `titan-core` | Sizes the task, picks a light or thorough workflow (ECO, BALANCED or APEX), and ends with an honest completion status |
| `titan-design` | Art direction, type and colour, layout and accessibility, plus a local contrast checker |
| `titan-engineering` | Repository understanding, a debugging loop, refactoring, a bounded repository map |
| `titan-verify` | Acceptance criteria, typed evidence, review for false "done" claims |
| `titan-research` | Source hierarchy and stated confidence |
| `titan-product` | Short briefs, prioritised scope, complete user journeys |
| `titan-flux` | Staged context loading and honest output compaction |
| `titan-memory` | Opt-in, local, reviewable project notes and hand-offs |
| `titan-workflow` | Documents, reports and data, with approval before consequential steps |

Each skill works on its own. Skills load on demand, so the base context stays small: the agent sees only names and descriptions until a task needs more.

## Install it in a minute

You need Python 3.11 or newer. The installer only uses the standard library and downloads nothing.

macOS and Linux:

```bash
git clone https://github.com/avivgerz-hue/TitanSkills.git
cd TitanSkills
python3 tools/install.py plan --scope agents-project --project ~/my-project
python3 tools/install.py install --scope agents-project --project ~/my-project --apply
python3 tools/doctor.py check --scope agents-project --project ~/my-project
```

Windows PowerShell:

```powershell
git clone https://github.com/avivgerz-hue/TitanSkills.git
cd TitanSkills
python tools/install.py plan --scope agents-project --project "$HOME\my-project"
python tools/install.py install --scope agents-project --project "$HOME\my-project" --apply
python tools/doctor.py check --scope agents-project --project "$HOME\my-project"
```

The first command is a preview and writes nothing. Only `--apply` writes files into your project. Your own files are never overwritten silently, and `uninstall` removes only what the installer put there.

Replace `~/my-project` with your project's folder. Then start your agent from inside that project.

## Pick the folder your agent reads

The scope decides where the skills go:

- `agents-project` / `agents-user`: `.agents/skills`, the shared cross-tool folder
- `claude-project` / `claude-user`: `.claude/skills`
- `cursor-project` / `cursor-user`: `.cursor/skills`
- `terminal-project` / `terminal-user`: `.grok/skills`
- `--dest "<folder>"`: any folder your agent's documentation names

Check your agent's documentation for the folder it loads skills from. For chat assistants with no skills folder there is a plain-text kit you can paste.

## Try the tools without a model

The helpers are ordinary scripts, so you can run them yourself:

```bash
echo '{"category":"bugfix","risk":"high"}' | python3 tools/route.py -
python3 skills/titan-design/scripts/contrast.py "#767676" "#ffffff"
python3 tools/skillcost.py skills
```

The last one, `skillcost`, is a standalone audit that works on any folder of Agent Skills. It estimates how much context each skill costs (characters divided by four, labelled as an estimate) and lists broken references.

## Design choices

- **Preview first.** Nothing is written without `--apply`.
- **Reversible.** A manifest tracks every file, so uninstall is exact.
- **Local only.** No telemetry, no network calls from the tools, no credential access.
- **Honest limits.** There is no sandbox for running untrusted code, and release files are unsigned. The security page says so.

## Try it and tell me what you think

Repo: https://github.com/avivgerz-hue/TitanSkills
Site: https://avivgerz-hue.github.io/TitanSkills/

It is a technical preview. I would like to know which agent you use it with, which folder worked for you, and what you would add.
