# Roadmap

Time-boxed to the two-day initial release. Each milestone ends with validation and
an honest status update. Nothing moves to "available" in the README until it is
implemented and tested.

## M01: Research and foundation ✅

Research documents, architecture and ADRs, benchmark and security design, the core
`titan-core` skill draft, `tools/validate_skills.py` with tests, and eval cases.

## M02: Titan Core ✅

Root skill rewritten around the execution loop; capability registry (9 families, 2
implemented, 7 planned contracts); 16-category routing with conditions and overrides;
profiles with refinement budgets; quality governor and completion statuses; failure
recovery; platform model with graceful degradation; tools `titan_registry.py`,
`route.py`, `context_audit.py`, `validate_record.py`; 38 simulated routing fixtures.

## M03: Titan Design (done, local only)

Done: the `skills/titan-design/` sibling skill (ADR-014), with 11 references, 4 data
files, `contrast.py`, `design.py`, and the optional `layout_probe.mjs` (ADR-015). Also
done: Core registry integration, 6 design benchmark specs with fixtures, the defective
and clean diagnostic fixtures, and 57 design tests. The probe checks viewports
360/390/768/1024/1440 instead of the 375/768/1280 originally planned. It checks
missing focus styles only through the manual rubric.

Not done and carried forward: the engineering pack (item 2 below) and the Grok
runtime smoke test (item 5, which needs approval). The original plan follows for
reference.

1. `references/design/` pack: art-direction procedure from the brief, type and colour
   system decisions, layout and responsive rules, accessibility minimums, subjective
   critique against the stated direction. Target ≤3 focused files.
2. `references/engineering/` pack: debugging (reproduce → hypothesis → test),
   testing seams, dependency decisions, refactoring safety. ≤3 files.
3. `references/verify-ui.md` plus a **UI check script** (Playwright when installed,
   otherwise a clear "unavailable"): WCAG contrast, horizontal overflow at
   375/768/1280px, unlabeled controls, missing focus styles, console errors. Unit tests
   on fixture HTML.
4. Promote each pack in `registry.json` (planned → implemented); routing-table tests
   and `context_audit.py` must pass.
5. Runtime smoke test in the **Grok Build TUI** without model spend if possible
   (`grok inspect`), then **one** explicit `/titan-core` session (needs approval).

## M04: Engineering, Verify, Research and Product (done, local only)

Done: four sibling skills (`titan-engineering`, `titan-verify`, `titan-research`,
`titan-product`) registered through qualified references (ADR-017), with Core
keeping the governor. Shared artifact validator `artifacts.py` (ADR-018), bounded
read-only `repo_inventory.py` (ADR-019), the evidence contract
([docs/verification-evidence.md](docs/verification-evidence.md)), and eight
engineering benchmark tasks with frozen, hash-checked acceptance suites
(`benchmarks/tasks/eng-*`).

Not done and carried forward: the Grok runtime smoke test (needs approval) and an
agent-facing UI check beyond the M03 layout probe.

## M05: Titan Flux, Memory and Workflow (done, local only)

Done: three skills (`titan-flux`, `titan-memory`, `titan-workflow`) and their
read-only tools (`compact_output.py`, `memory.py`, `workflow.py`); a deterministic
context planner (`tools/context_plan.py`) with a committed before/after audit of
eight routes; Progressive Disclosure 2.0 (ADR-020: `deep` references on demand,
quality governor and completion report on demand); efficiency fixtures F1–F6. All
nine registry capabilities are implemented. Static estimates only; planned
initial context fell 29–38% on BALANCED feature, bug-fix and APEX routes, the
BALANCED bug-fix and APEX targets were missed, and expanded context barely moved
(`docs/context-efficiency-report.md`).

Carried forward: the Grok runtime smoke test (needs approval) and the agent benchmark.

## M06: Titan Connect (done, local)

Packaging, installer, doctor, Bot kit, compatibility matrix and smoke-test plan
(`docs/titan-connect.md`, `docs/runtime-validation.md`).

## M07: Zero-cost evaluation infrastructure (done, local)

Evaluation framework, benchmark integrity lock, holdout benchmarks (design g–i, engineering i–k),
138 synthetic scenarios, local measurements, claims registry, improvement register and manual
result import (`docs/evaluation-framework.md`). Completed with zero monetary expenditure and
zero live model requests. CI workflow added.

