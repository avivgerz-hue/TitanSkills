# Milestone 09 unification report

Everything here is a local, deterministic measurement or a documented design decision. Sizes are
estimates (characters / 4), not tokenizer counts or provider usage.

Reproduce: `python3 tools/titan_eval.py context`, `... routing`, `... scenarios`, `python3 tools/ref_graph.py`,
`python3 -m unittest discover -s tests`.

## A. Baseline (the actual M08 revision)

- Source revision `7dec17b` (M08), branch `claude/jolly-davinci-j7g3h6`, clean tree, merged to `main`.
- Frozen planner output for the eight benchmark routes: `benchmarks/context/baseline-m08.json` (a copy of
  the M08 `after-m05.json`; the route file `benchmarks/context/routes.json` was not edited).
- M08 tests: 539 passing. Scenarios: 138 across 11 areas, 15 documented gaps (M08's report said "five":
  that was the five it added; the suite total was 15).
- Entry points (est. tokens): Core 2,013, Design 1,848, Engineering 1,765, Verify 1,617, Research 1,266,
  Product 1,155, Memory 1,059, Flux 971, Workflow 948.

## B and C. IR-03 diagnosis (APEX context)

APEX routes plan 17,752 and 18,704 est. tokens against advisory targets of 14,000. Attribution of
`apex-complete-app` (initial, all files the route requires across phases):

| Capability | Files | Est. tokens |
|---|---|---|
| Design | 6 | 6,575 (entry point 1,848 + five core references 4,727) |
| Engineering | 3 | 3,517 |
| Product | 3 | 2,936 |
| Verify | 2 | 2,576 |
| Core | 1 | 2,000 |
| Discovery (L0, always) | | 1,106 |

Findings:

1. **No avoidable duplication.** Seven-word shingle overlap between any two skill files is at most 4.6 percent
   (entry points of Memory/Workflow/Flux share their ownership preamble). The largest overlap, a JSON example
   in `acceptance.md` and `evidence.md`, is intentional: each record format is documented to stand alone.
   Exact-text checks already pass; a manual review found no near-duplicate procedures worth merging.
2. **The footprint is mostly guidance the route's decisions need.** Design's `systems.md` is used in the step
   right after direction; Verify's entry point and `acceptance.md` are needed because APEX writes criteria
   first. Demoting them would remove behaviour, not overhead, and cannot be judged without live comparison.
3. **What can honestly change is when files are read.** An APEX task starts with product discovery; design,
   engineering and verification guidance is not needed for the first decision.

Result: the all-required footprint did **not** shrink (+6 est. tokens on both APEX routes, see D). The
20–35 percent target was not reached and was not forced. IR-03 stays open with this diagnosis.

## D. Context measurement 3.0 and before/after

`context_plan.py` now adds, per route, an `attribution` block: unique files, chars, bytes, words, est. tokens
for required and deferred files, per capability, largest files, de-duplicated requests, and phase footprints.
Categories H (provider context) and F (shared artifacts) are `null` (not applicable here).
`first_phase` is Core plus the earliest phase that has required files (discovery, design, implementation,
verification). It states when files are needed. Hosts do not unload earlier phases, so cumulative required
tokens reach the all-required total by the last phase.

| Route | M08 initial | Now | Δ | M08 expanded | Now expanded | Unique files init/exp | First phase |
|---|---|---|---|---|---|---|---|
| eco-small-correction | 3119 | 3106 | −13 (−0.42%) | 14181 | 14187 | 1/10 | 3106 |
| eco-small-bugfix | 3119 | 3106 | −13 (−0.42%) | 14181 | 14187 | 1/10 | 3106 |
| balanced-feature | 5684 | 5671 | −13 (−0.23%) | 17970 | 17976 | 3/14 | 5671 |
| balanced-bugfix | 6003 | 5990 | −13 (−0.22%) | 17271 | 17277 | 3/13 | 5990 |
| balanced-research | 6707 | 6694 | −13 (−0.19%) | 17285 | 17291 | 5/15 | 5043 (discovery) |
| balanced-document | 4770 | 4757 | −13 (−0.27%) | 14067 | 14073 | 3/11 | 4757 |
| apex-premium-website | 17752 | 17758 | +6 (+0.03%) | 35348 | 35811 | 14/32 | 6042 (discovery) |
| apex-complete-app | 18704 | 18710 | +6 (+0.03%) | 36978 | 37441 | 15/34 | 6042 (discovery) |

Why: Core lost 13 tokens of wording; Verify gained one table-row phrase (about 19) naming `freshness.py` and
`consistency.py`; the Verify deep reference gained about 460 tokens (evidence reuse, record consistency, delta
handoffs), which appears only in APEX expanded totals. ECO is unchanged in behaviour and carries no new
mandatory text. The 6,042 first-phase figure is a planned estimate, not savings in a host's context window or
subscription.

## E. Root instruction changes

Core: the "Available now" paragraph was shortened and now says that on a staged APEX route `route.py --phases`
lists what each phase needs; two lean-work bullets were tightened. Verify: one table row. Other entry points
unchanged. Each still stands alone: the standalone fallback "Craft" notes in Core were kept.

## F. Cross-capability coordination

