# Comprehensive evaluation (Milestone 10: Titan Evidence)

This document is the single place for how TitanSkills is evaluated locally, what was found when the existing infrastructure was audited, and what is still unanswered. It answers **software questions** (class A) and **framework questions** (class B). It cannot answer **model performance questions** (class C: does TitanSkills improve generated software, design, actual provider usage or reliability). Those need authorised live comparative runs and remain unanswered. A passing local check is never evidence of a class C conclusion.

The six names below are responsibilities, not services: no new skill, server, database or web application exists.

| Name | Where it lives |
|---|---|
| Arena (benchmarks, suites) | `benchmarks/tasks`, `benchmarks/suites/catalog.json`, `suites.json`, `checks.json` |
| Scorecard (multi-dimensional) | `benchmarks/rubrics`, `docs/design-evaluation.md`, `docs/engineering-benchmarks.md` |
| Observatory (measurements, history) | `benchmarks/harness/observatory.py`, `benchmarks/results/history/` |
| Replay (reproduction) | `benchmarks/harness/checks.py`, `titan_eval.py reproduce` |
| Evidence (records, claims) | `docs/claims-registry.json`, `docs/public-evidence.json`, `benchmarks/harness/evidence.py` |
| Community evaluation | `docs/community-evaluation.md`, `benchmarks/harness/importer.py` |

## 1. The M09 baseline, verified

Recorded in `benchmarks/results/history/snapshot-m09.json` before any M10 change (revision `6dee473`). Method changes are logged in `method-changes.json`; historical snapshots are never edited.

| Statement in the M09 report | Verified result |
|---|---|
| 574 tests pass on Python 3.11, 3.12 and 3.13 | **Not true of a fresh clone.** On a clean checkout of the commit, 574 ran with 7 failures and 3 errors on every runtime. It held only in the original working directory. |
| Twenty benchmark integrity checks | The catalog listed 20 but `design-g-settings-workspace` had never been committed: the pattern `*-workspace/` in `.gitignore` excluded it. The commit contained 19 benchmarks' materials. |
| Remaining failure after restoring design-g | 1 failure on every runtime: `test_recorded_results_match_a_fresh_run`. The F3 measurement included the absolute checkout path, so it passed only at a path of the original length. |
| 154 scenarios, 12 areas, 16 gaps, 0 unexpected | Confirmed. |
| 32 claims, 20 register entries | Confirmed. |
| Context routes (APEX 17,758 / 18,710, first phase 6,042) | Confirmed; unchanged by M10. |
| Reproducible packaging | Confirmed (five distributions, built twice, identical). |

Both defects are fixed in M10 (the ignore pattern is anchored to the repository root; F3 uses a fixed root placeholder, 722 to 668, logged as a method change). The 574-test claim should be read as "passed in the original working directory". A clean-clone check is now part of the verification (section 9).

## 2. Audit of the existing infrastructure

**Worked:** the experiment and result schemas, comparison with a controlled/uncontrolled distinction, the hash lock, frozen acceptance suites with fixtures and reference solutions, the manual import path, blinded human review, claims policy.

**Gaps found and closed in M10:**

- No way to discover benchmarks or learn what each covers, or to run "a suite": added catalog schema 2, coverage topics, `list`, `describe`, `coverage`, `suites`, `checks`, `suite`.
- Commands were separate and their evidence category was implicit: each trusted local check is now registered with category, procedure, inputs and limitations.
- No negative controls: added 12 (section 4).
- No reproduction record: added `reproduce` (section 6).
- Import checked structure but not the benchmark version or digests, secret-like content, transcript-like files, or measurement/availability contradictions: added (section 7).
- Comparison ignored tools, permissions and resource budget; no statement of what a comparison supports: added blocking checks and a `comparison_level`.
- Statistics lacked quantiles and a rule for exclusions: added (quartiles and p90 only from 20 observations; exclusions need a rule declared beforehand and are reported).
- Two real reproducibility defects (above).

**Still weak:** none of the 23 benchmarks has ever been run against an agent. Design checks are largely manual or need the optional browser probe. `RegressionTestsAdded` checks are textual proxies. The acceptance harness is not a sandbox.

## 3. Benchmark catalog and suites

`python3 tools/titan_eval.py list` shows 23 benchmarks (13 engineering, 10 design). Every entry has a title, scope level, topic tags, inputs, environment, security assumptions, evidence category when run (E or F, pending) and validation status.

