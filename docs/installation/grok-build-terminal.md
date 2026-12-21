# Grok Build Terminal UI

| | |
|---|---|
| **Environment** | Grok Build Terminal UI |
| **Distribution** | Plain skills (default). The native plugin is experimental here: the docs page does not describe the plugin manifest or `commands/` for the Terminal UI |
| **Prerequisites** | The TitanSkills source on disk; Python 3.11+ for the installer and helpers |
| **Documented** | `/build/features/skills-plugins-marketplaces`, inspected 2026-12-16: skills load from `./.grok/skills/` (walking up to the repo root), `~/.grok/skills/`, enabled plugins' `skills/`, `[skills] paths` in `~/.grok/config.toml`, and `~/.agents/skills/` |
| **Locally validated** | The installer on synthetic folders (Linux) |

## Install

Run from the TitanSkills checkout; `~/my-project` stands for your project (replace it). Nothing is written until `--apply`.

```bash
python3 tools/install.py plan --scope terminal-project --project ~/my-project
python3 tools/install.py install --scope terminal-project --project ~/my-project --apply
```

User-wide: `--scope terminal-user` (uses `$GROK_HOME` if set, else `~/.grok`; override with `--grok-home`). Both local Build surfaces: `--scope agents-user`. Install into **one** place only, or the host may list skills twice.

Fewer skills: add `--skills titan-core,titan-design --with-uses`, or disable some with the host's documented `[skills] disabled` setting. TitanSkills does not edit `config.toml`.

## Activate and verify

```bash
python3 tools/doctor.py check --scope terminal-project --project ~/my-project
```

That checks files only. To see whether the host discovered the skills, ask it to list them (the docs mention `grok inspect` for config sources) and invoke `/titan-core`. If you record what you saw, save an evidence file ([runtime validation](../runtime-validation.md)); doctor reports it as **claimed**, never as verified.

## Limits

Project hooks need `/hooks-trust` per the docs; TitanSkills ships no hooks.

## Remove

```bash
python3 tools/install.py uninstall --scope terminal-project --project ~/my-project
python3 tools/install.py uninstall --scope terminal-project --project ~/my-project --apply
```

The first command previews. Only manifest-listed, unchanged files are removed; files you edited stay and are listed; unrelated files are never touched.
