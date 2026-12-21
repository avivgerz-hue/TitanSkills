# Context efficiency report (Milestone 05)

Date: 2026-12-16. Before: commit `4867e75` (end of M04). After: the M05 commit.

**What these numbers are.** Planned, estimated context: the files a route tells
the host to load before work starts, measured as characters / 4. They are not
tokenizer counts, not provider usage, and not proof of what a host loaded. No
live Grok run was made. Nothing here supports a claim about Grok token use,
cost or subscription consumption.

## 1. Method (reproducible)

- Routes: `benchmarks/context/routes.json`, eight representative routes with the
  specialist modes a host would pick. The same file is measured on both trees.
- Tool: `tools/context_plan.py`. It runs the router, adds the chosen modes'
  `core` files, facets above ECO, and (pre-M05 trees only) `apex` lists at APEX;
  de-duplicates by resolved file; counts SKILL.md bodies (frontmatter excluded)
  and whole reference files.
- **Initial** = L0 discovery (name + description of every installed skill) +
  activation (Core body and every file the route loads up front).
- **Expanded** = initial + every file the route lists on demand for that task
  (deep references, Core's L3 references, a sibling entry point offered on
  demand). It approximates the most this task's routing could pull in.

```bash
git worktree add /tmp/base 4867e75
python3 tools/context_plan.py benchmarks/context/routes.json --root /tmp/base --json > before.json
python3 tools/context_plan.py benchmarks/context/routes.json --json > after.json
```

The results are committed as `benchmarks/context/baseline-4867e75.json` and
`benchmarks/context/after-m05.json`.

**Relation to the M04 figures.** M04 reported ~2.4k (ECO bugfix), ~8.5k
(BALANCED feature), ~7.9k (BALANCED bugfix) and ~21.8k (APEX premium app) from
an ad-hoc calculation that was not committed. The tool above reproduces the
activation part closely for ECO and BALANCED (2,198; 7,987; 7,368) but adds L0
discovery, and its APEX routes include engineering, product and verify modes,
so APEX is higher (27.5k–29.1k). Only this tool's before and after numbers are
compared below.

## 2. Results

| Route | Initial before | Initial after | Change | Files before → after | Expanded before → after | Target | Met |
|---|---:|---:|---:|---|---|---:|---|
| ECO small correction (typo in a label) | 3,185 | 3,092 | -3% | 1 → 1 | 12,913 → 12,450 | 3185 | yes |
| ECO small bug fix (wrong default value) | 3,185 | 3,092 | -3% | 1 → 1 | 12,913 → 12,450 | 3185 | yes |
| BALANCED feature (CSV export in an existing app) | 8,974 | 5,590 | -38% | 6 → 3 | 15,531 → 15,068 | 6000 | yes |
| BALANCED bug fix (broken form submission) | 8,355 | 5,909 | -29% | 5 → 3 | 14,832 → 14,369 | 5500 | no |
| BALANCED research (compare two libraries) | 7,267 | 6,680 | -8% | 5 → 5 | 13,642 → 15,621 | — | — |
| BALANCED document workflow (project status report) | 5,330 | 4,743 | -11% | 3 → 3 | 11,007 → 12,403 | — | — |
| APEX premium website (marketing site) | 27,496 | 17,582 | -36% | 24 → 14 | 31,626 → 31,118 | 14000 | no |
| APEX complete application (new app with UI) | 29,126 | 18,534 | -36% | 26 → 15 | 33,256 → 32,748 | 14000 | no |

Change is in planned initial context. Targets are the provisional M05 targets
(`benchmarks/context/thresholds.json`); they are advisory. The brief's ECO target
("≤ ~2,400, the baseline") was set against the M04 figure, which had no L0; the
tool encodes it as "initial not above the measured M04 baseline (3,185)". ECO
activation alone is 1,986. The other targets are applied to initial context
including L0, the stricter reading.

| Route | L0 discovery before → after | Activation before → after |
|---|---|---|
| eco-small-correction | 987 → 1,106 | 2,198 → 1,986 |
| eco-small-bugfix | 987 → 1,106 | 2,198 → 1,986 |
| balanced-feature | 987 → 1,106 | 7,987 → 4,484 |
| balanced-bugfix | 987 → 1,106 | 7,368 → 4,803 |
| balanced-research | 987 → 1,106 | 6,280 → 5,574 |
| balanced-document | 987 → 1,106 | 4,343 → 3,637 |
| apex-premium-website | 987 → 1,106 | 26,509 → 16,476 |
| apex-complete-app | 987 → 1,106 | 28,139 → 17,428 |

L0 grew by ~119 est. tokens: three new skills add descriptions to every
request, partly offset by shortening the six existing descriptions.

## 3. What changed, per route

**eco-small-correction**: before titan-core/SKILL.md. After titan-core/SKILL.md. Newly deferred: none. New: none.

