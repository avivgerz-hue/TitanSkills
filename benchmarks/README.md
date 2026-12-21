# Benchmarks

Methodology: [../docs/benchmark-methodology.md](../docs/benchmark-methodology.md).

- `tasks/`: task specifications and fixtures: six design tasks (M03) and eight
  engineering tasks with frozen acceptance suites (M04,
  [../docs/engineering-benchmarks.md](../docs/engineering-benchmarks.md)).
- `fixtures/`: synthetic pages for testing the design tools (not agent tasks).
- `context/`: the eight representative routes and the before/after planned-context
  audit (M05, [../docs/context-efficiency-report.md](../docs/context-efficiency-report.md)).
- `efficiency/`: deterministic fixtures F1–F6 for the M05 tools; `run.py` runs them.
  These measure tools on fixed inputs, not agents.
- `results/`: published results. No agent benchmark has been run.

The harness that runs acceptance suites is not a sandbox; see
[../docs/engineering-benchmarks.md](../docs/engineering-benchmarks.md#harness-security).

The skill's quick eval cases live in `skills/titan-core/evals/` (claude-plugin-eval
layout). They are development checks, not the paired Grok benchmark.
