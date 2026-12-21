# Claims policy

Every public statement about what TitanSkills does or achieves is listed in `docs/claims-registry.json` with an evidence category (A to F, see `docs/evaluation-framework.md`) and a status.

| Status | Rule |
|---|---|
| SUPPORTED | Rests on category A, B or C evidence that exists in the repository, with a measurement method or a static check. Never on E or F, never on D alone. |
| DOCUMENTED | Rests on an official source recorded with date (category D). Not tested here. |
| UNVERIFIED | Needs live evidence (E or F) or has none. May appear only as a hypothesis, a plan or a pending item, never as fact. |
| REJECTED | Considered and found wrong or misleading. Kept so it is not reintroduced. |

Rules:

1. Do not write performance numbers, percentage improvements or "works on Y" unless a result file under `benchmarks/results/` or a dated official source backs it (AGENTS.md rule 1).
2. Estimated tokens are estimates. Do not call them provider tokens, usage, cost or subscription savings.
3. A reduction in loaded context is a statement about files, not about model output quality, speed or price.
4. Synthetic results are demonstrations of tooling. They are never quoted as results.
5. Imported live results are quoted as supplied by the evaluator, with their limitations.
6. Add the claim to the registry before using it in README, COMPATIBILITY or the site. `python3 tools/titan_eval.py claims --public-text README.md` flags text that restates an UNVERIFIED claim as fact.

## Contributor evidence tiers (M10)

Imported results carry one of five tiers (self-reported, artifact-supported, deterministically-rechecked, independently-reproduced, live-comparative). Only the first two are automatic. A tier is not a status: a claim moves to SUPPORTED only by the rules above.
