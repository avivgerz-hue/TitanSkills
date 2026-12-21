# Grok Build Cloud Agents

| | |
|---|---|
| **Environment** | Grok Build Cloud Agents (ephemeral cloud environments) |
| **Distribution** | Plain skills, **committed to the repository** |
| **Prerequisites** | A git repository you control; the TitanSkills source; Python 3.11+ for the installer |
| **Documented** | `/build/agents-window/skills`, `/help/ai-features/cloud-agents`, inspected 2026-12-16: project skills committed to the repository are always available to Cloud Agents. `~/.agents/skills` and unsynced local skills are **not** copied. "Sync Skills for Cloud Agents" syncs only `~/.cursor/skills` |
| **Locally validated** | The install layout |

## Install

```bash
python3 tools/install.py plan --scope cursor-project --project ~/my-project
python3 tools/install.py install --scope cursor-project --project ~/my-project --apply
```

Review the files, then commit and push yourself: `git add .cursor/skills`. TitanSkills never runs git. Commit `.cursor/skills/.groktitan-manifest.json` too if you want to use `update` later, or leave it out and treat the skills as plain files.

## Activate and verify

Start a Cloud Agent on that repository and ask it to list its skills. `doctor.py check --scope cursor-project --project ~/my-project` checks the files only.

## Limits

Cloud environments are ephemeral: anything Titan Memory writes is lost unless committed. Hooks and environment configuration for Cloud Agents live in `.cursor/` files per the docs; TitanSkills ships neither. A Grok Bot's saved skills do not reach Cloud Agents it delegates to (undocumented): use the [handoff template](grok-bot.md).

## Remove

Preview and apply the uninstall, then commit the deletion:

```bash
python3 tools/install.py uninstall --scope cursor-project --project ~/my-project --apply
```
