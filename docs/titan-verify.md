# Titan Verify

`skills/titan-verify/` supplies verification *methods*. Titan Core keeps the quality
governor (required checks per category, completion statuses, stopping rules) in
`skills/titan-core/references/quality-governor.md`. The registry's `verify`
capability loads both: Core's governor through qualified references
(`titan-core:references/...`, ADR-017) and the Verify skill's entry point. There
is one governor, not two.

The router puts the Verify entry point in `load` only at APEX
(`reference_profiles` in the registry). At BALANCED it is offered on demand, and
the agent reads it when it writes an acceptance contract or an evidence record.
Since M05 the governor and completion report are `on_demand` at every profile
(ADR-020): Core's `SKILL.md` carries the blocking list, statuses and report
template, and the agent opens the governor when a check fails or can't run.

| Part | Kind | Status |
|---|---|---|
| `SKILL.md` (≈990 words): modes, Given/When/Then criteria, gates mapped to Core checks, result vocabulary | Behavioural instruction | Implemented |
| `references/acceptance.md`, `tests.md`, `evidence.md`, `false-completion.md` | Reference knowledge | Implemented |
| `scripts/artifacts.py` | Deterministic software: the shared validator for all record kinds | Implemented, tested (`tests/test_titan_verify.py`) |
| `scripts/freshness.py`, `scripts/consistency.py` | Evidence reuse classification and cross-record contradictions (M09) | Implemented, tested (`tests/test_titan_unification.py`) |

## Modes

| Mode | Loads | Deep, on demand |
|---|---|---|
| quick | nothing (the SKILL.md gate table suffices) | tests |
| feature | acceptance, tests | evidence |
| bugfix | tests | false-completion |
| application | acceptance | tests, evidence, false-completion |
| integration | tests, evidence | acceptance |
| completion-audit | false-completion, evidence | none |

Facets: `record` and `live` add evidence; `claims` adds false-completion.

## Acceptance contract

Criteria are written as Given/When/Then with an observable outcome, a level
(`required` or `recommended`), a gate and a method. Once agreed, the contract is
stable. Removing a criterion, lowering it from required, dropping `live_required`
or changing its expected outcome must be logged in `changes` with a reason;
removing or weakening also needs `approved_by`. `artifacts.py acceptance FILE
--baseline OLD` detects silent changes.

## Evidence and gates

See [verification-evidence.md](verification-evidence.md) for the full contract.
The gates are functional, regression, build, type, design, accessibility, security,
integration, data and performance. Each gate accepts only certain evidence types,
so, for example, a judgment can't pass a regression gate and a mock can't pass a
criterion that requires a live service.

## False-completion patterns

`references/false-completion.md` lists claims that don't match their evidence:
"tests pass" after running a subset, "works" from a mock, "production-ready" without
the production checks, "fixed" without reproducing the failure, unchanged-looking
output after a refactor without a comparison, and similar. The completion-audit mode
checks a report against them.