**Scope levels** (design 1 to 5, engineering 1 to 5) describe the *scope of the task* and are documented in the catalog (`scope_level_method`). They are not difficulty ratings and say nothing about how any agent performs.

**Coverage.** Every design topic in the milestone brief and every engineering topic is covered by at least one benchmark (`coverage` prints which). Two partial notes: "commercial landing page" is covered by the editorial landing (a) and the product page (c) rather than by a dedicated task, and the three added tasks each target a distinct gap rather than repeating an existing one:

| New task (split: validation) | Gap it fills |
|---|---|
| `design-j-lending-desk` (level 4) | functional application with connected journeys, business rules, loading/empty/error states |
| `eng-l-batch-import-recovery` (level 2) | error recovery and honest reporting in a batch operation |
| `eng-m-dependency-compat` (level 3) | adapting to a changed dependency without editing or copying it |

Because their author already knew TitanSkills, they are validation tasks, not holdouts. Existing holdouts (design-g/h/i, eng-i/j/k) were not touched, and nothing in the skills was tuned to any benchmark.

**Suites** (`checks.json`, `suites.json`): quick (4 checks), standard (12), comprehensive (19, about 25 s here), design, engineering, efficiency, integration, and `future-live`, which lists prepared protocols and is **never executable** (the runner refuses it). No suite starts a model.

## 4. Negative controls

A control is a deliberately wrong trusted fixture that the evaluation must reject. A control that passes means missing coverage; the response is to strengthen the check, never relax it.

| Deficiency | Control | Result |
|---|---|---|
| workaround for the reported numbers, root cause intact | eng-b special-case | rejected |
| fix for the reported input only | eng-f reported-case-only | rejected |
| invalid records dropped without a report | eng-l drop-silently | rejected |
| option accepted but ignored | eng-l ignore-atomic | rejected |
| shim inside protected third-party code | eng-m edit-vendor | rejected |
| library reimplemented, not used | eng-m copy-logic | rejected |
| unnamed controls, missing alt | design unnamed-controls | flagged by the static check |
| layout correct at one viewport | design fixed-width-layout | overflow at 390 px only (browser probe; reported unavailable without Chromium) |
| verification record without required evidence | scenario | rejected |
| mock presented as live | scenario | rejected |
| acceptance criterion silently removed | scenario | rejected |
| **button that does nothing** | design dead-button | **not detected by any automated check** |

The last row is a documented blind spot: only the functional checklist (manual or scripted interaction) can see it. It is recorded, not hidden, and design results must always keep functional and subjective results separate.

## 5. Known-gap review

