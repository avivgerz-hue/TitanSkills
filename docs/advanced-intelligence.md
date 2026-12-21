# Advanced capabilities (Milestone 08)

M08 extends the existing nine skills; it adds no top-level skill (ADR-031). Everything here is
local, deterministic and bounded.

## What exists

| Area | Owner skill | Mechanism | Detail |
|---|---|---|---|
| Strategy | Core | `route.py` suggests a strategy (direct, debug, measure-first, architect, discover, incremental, staged, explore) and, with `--phases`, a phase plan, from structured metadata only | `skills/titan-core/references/strategy.md` |
| Planning records | Verify | `artifacts.py` kinds `task-plan` (dependency graph, cycles, evidence rules, order, ready tasks, critical path), `requirements` (priority, source, criteria, evidence, `--acceptance` cross-check), `handoff`, `strategy-change`, `state-model` | `skills/titan-verify/references/traceability.md` |
| Repository intelligence | Engineering | `repo_map.py`: import graph, entry points, test links, conventions, `--impact` | `skills/titan-engineering/references/reliability.md` |
| Patterns | Engineering | `patterns.py`: 14 pattern cards and 17 failure modes, returned only on a tag match, each with a reason | same |
| Design checks | Design | `static_check.py` (source-level HTML/CSS findings classed objective or candidate), issue classes and a bounded refinement queue in `design.py`, extra token statistics | `skills/titan-design/references/advanced.md` |

Ownership of shared facts follows ADR-018 and the table in the hand-off validator (for example
Verify owns acceptance, Product owns the brief); a hand-off is a bounded summary, not a transcript.

## Limits (read before relying on any result)

- Python imports are parsed with `ast`; JS/TS imports are approximate; sys.path-style links are
  guesses and labelled. "No dependents found" is not proof.
- Static design checks see source text only. No findings does not mean a design is good or accessible.
- A valid plan, requirement trace, hand-off or state model is well-formed, not wise or correct.
  The scenario files record such cases as documented known gaps.
- The strategy mapping is a judgment, not a measured optimum. Hosts may ignore it.

## Evidence

Tests: `tests/test_titan_intelligence.py`. Scenarios (category C, synthetic): `plan`, `requirements`,
`handoff`, `strategy-change` and `state-model` files in `benchmarks/suites/scenarios/` (60 cases,
5 documented gaps). They test validators, not model behaviour.

## Context cost

Advanced references are deep or on-demand and are not loaded for ordinary tasks. Planned initial
context grew by at most about 1 percent (table in `docs/context-benchmarking.md`), from three short
pointers in `SKILL.md` files.

## Deliberately not built

A tool that runs project tests, a language-server integration, learned or embedding-based
retrieval, and a self-scoring loop. Each would need execution, dependencies or live evidence.
