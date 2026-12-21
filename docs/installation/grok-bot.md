# Grok Bot

| | |
|---|---|
| **Environment** | Grok Bot |
| **Distribution** | **Bot kit**: text you paste. It is not an installation and not a native `SKILL.md` plugin |
| **Prerequisites** | Python 3.11+ to build the kit (or read the briefs from `adapters/grok-bot/modules/`) |
| **Documented** | `/grok-bot/skills-routines-and-automations`, `/bots`, `/how-grok-bot-works`, inspected 2026-12-16: a Bot saves skills from written instructions or a completed task; private skills form one library shared across your Bots and can be published to a team. **No `SKILL.md` import is documented** |

## What the kit contains

```bash
python3 tools/package.py build bot-kit --out ./titan-bot-kit
```

Six briefs, each under about 420 words, with no references to local files:

| Brief | Use it for (from the brief's own "when to use") |
|---|---|
| `titan-core-lite` | Multi-step requests where effort should match the task: quick for small, more care for bigger or riskier |
| `titan-research` | Technical or factual research you will rely on: comparing options, checking how a tool works |
| `titan-product` | Planning an app, feature or site: turning an idea into requirements someone can build and check |
| `titan-verify` | Before something is called finished, and when you ask whether work meets its requirements |
| `titan-workflow` | Reports and documents, cleaning or summarising a table, turning a task that worked into a repeatable procedure |
| `titan-build-handoff` | You want an app or site built and the Bot will delegate the build: write the requirements first |

Plus `handoff-template.md` and an `INDEX.json`. Each brief records a checksum of the skill it adapts; the packager warns if that skill changed and the brief may be stale.

## Use

1. Open one brief and paste it to your Bot with a request such as "Save this as a skill".
2. Read what the Bot saved and adjust it. Keep it short: do not paste every brief at once; each saved skill adds text the Bot may load.
3. Run it on a small task before relying on it.
4. Choose an execution profile by saying it in the request (ECO for a small task, BALANCED by default, APEX for a substantial one). These are working styles, not model settings.

## Handing app-building to Build

A Cloud Agent sees only the text you give it, not your Bot's saved skills or conversation (inheritance is undocumented). Fill in `handoff-template.md`, remove anything private, and include it in the delegation. It carries the brief, acceptance contract and stated limitations explicitly.

## What is unavailable here

The deterministic helpers (contrast, repo map, patterns, registry, release tools), file-based memory, and any claim of automatic persistence or automatic transfer. How well a Bot selects a saved skill is undocumented. A Bot template link exposes the Bot's skills publicly (documented); TitanSkills never creates one.

## Remove

Delete the saved skills in your Bot's skills library. TitanSkills has no access to them.