**eco-small-bugfix**: before titan-core/SKILL.md. After titan-core/SKILL.md. Newly deferred: none. New: none.

**balanced-feature**: before titan-core/SKILL.md, titan-engineering/SKILL.md, titan-core/references/quality-governor.md, titan-core/references/completion-report.md, titan-engineering/references/workflows.md, titan-engineering/references/implementation.md. After titan-core/SKILL.md, titan-engineering/SKILL.md, titan-engineering/references/implementation.md. Newly deferred: titan-core/references/completion-report.md, titan-core/references/quality-governor.md, titan-engineering/references/workflows.md. New: none.

**balanced-bugfix**: before titan-core/SKILL.md, titan-engineering/SKILL.md, titan-core/references/quality-governor.md, titan-core/references/completion-report.md, titan-engineering/references/debugging.md. After titan-core/SKILL.md, titan-engineering/SKILL.md, titan-engineering/references/debugging.md. Newly deferred: titan-core/references/completion-report.md, titan-core/references/quality-governor.md. New: none.

**balanced-research**: before titan-core/SKILL.md, titan-research/SKILL.md, titan-core/references/quality-governor.md, titan-core/references/completion-report.md, titan-research/references/sources.md. After titan-core/SKILL.md, titan-research/SKILL.md, titan-workflow/SKILL.md, titan-research/references/sources.md, titan-workflow/references/documents.md. Newly deferred: titan-core/references/completion-report.md, titan-core/references/quality-governor.md. New: titan-workflow/SKILL.md, titan-workflow/references/documents.md.

**balanced-document**: before titan-core/SKILL.md, titan-core/references/quality-governor.md, titan-core/references/completion-report.md. After titan-core/SKILL.md, titan-workflow/SKILL.md, titan-workflow/references/documents.md. Newly deferred: titan-core/references/completion-report.md, titan-core/references/quality-governor.md. New: titan-workflow/SKILL.md, titan-workflow/references/documents.md.

**apex-premium-website**: before titan-core/SKILL.md, titan-design/SKILL.md, titan-engineering/SKILL.md, titan-core/references/quality-governor.md, titan-core/references/completion-report.md, titan-verify/SKILL.md, titan-product/SKILL.md, titan-design/references/art-direction.md, titan-design/references/composition.md, titan-design/references/typography.md, titan-design/references/color.md, titan-design/references/systems.md, titan-design/references/responsive.md, titan-design/references/critique.md, titan-design/references/accessibility.md, titan-engineering/references/workflows.md, titan-engineering/references/implementation.md, titan-engineering/references/architecture.md, titan-product/references/brief.md, titan-product/references/journeys.md, titan-verify/references/acceptance.md, titan-verify/references/tests.md, titan-verify/references/evidence.md, titan-verify/references/false-completion.md. After titan-core/SKILL.md, titan-design/SKILL.md, titan-engineering/SKILL.md, titan-verify/SKILL.md, titan-product/SKILL.md, titan-design/references/art-direction.md, titan-design/references/composition.md, titan-design/references/typography.md, titan-design/references/color.md, titan-design/references/systems.md, titan-engineering/references/implementation.md, titan-product/references/brief.md, titan-product/references/journeys.md, titan-verify/references/acceptance.md. Newly deferred: titan-core/references/completion-report.md, titan-core/references/quality-governor.md, titan-design/references/accessibility.md, titan-design/references/critique.md, titan-design/references/responsive.md, titan-engineering/references/architecture.md, titan-engineering/references/workflows.md, titan-verify/references/evidence.md, titan-verify/references/false-completion.md, titan-verify/references/tests.md. New: none.

**apex-complete-app**: before titan-core/SKILL.md, titan-engineering/SKILL.md, titan-core/references/quality-governor.md, titan-core/references/completion-report.md, titan-verify/SKILL.md, titan-design/SKILL.md, titan-product/SKILL.md, titan-design/references/art-direction.md, titan-design/references/composition.md, titan-design/references/typography.md, titan-design/references/color.md, titan-design/references/systems.md, titan-design/references/responsive.md, titan-design/references/critique.md, titan-design/references/accessibility.md, titan-engineering/references/applications.md, titan-engineering/references/architecture.md, titan-engineering/references/workflows.md, titan-engineering/references/implementation.md, titan-engineering/references/production.md, titan-product/references/brief.md, titan-product/references/journeys.md, titan-verify/references/acceptance.md, titan-verify/references/tests.md, titan-verify/references/evidence.md, titan-verify/references/false-completion.md. After titan-core/SKILL.md, titan-engineering/SKILL.md, titan-verify/SKILL.md, titan-design/SKILL.md, titan-product/SKILL.md, titan-design/references/art-direction.md, titan-design/references/composition.md, titan-design/references/typography.md, titan-design/references/color.md, titan-design/references/systems.md, titan-engineering/references/applications.md, titan-engineering/references/architecture.md, titan-product/references/brief.md, titan-product/references/journeys.md, titan-verify/references/acceptance.md. Newly deferred: titan-core/references/completion-report.md, titan-core/references/quality-governor.md, titan-design/references/accessibility.md, titan-design/references/critique.md, titan-design/references/responsive.md, titan-engineering/references/implementation.md, titan-engineering/references/production.md, titan-engineering/references/workflows.md, titan-verify/references/evidence.md, titan-verify/references/false-completion.md, titan-verify/references/tests.md. New: none.


