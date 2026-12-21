# Use TitanSkills with any AI agent

TitanSkills is a set of standard Agent Skills (specification at `agentskills.io/specification`): folders with a `SKILL.md` plus references and small helper scripts. Any agent that reads Agent Skills can use them. Only the install folder differs between tools.

## Quick start in any folder

This works for every agent, because only the folder changes:

1. Find the folder your agent loads skills from in its own documentation. Examples: `.agents/skills`, `.claude/skills`, `.cursor/skills`, `.grok/skills`.
2. Preview the install into that folder. Nothing is written yet:

```bash
python3 tools/install.py plan --dest ~/my-project/.agents/skills
```

3. Apply it, then check the files:

```bash
python3 tools/install.py install --dest ~/my-project/.agents/skills --apply
python3 tools/doctor.py check --dest ~/my-project/.agents/skills
```

Windows PowerShell uses `python` and a Windows path:

```powershell
python tools/install.py plan --dest "$HOME\my-project\.agents\skills"
python tools/install.py install --dest "$HOME\my-project\.agents\skills" --apply
```

4. Start your agent from inside `~/my-project` and ask for work as usual. If your agent supports slash commands for skills, type `/titan-core` to use the core skill by name.

Replace `~/my-project/.agents/skills` with the folder from step 1. To remove everything the installer wrote, run the same command with `uninstall --apply`.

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