- `route.py`: a visual redesign now also recommends the `incremental` strategy (found by a routing scenario
  that expected it; redesigns must preserve function).
- `benchmarks/suites/routing/cross-capability.json` and `python3 tools/titan_eval.py routing`: nine
  scenarios (small bug fix, premium site, app with integration, redesign, resumed project, document with
  sources, missing host capability, simplified task, deeper investigation) checking profile, strategy,
  included and excluded capabilities, planning artifact and planned context. Scenario F (conflicting
  specialist advice) is covered by the handoff ownership scenarios. Synthetic; not host behaviour.
- Delta handoffs: `handoff` accepts `delta` (`base` plus only what changed, stayed valid or went stale) and a
  `status`. The Bot handoff template gained an optional "updates an earlier handoff" section.

## G. Shared artifact vocabulary

One identifier rule (`artifacts.ID_RE`) now serves criteria, requirements, tasks and decisions; before, criteria
allowed 32 characters without dots and plans allowed 40 with dots, so a requirement could cite a criterion id
the acceptance validator rejected. Task plans accept `requirements`. Status vocabularies stay separate on
purpose (task, requirement, handoff and result statuses describe different things).

## H. Evidence freshness and completion integrity

- `skills/titan-verify/scripts/freshness.py` and the `evidence-freshness` kind: sha256 fingerprints, commit and
  contract version; classes current, potentially_stale, superseded, unsupported, unknown_freshness. Read-only,
  bounded (100 entries, 50 inputs, 2 MiB per file), no symlinks or paths outside the root. A change means
  review; no change does not prove the result still holds.
- `consistency.py`: contradictions among plan, requirements, evidence and handoff.
- Research records: one source can no longer carry two versions or two read-dates in one record.

## I. Known scenario gaps (154 cases, 12 areas, 16 documented gaps, 0 unexpected)

| Gap | Class | Action |
|---|---|---|
| research: versions or dates differ for one source | defect | **repaired**; now rejected |
| evidence: stale result from an earlier code version | architectural limit | mitigated by the freshness manifest; gap kept, text updated |
| research: contradictory claims from different sources | needs reading | kept (new, narrower gap) |
| product-brief ×3, memory ×1 | needs reading / structure only | kept; IR-07, IR-08 stay open |
| evidence fabricated-but-well-formed; understated claim | intentional | kept |
| handoff, task-plan, state-model, strategy-change, requirements, freshness "valid is not wise/true" | intentional limits of structural checks | kept |
| handoff delta base not resolved | architectural | kept |
| workflow platform marked verified without a run | unsupported check | kept |

## J. Tools

`tools/ref_graph.py` builds a reference graph from existing indexes and file mentions (missing targets,
orphans, cross-skill mentions, mutual mentions); it adds no second source of truth and is bounded to the
skills folder. Tool performance (5 runs, `python3 -I`, this container, including start-up; recorded in
`benchmarks/results/local-measurements/tool-performance-m09.json`): context_plan 0.11 s, repo_map 0.86 s on this
400-file repository, inventory 0.10 s, ref_graph 0.06 s, validate_skills 0.16 s, scenarios 0.12 s. Nothing
justified optimisation; no timing thresholds were added to tests. New tools follow the existing exit-code
convention (0 ok, 1 findings or invalid input, 2 usage or I/O).

## K. Preserved on purpose

Design core references (art direction, composition, typography, color, systems), Verify and Engineering entry
points at APEX, the standalone Craft notes, every safety boundary and required check. The pattern library
(14 cards, 17 failure modes) was not changed: retrieval returns nothing without a tag match, so a simple task
loads none of it.

## L. Competitive and ecosystem research

Read 2026-12-17: the Agent Skills specification at `agentskills.io/specification`. It recommends about 100
tokens of metadata loaded at startup, SKILL.md instructions under 5,000 tokens and under 500 lines, resources
loaded only when required, and references one level deep. TitanSkills matches this (Core 2,013 tokens; all
`SKILL.md` bodies are under 2,000 words; references one level deep, now checked by `ref_graph.py`). The
GitHub repositories named in the brief were **not** read: this session's repository scope excludes them and
earlier requests returned HTTP 403, so no findings about them are claimed. Nothing was copied.

## M. Not done or open

IR-03 (all-required APEX footprint above target), IR-04, IR-07, IR-08, IR-09–IR-11, IR-14–IR-20 remain open
or partial. GrokTitanX was not touched; it was reported at Milestone 06 and has no counterpart of M07–M09
here.

## N. Checks run (2026-12-17, this container)

- `python3 -m unittest discover -s tests`: 574 tests OK (M08: 539); also OK on Python 3.11, 3.12 and 3.13
  (`titan_eval.py run-local --with-tests --pythons ...`; these were the runtimes available).
- Scenarios: 154 cases, 0 unexpected, 16 documented gaps. Routing: 9 of 9. `validate_skills --strict-spec`,
  `titan_registry.py`, `context_audit.py` (0 errors, 0 warnings), `compat_matrix.py --check`, benchmark
  integrity (20), claims (32), register (20), `ref_graph.py` (0 problems, 0 orphans), package build and
  reproducibility tests (`test_titan_connect`, `test_titan_unification.Packaging`): all pass.
- Spend $0; additional live model requests 0; GrokTitanX not modified; nothing pushed.
