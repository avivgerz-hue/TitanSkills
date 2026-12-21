# Titan Connect

Titan Connect turns the canonical `skills/` folder into things you can install, and checks the result. It does not change what the skills say.

**Status (M06, 2026-12-16):** implemented and tested on synthetic folders. Every compatibility statement is either documented by an official page (cited) or checked statically by this repository's tests. See [compatibility-matrix.md](compatibility-matrix.md).

## Architecture

```
skills/                 canonical source, the only place skills are edited
adapters/grok-build/    4 command files for the native plugin
adapters/grok-bot/      6 authored module briefs + handoff template
distribution/           connect.json (packaging config), compat.json (matrix data)
tools/package.py        build + validate distributions (generated, never hand-edited)
tools/install.py        plan / install / update / uninstall / list / verify
tools/doctor.py         read-only diagnosis with four evidence levels
tools/connect_lib.py    shared, standard-library helpers
```

Build output goes wherever you point `--out`; nothing generated is committed. Zips are byte-reproducible. Each package has `groktitan-package.json` with a SHA-256 for every file. That catches accidental edits and corruption. It is **not** protection against a malicious package: whoever can change the files can change the inventory.

## Which package to use

| You use | Take | Why |
|---|---|---|
| Grok Build Terminal or Agents Window, want skills only | `skills` via `install.py` | Smallest; installs to documented skill folders; tracked by a manifest |
| Grok Build and want `/titan-eco` etc. | `native-plugin` | Adds 4 commands |
| An Agent Plugins compatible host | `agent-plugin` | `plugin.json` + `skills/` per the open spec |
| Team marketplace repo | `marketplace` | Layout only. **Not submitted anywhere**; submission is manual and yours |
| Cloud Agents | commit `skills` output into the repo (`.cursor/skills/`) | Documented route; home-folder skills are not synced |
| Grok Bot | `bot-kit` | Text briefs you paste into the Bot to save as skills. No `SKILL.md` import is documented |

Never install the portable and native plugin at once: the same skills would load twice. `package.py validate` rejects a package root holding both manifests; the installer only writes skill folders, never plugin manifests.

## Context overhead

Measured by the repository's own estimator (characters / 4, not a Grok tokenizer):

- Packaged `agent-plugin` gives the **same** initial and expanded estimates as the source tree on all 8 benchmark routes (test `test_packaged_context_equals_source_context`).
- Native additions: 4 command files, 318 words in total, and a 581-byte manifest.
- Package sizes (uncompressed): agent-plugin 82 files / ~716 KB, native-plugin 86 / ~740 KB, skills 80 / ~708 KB, marketplace 88 / ~756 KB, bot-kit 11 / ~52 KB. Size on disk is not context cost; only descriptions load up front.

## Decisions

- **Profiles** (ECO, BALANCED, APEX) are a workflow policy, not a model setting. They are selected by saying so in the request, or with the native commands. There is no TitanSkills config file because no documented host mechanism would read it (ADR-025).
- **Hooks, MCP servers and subagents: evaluated, not shipped.** Hooks are per-surface and differ in format, need trust steps, and nothing in Titan needs them. No shipped file can request more permission. A future hook would be off by default with a no-hooks mode.
- **SDK harness: deferred.** The SDK needs an API key and bills runs. See [runtime-validation.md](runtime-validation.md).
- **Doctor never infers live evidence.** `HOST_DISCOVERED` and `LIVE_VERIFIED` appear only if you supply an evidence file, and even then are shown as "claimed, not independently checked".

## Commands

```bash
python3 tools/package.py list
python3 tools/package.py build skills --out /tmp/titan-skills
python3 tools/package.py validate /tmp/titan-skills
python3 tools/install.py plan --scope agents-project --project ./myapp
python3 tools/install.py install --scope agents-project --project ./myapp --apply
python3 tools/doctor.py check --scope agents-project --project ./myapp
```

`plan` and any command without `--apply` write nothing. See [installation/](installation/manual.md) for each surface.

## Limits

Windows paths are handled with `pathlib` and tested only on Linux. Interrupted installs finish on the next run (roll-forward); the installer is not claimed to be transactional. Two processes installing at once are not supported.

## Release tooling (M12)

`tools/release.py` builds one deterministic zip per distribution plus `SHA256SUMS` and `release-manifest.json`, verifies them, and runs local release gates. It never publishes, uploads, tags or signs, and artifacts are labelled unsigned. See [release process](release-process.md), [provenance](provenance.md) and, for choosing a distribution, [getting started](getting-started.md).