All 16 documented scenario gaps were investigated (`benchmarks/suites/gap-review.json`, `titan_eval.py gaps`). Classification: 7 evaluation limitations, 6 unsupported capabilities, 3 design decisions; 9 accepted limits, 6 open, 1 mitigated (stale evidence, via the M09 freshness manifest). **None is a demonstrated software defect and none was removed or relabelled.** The open ones need semantic reading (contradictory facts, scope relevance) or a format change (linking acceptance criteria to capabilities, resolving a delta's base) that was deferred rather than faked with keyword matching. Zero unexpected scenario outcomes does not mean zero defects.

## 6. Replay

`python3 tools/titan_eval.py reproduce CHECK --record-out rec.json` runs a registered trusted check and writes a record: check definition digest, input fingerprints, harness digest, source revision and working-tree state, Python version, outcome digest and limitations. `--against rec.json` classifies a rerun as `reproduced`, `reproduced_with_changes`, `potentially_stale` (outcome differs and the recorded conditions no longer hold), `not_reproduced` or `unsupported`. Only predefined checks run; no command is read from any record. Reproducing a deterministic check says nothing about reproducing stochastic model behaviour.

## 7. Results, comparison and import

- **Compatible comparison** requires the same benchmark and version, fixture and prompt digests, rubric and acceptance versions, model, host, runtime, tools, permissions and resource budget. Unknown environment means "comparable but not controlled"; anything different means no numbers are computed. A baseline of zero gives no percentage.
- **Import** (`titan_eval.py import DIR`, preview by default) additionally checks the benchmark id, version and prompt/fixture digests against the lock, refuses secret-like content (the value is never echoed), warns on emails, home paths and transcript-like file names, and rejects measurements that contradict the manifest's declared availability. All imports are **contributor-reported**. Automatic evidence quality is only `self-reported` or `artifact-supported`; `deterministically-rechecked`, `independently-reproduced` and `live-comparative` require a maintainer or independent review. These are not one strict ranking: different claims need different evidence.
- The secret scan is heuristic. A clean scan does not prove an artifact is private.

## 8. Context, ablation and IR-03

Measurements are estimated tokens (characters/4), not provider usage. M10 changed no skill text: the eight routes equal their M09 values (ECO 3,106; BALANCED 4,757 to 6,694; APEX 17,758 and 18,710). First-phase is a timing measure; hosts keep earlier phases, so nothing has been freed. **IR-03 stays open**: its acceptance condition (APEX reduction without behavioural loss) is not met, and a footprint measurement is not a reduction.

Future ablation configurations A to H (`benchmarks/suites/ablation-configs.json`, `titan_eval.py ablation-matrix`) are planned footprints only. For the largest route (initial / expanded est. tokens): A stock 0/0; B Core only 2,131/9,811; C relevant specialists only 16,072/27,123; D Core plus relevant 18,203/36,934; E complete 18,708/37,439; F eager 43,320; G phase-aware 18,708/37,439 with first phase 6,042; H without four advanced references 18,708/32,922. E differs from the recorded route by rounding (per-skill discovery text). Smaller is not assumed better, and C and D omit what Core would add. Which components earn their cost is a live question.

## 9. Verification performed

See the milestone report. Commands: `python3 -m unittest discover -s tests -v`, `python3 tools/titan_eval.py suite comprehensive`, `python3 tools/titan_eval.py integrity --selfcheck`, `python3 tools/titan_eval.py public-evidence`, and a clean `git clone` of the commit followed by the test suite, which is how the two defects in section 1 would have been caught.

## 10. Diagnostic compaction and efficiency measurements

Nine synthetic cases (`titan_eval.py compaction`): reduction 98.0% (repetitive), 88.7%, 86.5%, 85.9%, 85.1%, 83.8%, 77.6% (non-English) and **0% for malformed JSON and for an unknown format**, with every expected material line preserved. Little reduction on little redundancy is the intended behaviour. Local tool timings (`tool-performance-m10.json`, 5 runs, Python 3.13, including start-up, not asserted in tests): context plan 0.10 s, validate_skills 0.16 s, scenarios 0.15 s, repo map of this repository 0.76 s median. These are script speeds, not model speeds.

## 11. Handoff to the security audit (M11)

Observed, not theorised:

1. The ignore-pattern defect hid committed-looking material; check other generated or ignored paths and add a clean-clone CI step.
2. The acceptance harness runs candidate code as the current user (minimal environment only, not a sandbox). Isolation is the largest residual risk before any live run.
3. The new importer scan is heuristic and size-bounded; review its patterns and its handling of binary or oversized files.
4. `procs.py` is the only process launcher (git read-only queries, the repository's own tools, node for the probe). Review it as a trust boundary.
5. Installer ownership, manifest and symlink handling were exercised only in a temporary project.
6. The lock detects edits, not tampering by anything that can also edit the lock.
7. Memory persistence, repository traversal and optional browser tooling were not changed here and were not re-audited.

## 12. Competitive research (accessible sources only)

Direct repository inspection of the listed projects is outside this session's repository scope and was not attempted again. Two web searches (2026-12-17) returned **secondary** summaries, which are recorded as such and not as verified findings:

- obra/superpowers: no published evaluation methodology of its own was found. Third-party work (a tool called Caliper; the academic SkillsBench) evaluates skills with and without them; SkillsBench reports that curated skills raised average task performance while self-generated skills gave negligible or negative benefit. This supports TitanSkills's plan to compare with and without the framework and its caution about instructions that merely add text.
- rtk-ai/rtk: its README states token counts are estimated as bytes/4, the same kind of estimate TitanSkills uses. Independent write-ups (Quesma, JetBrains) report that claimed savings did not translate into lower cost in their tests. Treat this as a reason to keep reporting estimates as estimates, not as a verified conclusion about rtk.
- mksglu/context-mode: ships its own savings reporting; no independent benchmark was found and the maintainer is quoted as not having run quality benchmarks.

No competitor is marked as lacking any feature, and no superiority is claimed. A feature matrix is not published because direct evidence was not gathered; entries would all be UNKNOWN or NOT EVALUATED.

## 13. Further reading

The Grok Bot readiness tasks and the competitive methodology are in `docs/benchmark-protocol.md`.
