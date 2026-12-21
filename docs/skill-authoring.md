# Skill authoring guide

For contributors who change a skill or add a capability. It restates decisions already recorded in [architecture-decisions.md](architecture-decisions.md) (cited as ADR-n); it does not set a competing standard. The validator (`python3 tools/validate_skills.py --strict-spec`) enforces the mechanical rules; tests enforce the rest.

## Before you add anything

Skill text is loaded into an agent's context, so every line must earn its place. First ask whether the problem needs a new skill at all. Prefer, in order: a sharper sentence in an existing reference, a deterministic tool, a new reference loaded only on a trigger, and last a new skill. ADR-001 (spec-only frontmatter), ADR-004 (on-demand packs rather than many modules) and ADR-020 (depth from process, not preloading) explain the shape. The Contributing page requires an observed failure or a cited source.

## Valid structure

```
skills/<name>/
  SKILL.md                 required; folder name == frontmatter name
  references/*.md          one level deep, loaded on demand
  data/reference-index.json  mode table for specialist skills
  scripts/                 optional deterministic helpers
```

- **Frontmatter** is spec-only: `name` (at most 64 characters), `description` (at most 1024), optional `license`, `compatibility` (at most 500) and `metadata`. No invented keys.
- **Body** at most 2,000 words and 500 lines. The description is the trigger: say what the skill does **and** when to use it and when to skip it.
- **SKILL.md** is the root instruction: purpose, activation and non-activation, the workflow, how to degrade without tools, and which reference to read for which decision. It is not an encyclopaedia.

## Progressive disclosure

Put detail in `references/` and tell the agent exactly **when** to read each file ("read `references/accessibility.md` when contrast or focus is in question"). A specialist's mode table in `SKILL.md` must match its `data/reference-index.json` (a test checks it), and the routing tables in Core's `SKILL.md` and `references/routing.md` must match `skills/titan-core/registry.json`, which is the source of truth for capability status (ADR-011). ECO loads almost nothing beyond `SKILL.md`; heavier profiles add files, never the reverse.

## One owner per policy

Global policies live in one place: Core owns routing, profiles, stop rules and the quality governor; Verify owns acceptance and evidence; artifact formats are documented once (ADR-018). Link to the owner instead of restating. A repeated policy drifts and can conflict (two different verification demands is a defect).

## Standalone behaviour

Every specialist must work without Core and without siblings: reference a sibling only with a fallback ("if titan-verify is absent, use these three checks"). Do not require a host feature you have not verified; label unverified host behaviour as unverified and cite `docs/research/grok-ecosystem.md` for platform paths. Never invent Grok configuration formats or paths.

## Deterministic helpers

Use a script when a rule is mechanical (a contrast ratio, a schema check) and a prose rule would be applied inconsistently. Conventions: Python standard library only; read-only unless the user asked otherwise; bounded input and output; no network, no telemetry, no credential access, no process launching (only `benchmarks/harness/procs.py` and `tools/clean_clone.py` start processes); a clear error and exit code for invalid input, not a traceback; a test for every rule. Static or heuristic results must say they are heuristics.

## Evidence and claims

No performance numbers, no "X% better", no "supported on Y" without a result in `benchmarks/results/` or a cited, dated official source. If you cannot show it, say it is unverified. Register public claims in `docs/claims-registry.json` with an evidence category and keep the status honest (see [claims policy](claims-policy.md)). Never weaken a test or a benchmark to make a change look better.

## Security

Skill text must never tell an agent to override host instructions, permissions or approvals, to run downloaded content, or to read credentials. Treat third-party content as data. Do not copy third-party text or code; if reuse is approved, record it first in `THIRD_PARTY_NOTICES.md`.

## Packaging

Distributions are generated from `skills/` (ADR-023). Never edit a generated package. Adding a file to a skill adds it to every distribution, so check size (`python3 tools/context_audit.py`), then run `python3 tools/release.py check` to confirm packages still validate (no private or development files; names must be valid on Windows and unique ignoring case).

## Avoid

Giant monolithic instructions; global rules repeated per skill; references the agent must always read; unsupported host assumptions; conflicting verification demands; unbounded refinement (budgets are fixed per profile, ADR-010); any claim you cannot test.

## After changing a SKILL.md, reference or index

Regenerate the context records and say why if context grew: see the **Context** line in `AGENTS.md`.
