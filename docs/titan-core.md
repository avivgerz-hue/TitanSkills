# Titan Core

Status: **implemented (Milestone 02).** Titan Core is the always-on
part of TitanSkills: it classifies a task, picks the minimum sufficient capability
set and a workflow profile, defines checks and completion, and stops.

It has two halves. Keep them apart when you read claims about it:

| Half | What it is | Where | How it is verified |
|---|---|---|---|
| **Behavioural instructions** | Text the host agent reads and follows | `skills/titan-core/SKILL.md`, `references/*.md` | Consistency tests against the registry (deterministic). Whether an agent *follows* them is **not yet verified** (live evals pending, see `benchmark-methodology.md`) |
| **Deterministic software** | Standard-library Python tools | `tools/*.py` | Unit tests (`tests/`), including 38 simulated routing fixtures |

## Execution loop

Understand → Select → Discover → Criteria → Execute → Verify → Refine → Complete.

| Shortcut | Trigger | Path |
|---|---|---|
| Simple | ECO, clear request | Understand → Execute → Verify → Complete |
| Complex | APEX or multi-stage | Criteria written first; Verify after each stage |
| Ambiguous | A choice that changes the deliverable | Ask one question, or state an assumption, before deep Discover |
| Blocked | Missing permission, credential, tool or decision | Report `blocked`; finish the independent parts |
| Debugging | bugfix | Reproduce → one hypothesis at a time → recovery policy |

## Components

| Component | Doc | Skill file | Tool |
|---|---|---|---|
| Capability registry | [capability-registry.md](capability-registry.md) | `registry.json` | `tools/titan_registry.py` |
| Classification and routing | [capability-registry.md](capability-registry.md#routing) | `references/routing.md` | `tools/route.py` |
| Execution profiles | [execution-profiles.md](execution-profiles.md) | `references/profiles.md` | `tools/route.py` |
| Quality governor | [quality-governor.md](quality-governor.md) | `references/quality-governor.md` | `tools/validate_record.py` |
| Context policy | [context-policy.md](context-policy.md) | `SKILL.md` "Work lean" | `tools/context_audit.py` |
| Platform model | [platform-capabilities.md](platform-capabilities.md) | `references/platforms.md` | `tools/route.py` (`platform`, `host_capabilities`) |
| Failure recovery and uncertainty | this page | `references/recovery.md` | none |

## Why semantic judgment plus a deterministic router

Keyword routing fails on paraphrase and is trivially steerable by text inside
the task. The agent judges the task's *dimensions* (category, complexity, risk,
and so on), which is something models do well. A deterministic function then maps
those dimensions to capabilities, checks and a profile, which is something code
does reproducibly. `tools/route.py` ignores free text (`description`, `id`), so
injected wording cannot change a route. A test asserts this for every fixture.

The agent does not need to run the tool. `SKILL.md` and `references/routing.md`
contain the same rules in prose, and tests keep their tables identical to the
registry.

## Failure recovery and uncertainty (summary)

- At most two attempts on the same failure, then one materially different
  approach, then report. "Progress" means a check result changed.
- Permission refusals are final for that action. Never route around them.
- Investigate when it's cheap, assume and state it when the cost of a mistake is
  low, ask when the choice is costly or about the user's preferences. Never
  invent facts.

Full table: `skills/titan-core/references/recovery.md`.

## Resource-aware execution

- Context: search first, read ranges, reuse established facts. Bound tool output,
  but keep errors, warnings and security lines in full.
- Tool calls: batch independent calls, and never repeat an unchanged check.
- Planning: gated by profile (none, short, or written).
- Subagents: only for independent parallel work.
- Refinement: budgeted by profile (0 / 1 / 2).

These rules reduce *opportunities* for waste. Reducing one
metric can raise another: shorter output can cause extra calls.

## Execution records

An optional, local JSON summary (status, checks with evidence, acceptance
criteria, limitations, measurements or `"unavailable"`). There is no telemetry
and nothing is sent anywhere. The record holds no prompts, transcripts or
secrets, and `tools/validate_record.py` rejects those. See
[quality-governor.md](quality-governor.md#execution-records).
