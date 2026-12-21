# Titan Flux

`skills/titan-flux/` covers resource-aware execution: what to read, what to run and
what to keep, so that less work is wasted while every piece of evidence survives.
It does not control the provider's inference budget, rate limits or subscription
usage, and it never tries to work around them.

| Part | Kind | Status |
|---|---|---|
| `SKILL.md` (≈670 words): read in levels, honest output, no repeated work, scripts for rule-following, verification timing, reporting | Behavioural instruction | Implemented (M05) |
| `references/context.md`, `output.md`, `reuse.md` | Reference knowledge | Implemented |
| `scripts/compact_output.py` | Deterministic tool | Implemented, tested (F2) |
| `tools/context_plan.py` (repository tool, not shipped in the skill) | Deterministic planner | Implemented, tested (F1) |
| Automatic interception of host commands, a replacement shell, provider usage measurement | — | Not implemented, by design (ADR-021) |

## Modes

`context` (context), `output` (output), `reuse` (reuse), `long-task` (context,
reuse). Facets: `logs` adds output; `rules` adds reuse.

## Progressive Disclosure 2.0

Five levels, decided in ADR-020:

| Level | What | When it is read |
|---|---|---|
| L0 Discovery | Name and description of every installed skill | By the host, on every request (documented host behaviour) |
| L1 Essentials | Core `SKILL.md` | When TitanSkills activates |
| L2 Specialist | The routed entry points and their mode `core` files (+ facets at BALANCED and APEX) | Up front for the route |
| L3 On demand | Mode `deep` files, Core's situational references (routing, profiles, recovery, platforms, quality governor, completion report), entry points the route offers on demand | When the decision they cover comes up |
| L4 Evidence and tools | Scripts, logs, records, diffs | Run or read for a specific check; only bounded output enters context |

Specialists hand off to each other through Core's route and through their own
"Next" lines, so a sibling's entry point is read when its stage starts, not
before.

## Context planner

`python3 tools/context_plan.py SPEC.json [--root DIR] [--budget N] [--json]`
reads a route task (as for `tools/route.py`) plus the chosen `modes` and
`facets`, and lists the files to read up front and on demand, de-duplicated by
resolved path, with estimated sizes (characters / 4). A file with
`"routes": [...]` plans several specs. `--budget` is advisory: the plan reports
when it is exceeded and never drops a required file to fit. Broken or escaping
references are errors (exit 1). See `docs/context-efficiency-report.md`.

## Output compaction

`python3 skills/titan-flux/scripts/compact_output.py FILE|- [--exit-code N]
[--max-lines N] [--json-fields a,b] [--json]` compacts output that already
exists. It never runs a command. It:

- counts exact repeated lines instead of repeating them;
- drops progress lines and, when a test format is recognised (unittest, pytest,
  jest-like, go test), passing-test lines;
- always keeps errors, failures, warnings, security messages, whole tracebacks,
  one line of context around each, and the last three non-empty lines;
- extracts test totals and keeps the exit status;
- marks every omission with a count;
- leaves unrecognised output, malformed JSON and anything it can't classify
  in full, and reports binary or very large input as unsupported.

Reductions are reported in characters and lines. They are not token savings and
say nothing about provider usage.

## Limits

- The planner measures what the routing *asks* a host to load, not what a host
  loaded. Grok's actual context use is not observable from inside a skill.
- Compaction is pattern-based. An unusual failure line in an unrecognised format
  is kept because the whole output is kept; a recognised format with a new kind
  of failure line could in principle lose it. The F2 fixtures test the known
  cases only.
