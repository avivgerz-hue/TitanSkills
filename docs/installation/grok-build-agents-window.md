# Grok Build Agents Window

| | |
|---|---|
| **Environment** | Grok Build Agents Window |
| **Distribution** | Plain skills (default), or the native plugin if you want the four commands. Not both |
| **Prerequisites** | The TitanSkills source on disk; Python 3.11+ for the installer and helpers |
| **Documented** | `/build/agents-window/skills`, `/plugins`, `/reference/plugins`, inspected 2026-12-16: project `.agents/skills/` and `.cursor/skills/`, user `~/.agents/skills/` and `~/.cursor/skills/`; manual invocation with `/`; `name` must match the folder name |
| **Locally validated** | Installer and package checks (Linux, synthetic folders) |

## Skills

```bash
python3 tools/install.py plan --scope agents-project --project ~/my-project
python3 tools/install.py install --scope agents-project --project ~/my-project --apply
```

User-wide, shared with the Terminal UI: `--scope agents-user`. For the `.cursor` folders use `cursor-project` or `cursor-user`. Use one location only.

## Native plugin (adds commands)

```bash
python3 tools/package.py build native-plugin --out ./groktitan-plugin
python3 tools/package.py validate ./groktitan-plugin
```

Then add the folder through the host's documented plugin flow (a local folder or a marketplace you control). It contains `.cursor-plugin/plugin.json`, `skills/` and four commands: `titan-eco`, `titan-balanced`, `titan-apex`, `titan-handoff`. The installer does not install plugins or touch plugin settings. A marketplace layout (`package.py build marketplace`) is a layout, not a listing; TitanSkills submits nothing.

## Verify and activate

```bash
python3 tools/doctor.py check --scope agents-project --project ~/my-project
```

Checks files only. Then ask the host to list skills or type `/titan-core`.

## Remove

Skills: `python3 tools/install.py uninstall --scope agents-project --project ~/my-project --apply` (preview first by leaving off `--apply`). Plugin: remove it through the host's plugin settings.
