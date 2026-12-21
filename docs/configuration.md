# Configuration

TitanSkills has **no configuration file, no settings server and no hidden defaults**. Everything you can set is a command-line option of a local tool, one environment variable, or a plain sentence in your request. This page lists exactly those, with defaults, precedence and what happens on an invalid value. If a setting is not here, it does not exist.

TitanSkills never edits Grok's own configuration (`config.toml`, plugin settings, hooks, shell startup files or PATH).

## Installation settings (`tools/install.py`)

| Setting | Values | Default | Effect | Invalid value |
|---|---|---|---|---|
| `--scope` | `terminal-project`, `terminal-user`, `agents-project`, `agents-user`, `cursor-project`, `cursor-user` | none (you must choose a scope **or** `--dest`) | Picks the documented skills folder | argparse lists the valid choices (exit 2) |
| `--dest DIR` | any folder | none | Installs into exactly that folder instead of a scope | `/`, your home folder and very short paths are refused |
| `--project DIR` | a folder | none | Base for the `*-project` scopes (required for them) | error names the missing option |
| `--home DIR` | a folder | your home folder | Base for `agents-user` and `cursor-user`; for tests and previews | none |
| `--grok-home DIR` / `GROK_HOME` | a folder | `~/.grok` | Base for `terminal-user`. Precedence: `--grok-home`, then `GROK_HOME`, then `~/.grok` | none |
| `--skills a,b` | skill names | all nine | Installs a subset | unknown names are an error listing the valid ones |
| `--with-uses` | flag | off | Also installs sibling skills the chosen ones mention | none |
| `--from DIR` | a built package folder | the source tree | Installs from a package built by `package.py` | invalid or unsafe package: error, nothing written |
| `--apply` | flag | off (**preview**) | Without it nothing is written | none |
| `--on-conflict` | `abort`, `skip`, `overwrite` | `abort` | `abort`: stop on any conflict. `skip`: leave conflicting files. `overwrite`: save a `.groktitan-bak` copy, then replace | argparse error |
| `--allow-downgrade` | flag | off | Permits installing an older version over a newer one | otherwise exit 1 with both versions named |
| `--remove-modified` | flag (uninstall) | off | Also removes managed files you edited | without it edited files stay |
| `--json` | flag | off | Machine-readable result instead of text | none |

Where each scope writes:

| Scope | Folder |
|---|---|
| `terminal-project` | `<project>/.grok/skills` |
| `terminal-user` | `$GROK_HOME/skills`, else `~/.grok/skills` |
| `agents-project` | `<project>/.agents/skills` |
| `agents-user` | `~/.agents/skills` |
| `cursor-project` | `<project>/.cursor/skills` |
| `cursor-user` | `~/.cursor/skills` |

Security: the installer writes only inside the chosen folder, refuses symlinks and paths that escape it, and removes only files recorded in `.groktitan-manifest.json` whose content still matches. See [security architecture](security-architecture.md).

## Diagnostics (`tools/doctor.py check`)

`--scope` or `--dest` (one of them), `--project`, `--home`, `--grok-home` (as above), `--bundle DIR` (check a built package instead), `--also DIR` (repeatable: compare another skills folder to find duplicates), `--evidence FILE` (a `groktitan-evidence/1` file you wrote; it is reported as **claimed**, never as independently verified), `--json`. Exit 0 no errors, 3 errors, 1 unusable input. Doctor never writes.

## Packaging and release

- `tools/package.py build DIST --out DIR [--skills a,b] [--with-uses] [--zip FILE]`; `validate DIR [--json]`.
- `tools/release.py plan | check [--json] | build --out DIR | verify DIR [--json] | rehearse`. The version comes from `distribution/connect.json`, the only place it is set.
- `tools/website_data.py [--write | --check]`.

## Execution profile

There is no profile setting to store. Choose per request:

1. Say it ("use ECO", "use APEX"), or run the `/titan-eco`, `/titan-balanced` or `/titan-apex` command if you installed the native plugin.
2. Otherwise Core picks one from the task using the algorithm in [execution profiles](execution-profiles.md); `python3 tools/route.py` shows that choice for a task description.

A profile you name wins, except that required checks for risky work are kept (a note says so). Profiles are policies for the agent, not model settings.

## Memory

Titan Memory is **opt-in**: nothing is saved unless you ask. A saved file is plain JSON in your project, reviewable and deletable by you. `memory.py` only validates and reads. It never saves secrets or transcripts by design; check what is saved before committing it ([Titan Memory](titan-memory.md)).

## Context budget (advisory)

`tools/context_plan.py SPEC [--budget N]` warns when a route's estimated initial context exceeds N. It never fails or truncates. `benchmarks/context/thresholds.json` holds the project's own advisory targets for maintainers; it is not a user setting. Estimates are characters / 4, not provider usage.

## Optional tools

| Tool | Needs | Behaviour when missing |
|---|---|---|
| Helper scripts and installer | Python 3.11+ | Skills still load; helpers are unavailable |
| `layout_probe.mjs`, `interaction_probe.mjs` | Node and an existing Playwright | exit 3; nothing is downloaded |
| `clean_clone.py` Python matrix | `python3.11`, `python3.12`, `python3.13` on PATH | missing versions are listed as not run |

## Environment variables

`GROK_HOME` (above) is the only one TitanSkills's tools read for configuration. Evaluation tools pass a **reduced** environment to the processes they start, and never forward tokens. No tool reads credentials.
