# Use TitanSkills with any AI agent

TitanSkills is a set of standard Agent Skills (specification at `agentskills.io/specification`): folders with a `SKILL.md` plus references and small helper scripts. Any agent that reads Agent Skills can use them. Only the install folder differs between tools.

## Pick the folder your agent reads

Look in your agent's documentation for where it loads skills from, then use the matching scope. Preview first (nothing is written without `--apply`):

| Your agent reads | Scope | Folder |
|---|---|---|
| `.agents/skills/` (the shared cross-tool convention described in the Agent Skills client guide at `agentskills.io`) | `agents-project`, `agents-user` | `<project>/.agents/skills`, `~/.agents/skills` |
| `.claude/skills/` | `claude-project`, `claude-user` | `<project>/.claude/skills`, `~/.claude/skills` |
| `.cursor/skills/` | `cursor-project`, `cursor-user` | `<project>/.cursor/skills`, `~/.cursor/skills` |
| `.grok/skills/` | `terminal-project`, `terminal-user` | `<project>/.grok/skills`, `~/.grok/skills` |
| Any other folder | `--dest PATH` | the folder your agent's documentation names |

macOS and Linux:

```bash
python3 tools/install.py plan --scope claude-project --project ~/my-project
python3 tools/install.py install --scope claude-project --project ~/my-project --apply
python3 tools/doctor.py check --scope claude-project --project ~/my-project
```

Windows PowerShell:

```powershell
python tools/install.py plan --scope claude-project --project "$HOME\my-project"
python tools/install.py install --scope claude-project --project "$HOME\my-project" --apply
python tools/doctor.py check --scope claude-project --project "$HOME\my-project"
```

For an agent with its own folder, replace `--scope ... --project ...` with `--dest "<folder>"`. Uninstall removes only what the installer wrote.

## Agents without a skills folder

Chat assistants and tools that cannot load a skills folder can still use the guidance as pasted instructions. The [Grok Bot kit](grok-bot.md) is plain text: copy it into the assistant and ask it to follow it. Scripts do not run in that mode.

## What this page does not do

It lists the folders that the Agent Skills guide and each tool's documentation describe. If your agent is not in the table, check its documentation for the skills folder and use `--dest`. Open an issue to have a tool added to the table, with a link to its documentation.
