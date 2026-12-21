# Getting started

TitanSkills is a set of nine Agent Skills (Markdown plus small Python helpers) for Grok Build, and a text kit for Grok Bot. It does not change Grok's model and needs no API key. This page is the shortest safe path from "what is this" to "installed and checked".

Version of this checkout: see `distribution/connect.json` (a **technical preview**, not a stable release).

## 1. Pick what you need

| You use | Choose | Why |
|---|---|---|
| Grok Build (Terminal UI or Agents Window) | **Plain skills** (default) | The documented skills folders; the installer previews every change |
| Grok Build Agents Window, and you want slash commands | **Native plugin** | Adds `/titan-eco`, `/titan-balanced`, `/titan-apex`, `/titan-handoff`. Do not also install plain skills |
| Grok Build Cloud Agents | **Plain skills, committed to the repository** | Only project skills in the repo reach Cloud Agents |
| Grok Bot | **Bot kit** (text, not an install) | Bot has no documented `SKILL.md` import. See [Grok Bot](installation/grok-bot.md) |
| A plugin host that follows the Agent Plugins standard | Portable agent plugin | Same skills, `plugin.json` form |
| You run your own plugin marketplace | Marketplace layout | A layout only. It is not a listing and nothing is submitted |

Install **one** distribution per skill. A second copy can make a host list each skill twice.

Only want part of it? Skills work alone. Examples (each previews first):

| Focus | Add to the install command |
|---|---|
| Design only | `--skills titan-design` |
| Engineering | `--skills titan-core,titan-engineering,titan-verify --with-uses` |
| Workflow and research | `--skills titan-workflow,titan-research,titan-memory --with-uses` |
| Everything | nothing |

A subset changes which instructions exist on disk. It does not change the model.

## 2. Check prerequisites

- **To use the skills:** nothing but a Grok Build surface that reads skills folders.
- **For the helper scripts and installer:** Python 3.11 or newer on your PATH (`python3 --version`). Tested on 3.11, 3.12 and 3.13. The tools use only the standard library and never download anything.
- **Optional:** Node and an existing Playwright for the layout and interaction probes ([browser tooling](#optional-browser-tooling)). Skills load without them.

## 3. Preview, approve, apply

Get the source (`git clone https://github.com/avivgerz-hue/TitanSkills`, or download the repository) and run the commands from its root. `~/my-project` stands for **your** project folder (replace it); `--project` names where `.agents/skills` is created. Nothing is written unless you add `--apply`.

```bash
python3 tools/install.py plan --scope agents-project --project ~/my-project
```

Scopes: `terminal-project`, `terminal-user`, `agents-project`, `agents-user`, `cursor-project`, `cursor-user`. [Configuration](configuration.md) lists where each one writes.

The preview prints the destination, the version, the skills, the number of files to create and any conflicts, then the exact command that applies it. Read it. Apply with:

```bash
python3 tools/install.py install --scope agents-project --project ~/my-project --apply
```

An existing file of yours is never overwritten silently. Conflicts stop the run; see [conflicts](installation/troubleshooting.md#conflicts).

## 4. Check the result

```bash
python3 tools/doctor.py check --scope agents-project --project ~/my-project
```

Doctor is read-only. It reports each problem with its impact and the next step.

## 5. Activate and look

Start or reload your Grok Build session and ask it to list its skills, or invoke one by name (`/titan-core`). The page that applies to you gives the surface-specific steps: [Terminal UI](installation/grok-build-terminal.md), [Agents Window](installation/grok-build-agents-window.md), [Cloud Agents](installation/grok-build-cloud.md), [Grok Bot](installation/grok-bot.md), [by hand](installation/manual.md).

## 6. Choose a profile

Say it in your request, or use the plugin commands.

| Profile | Use for | Example |
|---|---|---|
| ECO | A small, clear change | "Fix the off-by-one in `paginate()`" |
| BALANCED (default) | A normal feature or interface improvement | "Add CSV export to the reports page" |
| APEX | A substantial or high-stakes deliverable | "Plan and build a booking app with accessibility checks" |

Profiles are behavioural policies for the agent. They do not change Grok's model, reasoning setting or usage limits, and none of them promises savings or better output. Details: [execution profiles](execution-profiles.md).

## 7. See what it does without a model

These run locally, deterministically, with no model and no network. They show the framework's tools, not Grok's behaviour.

```bash
echo '{"category":"bugfix","risk":"high"}' | python3 tools/route.py -
```

Shows which profile and skills a high-risk bug fix selects, and why.

```bash
python3 tools/context_plan.py benchmarks/context/routes.json
```

Shows which files each representative route would ask a host to load, as estimated tokens (characters / 4, not provider usage).

```bash
python3 skills/titan-design/scripts/contrast.py "#767676" "#ffffff"
```

Calculates a WCAG contrast ratio.

```bash
python3 skills/titan-engineering/scripts/patterns.py select --tag retry
```

Retrieves a reviewed engineering pattern with a way to verify it.

```bash
python3 skills/titan-workflow/scripts/workflow.py validate skills/titan-workflow/data/workflows/csv-cleanup.json
```

Validates a workflow contract (its steps are never executed).

More: [examples](examples.md).

## 8. Update and remove

```bash
python3 tools/install.py update --scope agents-project --project ~/my-project
python3 tools/install.py uninstall --scope agents-project --project ~/my-project
```

Both preview by default; add `--apply` to act. Update replaces only files you have not changed. Uninstall removes only files the manifest lists and that are unchanged; anything you edited stays and is named. Unrelated files in the same folder are never touched. Recovery cases: [troubleshooting](installation/troubleshooting.md).

## Optional browser tooling

`layout_probe.mjs` and `interaction_probe.mjs` (in `skills/titan-design/scripts/`) open **local** pages only. They need Node and a Playwright you already have; TitanSkills never downloads browsers. They exit 3 when Playwright is missing. The interaction probe checks the expectations you write in a spec file. Without such expectations TitanSkills cannot tell that a button is dead.

## Evaluating or contributing

Fresh-clone checks and release gates: [release process](release-process.md). Contributing: [CONTRIBUTING.md](../CONTRIBUTING.md). Running a benchmark candidate executes code with your permissions and there is **no sandbox**; read [community evaluation](community-evaluation.md) first.