## 4. Where the reduction came from

| Change | Effect | Behaviour kept |
|---|---|---|
| Quality governor and completion-report references became `on_demand` (ADR-020) | −2,145 on every BALANCED and APEX route | Core `SKILL.md` now holds the blocking list, statuses and report template; the check catalogue and fallbacks are read when a check fails or can't run |
| Mode `apex` lists became `deep` (on demand at every profile), plus trimmed mode lists: design `new-surface` (responsive, critique), engineering `feature` and `new-app` (workflows), verify `application` (tests, evidence) | −938 on BALANCED feature (workflows); −7,442 on APEX website and −8,120 on APEX app (8–9 specialist references each, sizes as at `4867e75`) | The files stay listed and reachable; each SKILL.md names when to read them; the workflow table stays in engineering SKILL.md |
| Core SKILL.md rewritten, 1,346 → 1,192 words | −212 on every route | Loop, boundaries, routing table, profiles, statuses and template kept; the per-profile context row moved to `references/profiles.md` |
| Engineering and design entry points tightened | −208 and −45 | No rules removed; wording merged |
| Six descriptions shortened (Core and five specialists) | about −270 at L0, on every request; the three new skills add about +386 | Trigger phrases kept |

## 5. Negative results and growth

- **BALANCED bug fix: 5,909 against a 5,500 target (not met).** The remaining
  load is Core (1,986), the engineering entry point (1,698) and
  `debugging.md` (1,119). Cutting further would remove the reproduce-first
  debugging method this route exists for.
- **APEX routes: 17.6k and 18.5k against 14k (not met).** Four specialists
  (design, engineering, product, verify) each load an entry point and at least one
  mode file. Reaching 14k would mean dropping a specialist from a route that needs
  it, or loading specialists in stages, which the router does not yet model
  (`skills/titan-flux/references/context.md` describes staging as guidance only).
- **Expanded context barely moved (−1% to −3%) and grew on research and document
  routes (+14% and +13%).** Deferral changes *when* files are read, not their
  size. Research and document routes grew because Titan Workflow now exists:
  before M05 those routes had no workflow guidance to load at all.
- **ECO** fell only 3%: it already loaded Core alone.
- If a host reads all deferred files, the expanded column applies.

## 6. Regression checks

`tests/test_titan_flux.py` fails if any route's planned initial context grows
more than 5% over `after-m05.json`, or if ECO grows over the M04 baseline. To
accept an intended increase, regenerate `after-m05.json` and say why in the
commit. Targets are reported, not enforced; there is no universal ceiling.

## 7. Deterministic tool measurements (fixtures, not agent runs)

From `python3 benchmarks/efficiency/run.py` (recorded in
`benchmarks/results/efficiency-m05-fixtures.json`):

- **F1:** eager loading (every file of every selected skill) versus the plan:
  17.5k–38.6k versus 3.1k–18.5k est. tokens initial.
- **F2 compaction:** nine fixtures; 80–98% fewer characters on the seven
  compressible ones, 0% on malformed JSON and on unrecognised output (kept in
  full by design); every listed failure, warning, security line and stack-trace
  line was kept (38 of 38 required strings).
- **F3–F6:** repository discovery, reuse decisions, memory staleness and CSV
  profiling all matched their expected results.

Character reductions in tool output are not token savings and say nothing about
Grok usage.

## 8. Next milestone: smallest useful live check

None of the above shows what Grok does. The cheapest test that would:

1. In a scratch repository, copy the nine skill folders to `.grok/skills/` (Grok
   Build TUI, documented path).
2. Without spending a model request, check whether the host lists the skills
   (if a listing command exists for that surface; otherwise skip).
3. Run **one** BALANCED bug-fix session with `/titan-core` on a small fixture
   (for example `benchmarks/tasks/eng-b-bugfix-billing`), with approval for one
   request budget.
4. Record from the transcript: which skill files were read and when; whether the
   governor or completion report was opened when a check failed; whether the
   final report used Core's statuses; the provider's own usage numbers if the
   surface shows them (otherwise "unavailable").

Success means the on-demand design works in practice: entry points read up front,
deferred files read only at their step. Failure (deferred files never read when
needed, or everything read at once) would be reported as a negative result and
would reopen ADR-020.