## M08: Titan Intelligence (done, local)

Advanced capabilities added to the existing skills without new top-level skills: strategy
guidance and `route.py` strategy/phase suggestions (Core), repository map, impact analysis,
pattern retrieval and reliability guidance (Engineering), plan, requirement, hand-off,
strategy-change and state-model validators (Verify), source-level design checks and issue
classes (Design). 60 new fixture scenarios cover the validators (evidence category C). Completed with zero spend and zero live model
requests. See `docs/advanced-intelligence.md`.

## Pending: Grok smoke test and Benchmark Phase 1 (needs approval of the request budget)

1. Smallest smoke test: install the nine folders in a scratch repository, confirm
   discovery without model spend if the host offers it, then **one** explicit
   `/titan-core` BALANCED bug-fix session. Record which files the host read and
   whether it read the on-demand files when their decision came up.
2. Build T1 and T6 and the SDK harness; a 2-run dry run, then 6 tasks × 2 arms ×
   3 seeds. Publish results, including negative ones.
3. Decide ADR-004 (one router vs standalone skills) on the evidence.

## M09: Unification (done, local)

Context measurement 3.0 (per-capability and per-phase attribution), the frozen M08 baseline, evidence
freshness, record consistency, delta hand-offs, shared identifier rule, same-source research checks, a
reference graph and nine cross-capability routing scenarios (`docs/unification-report.md`). The IR-03
diagnosis found no avoidable duplication: the APEX all-required footprint is unchanged (about 17.8k and
18.7k est. tokens) and stays above its advisory target; a first-phase footprint (about 6k) is reported.
Zero spend and zero live requests.

## M10: Titan Evidence (done, local)

Catalog schema 2 (23 benchmarks incl. design-j, eng-l, eng-m), seven executable suites plus a never-executed
`future-live`, 12 negative controls, replay records, gap review (16 gaps, none a defect), history snapshots and
an offline observatory report, ablation footprints A to H, hardened manual import and comparison, community guide
(`docs/comprehensive-evaluation.md`, `docs/community-evaluation.md`). Found and fixed two reproducibility defects
(IR-21, IR-22). Zero spend, zero live requests.

## M11: Titan Shield (done, internal review)

Security and reliability audit with fixes (`docs/security-audit.md`): installer re-verification, exclusive temporaries and lock file, truthful state after a failed uninstall; trusted/candidate modes for the acceptance runner; one explicit-outcome process launcher; broader and honest secret scan; lock covers symlinks; explicit-expectation interaction probe; `tools/clean_clone.py`; extended CI workflow.

## M12: Titan Experience (done, local technical preview)

One canonical version (`0.12.1-preview.1`), reproducible release zips with checksums and a manifest, `tools/release.py` gates, a start-here guide, configuration reference, FAQ, examples, provenance and release-process docs, clearer installer previews and doctor output, installer case-collision check, generated website data, issue and PR templates, changelog and draft release notes. **Nothing is published, tagged or signed.** Zero spend, zero live requests.

Still open and not done in M12: digest-pinned actions (IR-28, IR-32), signing (IR-32), private vulnerability reporting (IR-34), a candidate-isolation recipe (IR-29).

## M13: Titan Launch (done, local; not deployed)

A static website generated by `tools/titan_site.py` from the repository's own records: capability and architecture explorers, a routing playground (precomputed from `route.py`), a contrast lab running a tested port of `contrast.py` in the browser, a pattern explorer, a context lab that shows the routes over target, an install centre with a command builder using the installer's options, a releases page with locally rebuilt unsigned artifacts, security and contribute pages, and the documentation with local search. Brand identity and guidelines, launch checklist and local launch drafts. Published on GitHub Pages. Zero spend, zero live requests.

## P1 (after the release)

- Grok Bot adaptation: extend Bot-safe
  workflow guidance (approvals, no-data and stale-data policy, idempotent retries).
- Automate the website's browser checks (IR-36).

## P2: Future

Opt-in per-surface hooks for deterministic checks, a Grok Build plugin manifest,
marketplace listing, extended benchmarks (more seeds, external raters, other agents),
and reporting dashboards.

## Explicitly out of scope

Usage-limit evasion, changing model or provider settings, telemetry, and bundling
third-party skills.
