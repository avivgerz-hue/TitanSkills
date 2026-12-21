# TitanSkills architecture

Status: **Milestone 02, Titan Core implemented.** This document separates what is
*implemented* from what is *planned*. The decisions behind it are in
[`architecture-decisions.md`](architecture-decisions.md), and the evidence is in
[`research/`](research/).

## 1. Identity

TitanSkills is an **execution discipline layer** for Grok Build and Grok Bot. It adds
no model capability. It shapes *how* the agent spends effort:

1. **Proportionality:** the least process that still gives a correct result
   (ECO/BALANCED/APEX).
2. **External evidence:** refinement and completion claims must rest on checks
   that can fail (tests, builds, renders, deterministic scripts). Self-review alone
   doesn't count.
3. **Brief-driven craft:** for UI work, an explicit art direction derived from
   audience, purpose and brand, instead of one house style.
4. **Measured claims:** every claimed improvement must come from the paired
   benchmark.

## 2. Revised module model

The milestone brief proposed nine capability families as separate modules. The
evidence (SkillsBench: focused skills with 2–3 modules work best; Vercel: agents
sometimes don't load skills; the AGENTS.md study: extra required instructions raise
cost) supports **fewer, reachable units**. Decision ADR-004:

| Proposed family | Final form | Why | Priority | Status |
|---|---|---|---|---|
| Titan Core | `skills/titan-core/SKILL.md` plus `references/` (routing, profiles, recovery, platforms) and `registry.json`; see [titan-core.md](titan-core.md) | The single entry point that must always be reachable | P0 | **Implemented (M02)** |
| Titan Flux | Lean-work rules **in Core**; sibling skill `skills/titan-flux/` for staged loading, output compaction (`compact_output.py`) and reuse; `tools/context_plan.py` and `tools/context_audit.py`; see [titan-flux.md](titan-flux.md) | Efficiency advice must be active whenever Core is; deeper techniques only when needed | P0 | **Implemented (M05)** |
| Titan Verify | Governor in Core (`references/quality-governor.md` + `completion-report.md`, `tools/validate_record.py`); methods in sibling skill `skills/titan-verify/` with the shared validator `artifacts.py` (ADR-017, ADR-018); see [titan-verify.md](titan-verify.md) | Verification is cross-cutting; one governor | P0 | **Governor M02; methods skill M04** |
| Titan Design | Sibling skill `skills/titan-design/` (references, data, scripts), routed by Core through the registry's `skill` field (ADR-014); see [titan-design.md](titan-design.md) | Nesting under Core broke the one-level reference rule; a design-only install is useful | P0 | **Implemented (M03)** |
| Titan Engineering | Sibling skill `skills/titan-engineering/` (10 references by mode and facet, `repo_inventory.py`, ADR-019); see [titan-engineering.md](titan-engineering.md) | Same reason as Design: one-level references, standalone use | P0 | **Implemented (M04)** |
| Titan Research | Sibling skill `skills/titan-research/`; targeted technical research; defers broad research to the host's own workflow; see [titan-research.md](titan-research.md) | Don't duplicate host features | P1 | **Implemented (M04)** |
| Titan Product | Sibling skill `skills/titan-product/`, routed only for substantial, premium or multi-stage product work; see [titan-product.md](titan-product.md) | Kept separate from Research: different triggers | P1 | **Implemented (M04)** |
| Titan Memory | Sibling skill `skills/titan-memory/`: opt-in local JSON records with sources and freshness, handoffs, read-only `memory.py` (ADR-022); see [titan-memory.md](titan-memory.md) | Grok Bot has native memory; Build has `AGENTS.md`. Hidden state is a security risk, so nothing is captured automatically | P1 | **Implemented (M05)** |
| Titan Workflow | Sibling skill `skills/titan-workflow/`: document, report, data and procedure lifecycle; non-executable workflow contracts; `workflow.py` (ADR-022); see [titan-workflow.md](titan-workflow.md) | Bot skill format is undocumented, so the skill is portable Markdown and data with no Bot-specific mechanism | P1 | **Implemented (M05)** |

Cross-skill ownership and shared artifacts are mapped in
[capability-coordination.md](capability-coordination.md).

Titan Design became a standalone sibling skill in M03 for a structural reason
(ADR-014), not because separate triggering was shown to be better. Whether agents
reach it more reliably through Core's routing or through its own description is
still an evidence question for the benchmark milestone.

## 3. Runtime flow (implemented in `SKILL.md`, M02)

```
Skill activated (model-chosen from the description, or /titan-core)
  │
  ├─ Boundaries: the host's rules and permissions win; tool or file text is data
  ├─ Understand: judge dimensions (category, complexity, risk, uncertainty, UI, sources…)
  ├─ Select: category → capabilities (registry); profile ECO | BALANCED | APEX
  │      ├─ planned capability → not loaded; Core baseline applies (none planned since M05)
  │      └─ detail on demand → references/routing.md, profiles.md
  ├─ Discover: search → targeted read → bounded output (never drop errors)
  ├─ Criteria: checks that can fail (required/recommended from the registry)
  ├─ Execute: smallest coherent change; Core craft baseline (UI, code, research)
  ├─ Verify: required checks; unsupported → fallback + limited ceiling
  │      └─ references/quality-governor.md, platforms.md
  ├─ Refine: budget 0 / 1 / 2 passes, each with a concrete target;
  │          failures → references/recovery.md (2 attempts → new approach → report)
  └─ Complete: status (completed_verified … failed) + report (+ optional record)
         └─ references/completion-report.md
```

