# Evaluation framework (Milestone 07)

Milestone 07 was completed with **zero monetary expenditure and zero live model requests**. No Grok Build, Grok Bot, Cloud Agent or other model session was started, no credentials were used, and no limit was bypassed. Everything here is a local, deterministic, offline check.

## What is and is not evidence

| Category | Meaning | Status in M07 |
|---|---|---|
| A | Static: files, schemas, metadata, structure | produced |
| B | Deterministic: local scripts with fixed inputs and outputs | produced |
| C | Synthetic scenario: invented inputs that probe a validator | produced, always labelled synthetic |
| D | Documentation-supported: an official source says so, not tested here | recorded with source and date |
| E | Live runtime: TitanSkills observed working in a real Grok host | **pending, none exists** |
| F | Live comparative: matched runs of two arms with the same model | **pending, none exists** |

A claim may rest on A to C only for what those categories can show (structure, determinism, validator behaviour). Nothing in A to D can show that a skill makes a model produce better work. `docs/claims-registry.json` records each public claim with its category and status; `docs/claims-policy.md` sets the rules.

## Parts

- **Records.** `groktitan-experiment/1` manifests and `groktitan-result/1` results (`benchmarks/harness/evidence.py`). A missing measurement is `null`, never 0. A synthetic record cannot claim live evidence, and a status must agree with its acceptance counts.
- **Benchmark integrity.** `benchmarks/suites/catalog.json` and `lock.json` pin each benchmark's prompt, fixture, acceptance, reference and checklist by SHA-256. This detects edits. It is not tamper-proof and not a sandbox.
- **Splits.** Development benchmarks may be used to build skills. Holdout benchmarks (design g to i, engineering i to k) must not be used to tune skills. Skills must not contain benchmark ids (a test enforces this).
- **Scenario suite.** 154 synthetic cases across twelve validator areas (M08 added task-plan, requirements, handoff, strategy-change and state-model; M09 added evidence-freshness), with 16 documented known gaps (accepted by design, listed so no one mistakes them for coverage).
- **Local measurements.** `python3 tools/titan_eval.py run-local` writes `benchmarks/results/local-measurements/local-eval.json` and `docs/local-evaluation-report.md`. See `docs/local-evaluation-report.md`.
- **Comparison and statistics.** Descriptive only. A comparison is refused when benchmark version, fixture, prompt or model differ. Percent change is undefined for a zero or missing baseline. No composite score, no significance claims from small samples.
- **Manual import.** Results from a person who ran a live test are validated and stored, labelled as supplied rather than observed (`docs/manual-result-import.md`).
- **Human review.** Blinded ids, local review form, per-dimension aggregation with disagreement flags (`docs/design-evaluation.md`).
- **Ablation.** Generation of skill sets for stock, core only, specialist only, core plus specialist and full; nothing is run (`docs/benchmark-protocol.md`).
- **Claims, register, taxonomy.** `docs/claims-registry.json`, `docs/improvement-register.md`, and the failure taxonomy in `docs/benchmark-protocol.md`.

## Commands

```bash
python3 tools/titan_eval.py run-local --json-out benchmarks/results/local-measurements/local-eval.json --report-out docs/local-evaluation-report.md
python3 tools/titan_eval.py integrity            # --write refreshes the lock after an intended benchmark change
python3 tools/titan_eval.py scenarios
python3 tools/titan_eval.py claims
python3 tools/titan_eval.py register --write
```

## Limits of this milestone

- Skills were not changed, so the context numbers equal the Milestone 05 recordings.
- Token figures are estimates (characters divided by 4). Provider tokens and subscription usage are NOT MEASURED.
- The synthetic demo records in `benchmarks/results/synthetic-demo/` are invented. They test the tooling and say nothing about Grok.
- The CI workflow was added but has not been executed.

## M10 commands

`list`, `describe`, `coverage`, `suites`, `checks`, `suite`, `controls`, `gaps`, `reproduce`, `snapshot`, `history`, `observatory`, `public-evidence`, `timing`, `ablation-matrix`. See `docs/comprehensive-evaluation.md`.
