---
name: titan-flux
description: Resource-aware execution that wastes less work without hiding evidence. Use it when a task is long, the repository or tool output is large, usage is limited, the same checks or searches keep repeating, or many records follow fixed rules. It loads relevant context in stages, keeps logs compact while preserving every failure and warning, reuses results only while their inputs are unchanged, and hands repetitive rule-based work to scripts. It never evades provider or usage limits.
license: MIT
compatibility: Companion to titan-core; works alone. Optional script needs Python 3 (standard library). Uses only the host's normal tools.
metadata:
  project: titanskills
  version: "0.5.0-draft"
  status: experimental
---

# Titan Flux

Spend context and tool calls where they change the result. The aim is less
wasted work, not less verification and not a way around limits.

Titan Core (`titan-core`) owns profiles, checks and statuses; Titan Verify owns
what counts as evidence. Flux decides what to read, run and keep.

## Boundaries

- Never bypass, rotate or evade provider, subscription, rate or permission
  limits. Flux works inside what the host allows.
- Never drop an error, failure, warning, security message or stack trace to
  save space. When you cut output, say so and say where the full output is.
- Never reuse a result whose inputs changed. Never skip a required check, a
  security check or a check the user asked for in the name of efficiency.
- Sizes you report are what you measured: characters, lines or bytes. Don't
  call them token or usage savings without the provider's own numbers.

## Load only what the problem needs

| Mode | When | References |
|---|---|---|
| `context` | large repository, unfamiliar codebase, or a long reference set | context |
| `output` | long logs, test runs, builds, listings or JSON | output |
| `reuse` | repeated searches, reads, runs or reviews; rule-based records | reuse |
| `long-task` | work that spans many steps or sessions | context, reuse |

| Facet | Adds |
|---|---|
| logs: a tool prints more than you need to read | output |
| rules: many records follow explicit rules | reuse |

Files are in `references/`; BALANCED and APEX add facets; `deep` files in `data/reference-index.json` wait for their decision.

## 1. Read in levels

Start with structure and stop as soon as you can act:

1. Project shape: manifests, entry points, the folder you will change.
2. Search for the symbol, route, message or test the task names.
3. Read the smallest region that answers the question.
4. Follow a dependency only when the change crosses it.

Skip dependency folders, build output, binaries, old logs, generated code and
secrets files unless the task is about them. `references/context.md` has the
level model, the staged loading of skills and the handoff between them.

## 2. Keep tool output small and honest

Filter before reading: ask the tool for a summary or the failures only, or pipe
it through a limit. When output is already long, compact it so that every
distinct failure, warning, location and the exit status survive. Repeated
identical lines may be counted instead of repeated. If you can't tell what the
output means, keep it as it is. `scripts/compact_output.py` does this from a
file or stdin, without running anything, and reports what it changed.

## 3. Don't do the same work twice

Before repeating a read, search, install, build or check, ask: did any input
change since the last result? If not, reuse the result and say so. If yes, or
you can't tell, run it again. A test result is current only for the code it
ran against. A failed command repeated unchanged fails again: change something
first (see Core's recovery rules).

## 4. Let software do the rule-following

Sorting, deduplicating, totals, schema checks, renames by an explicit rule,
CSV or JSON transforms and contrast checks belong in a script or an existing
tool, not in your head. Keep the script narrow, give it explicit inputs and
outputs, test it on a sample and read its output. Judgment, taste and ambiguous
cases stay with you. `references/reuse.md` has the decision rules.

## 5. Verify at the right time

During small local edits, run the focused test. Widen to the suite when a
shared interface, dependency or configuration changed, and always run the
required final checks before you report. In visual work, re-inspect the
screens that changed and stop when the criteria pass.

## Report

Say what you deferred or reused, and why. State sizes as measured ("log cut from
4,812 to 61 lines; 3 failures and 2 warnings kept"), never as token savings.
