# Contributing to TitanSkills

Thank you for helping. TitanSkills values a few well-engineered capabilities over many mediocre ones, so the bar is deliberately high. **You need no paid tool, account or model access** to contribute to the deterministic framework: everything below runs offline with Python 3.11+.

## Orientation

- `skills/`: the nine skills (the product). `tools/`: installer, packager, doctor, release, validators. `benchmarks/`: tasks, fixtures, harness, results. `docs/`: architecture, decisions, guides. `tests/`: the suite. `distribution/`: package settings, the distribution guide, the compatibility data. `adapters/`: Build commands and Bot briefs.
- Read [docs/architecture.md](docs/architecture.md) and the relevant ADR in [docs/architecture-decisions.md](docs/architecture-decisions.md) before changing structure. Start users at [docs/getting-started.md](docs/getting-started.md).
- Writing or changing a skill: [docs/skill-authoring.md](docs/skill-authoring.md).
- `AGENTS.md` lists every command and rule (it is also the brief for coding agents working here).

## What we accept

A change to skill instructions should come with:

1. **An observed failure:** a real session where the agent did the wrong thing (what you ran, what happened, what you expected), or a cited source for the practice. "It would be nice if…" alone is not enough.
2. **The smallest change** that addresses it. More words are a cost: every line is loaded into the agent's context.
3. **Evidence it helps:** an eval case under `skills/<skill>/evals/` that fails before and passes after, or a benchmark note. If you could not run it, say so.

Code changes (tools and scripts) need unit tests and use only the Python standard library unless an ADR approves a dependency. Tools make no network calls and do not start processes (only `benchmarks/harness/procs.py` and `tools/clean_clone.py` may).

## Checklist

- [ ] `python3 tools/validate_skills.py --strict-spec` passes
- [ ] `python3 -m unittest discover -s tests` passes
- [ ] `python3 tools/release.py check` shows no `fail` (documented commands and links are valid)
- [ ] After editing any `SKILL.md`, reference or index: context records regenerated (see `AGENTS.md`), and you said why if context grew
- [ ] No unsupported performance or compatibility claims (see `AGENTS.md` and [docs/claims-policy.md](docs/claims-policy.md))
- [ ] No copied third-party text or code, or it is recorded in `THIRD_PARTY_NOTICES.md` with an approved license
- [ ] No network calls, telemetry, credential handling or auto-executed scripts added
- [ ] Docs updated; planned work is not described as implemented
- [ ] New files are tracked; where practical, `python3 tools/clean_clone.py` passes on your commit (a file ignored by git passes locally and fails for everyone else)

## Local release validation

`python3 tools/clean_clone.py` clones your committed work to a temporary folder and runs the CI commands there, including the tests on every available Python of 3.11, 3.12 and 3.13. It is a **local reproduction**, not a remote CI result; no remote run has produced evidence yet. Details: [docs/release-process.md](docs/release-process.md).

## Evaluation expectations

- Never weaken a test, grader or benchmark task to make a change look better.
- Report negative results; they are as valuable as positive ones.
- To add a benchmark: new task folder, frozen acceptance material, a trusted reference solution kept out of installed packages, an entry in the catalog, then `python3 tools/titan_eval.py integrity --write` and say why. Never edit holdout tasks to tune skills. See [docs/engineering-benchmarks.md](docs/engineering-benchmarks.md) and [docs/community-evaluation.md](docs/community-evaluation.md).
- Benchmark runs against an agent use real model requests. Do not run them without the maintainers agreeing the budget, and never circumvent a service's limits.
- Candidate code runs with your permissions and there is **no sandbox**. Prefer non-executing checks; read the security notes before running anything you did not write.

## Reporting a concrete defect

Use the issue forms in `.github/ISSUE_TEMPLATE/`: say what you ran, what happened and what you expected, with synthetic data. Never paste credentials, private transcripts or account details. Security problems go through [SECURITY.md](SECURITY.md), not a public issue.

## Third-party skills

We don't bundle third-party skills. If you propose borrowing an idea, cite it and write it in your own words. If you propose reusing text or code, open an issue first so the license can be checked (see `docs/research/licensing.md`).

## Review

Maintainers check the claim against the evidence first, then context cost, then tests. Expect questions like "what failure does this fix?" and "how do we know it helps?".
