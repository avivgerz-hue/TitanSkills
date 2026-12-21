# Benchmark protocol (prepared, not run)

Nothing in this document has been executed against a model. It defines how a future, authorized live comparison should be run so its result can be trusted.

## Controlled comparison

1. Pick a benchmark from `benchmarks/suites/catalog.json`; record its version and verify the lock.
2. Hold fixed: model, host surface and version, tools, starting files, prompt (byte-identical), time or request budget. Record them in a manifest; unknowns are null.
3. Arms: `stock` (no TitanSkills) and `titan`. Randomize order; use a fresh workspace per run.
4. Use development benchmarks for tuning. Use holdout benchmarks once per skill version for evaluation, and never edit skills in response to a holdout failure without declaring that benchmark contaminated.
5. Repeat each arm several times where budget allows; report every run including failures. With fewer than about 10 runs, call results preliminary. Do not compute composite scores.
6. Run acceptance tests with `benchmarks/run_acceptance.py`; capture design artifacts with `benchmarks/protocols/capture.mjs`; have blinded human review (`titan_eval.py blind`, review form) for subjective design judgments.
7. Import results with `titan_eval.py import`; compare with `titan_eval.py compare` (refused if not comparable).

## Ablation

`python3 tools/titan_eval.py ablation SPECIALIST` lists skill sets: stock, core only, specialist only, core plus specialist, full. Run each under the controlled procedure above to learn which component accounts for a difference. Specialist-only has no routing and may behave worse; that is a result, not a failure of the study.

## Failure taxonomy

Observed in local work (usable in any record): package, installation, reference, routing, context-overhead, diagnostic-loss, memory, verification, workflow, host-limitation, evaluation.
Future live categories (only in E or F records): future-live-activation, future-model-quality. They name hypotheses to look for; neither has been observed.

## Live smoke tests

S1 to S10 in `docs/runtime-validation.md` are all **NOT RUN**.

## M10 additions

Future live comparisons must distinguish four levels and never mix them: model (same model, different host), product (stock Grok Build or Bot versus the product with TitanSkills), workflow (a specific procedure) and plugin (one skill removed). Grok Bot tasks are limited to the workflow benchmarks and need the Bot to accept a provided skill, which is still unverified. The `future-live` suite lists these protocols and is never executable. See `docs/comprehensive-evaluation.md`.