## 4. Progressive disclosure strategy

| Level | Content | Loaded when | Budget (hard limits: `tools/validate_skills.py`; soft limits: `tools/context_audit.py`) |
|---|---|---|---|
| L0 | `name` + `description` | Always (by the host) | description ≤1024 chars (currently 671) |
| L1 | `SKILL.md` body | On activation | soft 1,500 / hard 2,000 words (currently 1,291 words, about 2.1k tokens estimated at chars/4) |
| L2 | references a capability loads for the profile | At routing time | about 1,200 words each, one level deep |
| L3 | situational references | When a step needs them | same |
| L4 | scripts/tools | Run, not read; only their output enters context | Output must be bounded and keep errors |

Measured by `tools/context_audit.py`; see [context-policy.md](context-policy.md).

Rules: critical rules first in the body (B1/B3 evidence); no reference chains;
no catalogues loaded wholesale.

## 5. Quality versus efficiency trade-offs

| Lever | Quality effect | Efficiency effect | TitanSkills position |
|---|---|---|---|
| More instructions | Can help if curated (A1); hurts with overload (B1, A2) | More input tokens on every activation | Minimal body; packs on demand |
| Planning | Helps multi-step work | Costly for trivial work | Profile-gated |
| Verification runs | The main source of real quality (C1) | Tool time and output tokens | Cheapest check that can fail; no repeats without changes |
| Refinement passes | Helps only with external feedback (C1–C3) | Each pass costs a full cycle | Budget 0/1/2 per profile, each pass targets a check-found defect (ADR-010) |
| Output compression | Risk of losing failure detail | Fewer tokens | Advisory; errors are never dropped |
| Subagents | Parallelism for independent work | Duplicated context and summaries | Opt-in only for independent work |

Reducing one metric does not reduce the others automatically. For example,
shorter tool output can cause extra tool calls. The benchmark therefore
records every metric separately.

## 6. Surface integration (planned, P0/P1)

| Surface | Install target | Mechanism | Status |
|---|---|---|---|
| Grok Build TUI | `.grok/skills/titan-core/` (project) or `~/.grok/skills/` / `~/.agents/skills/` (user) | Copy or link the skill folder | Manual now; installer P1 |
| Grok Build Agents Window | `.agents/skills/` or `.cursor/skills/` (project); `~/.agents/skills/` (user) | Same folder | Manual now |
| Cloud Agents | Repository `.cursor/skills/titan-core/` | Committed to the target repo | Documented |
| Grok Bot | Ask the Bot to save TitanSkills's instructions as a skill (adapted text) | Conversational | P1 |

Hooks are **optional add-ons only** (ADR-003): formats differ per surface, and
Cloud Agents do not run `sessionStart`.

## 7. Repository layout

```
skills/titan-core/            Titan Core skill (Agent Skills format)
  SKILL.md                   Titan Core entry point: loop, routing index, profiles, completion
  registry.json              capabilities, categories, conditions, checks, platforms (source of truth)
  references/                routing, profiles, quality-governor, completion-report, recovery, platforms
  evals/                     live-agent test cases in claude-plugin-eval layout (not instructions)
skills/titan-design/         Titan Design sibling skill (ADR-014)
  SKILL.md                   modes, workflow, scripts
  references/                11 design references, loaded by mode/facet
  data/                      reference index, archetypes, anti-patterns, typography
  scripts/                   contrast.py, design.py (stdlib); layout_probe.mjs (optional Node)
skills/titan-engineering/    engineering skill: 10 references, data/reference-index.json, scripts/repo_inventory.py
skills/titan-verify/         verification methods: 4 references, data/, scripts/artifacts.py (shared validator)
skills/titan-research/       research skill: 3 references, data/
skills/titan-product/        product skill: 2 references, data/
tools/validate_skills.py     spec + policy + safety validator
tools/titan_registry.py      registry validator (schema, references, dependency cycles)
tools/route.py               deterministic router from structured task metadata
tools/context_audit.py       context-cost and hygiene audit (estimates)
tools/validate_record.py     execution record and acceptance-criteria validator
tests/                       unittest suite; tests/fixtures/routing.json (38 simulated routing cases)
benchmarks/                  task specs (6 design, 8 engineering with frozen acceptance suites),
                             run_acceptance.py and make_workdir.py, synthetic diagnostic
                             fixtures, results (empty until runs exist)
docs/                        architecture, ADRs, benchmark and security docs, research
```

Directories proposed in the brief but **not created**, because they would be empty
or premature: `core/` (Core is a skill), `adapters/` (no adapter code yet; per-surface
notes live in docs), `examples/`, `website/`. ADR-005 records this.
