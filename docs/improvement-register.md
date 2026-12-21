# Improvement register

Improvement register for Milestone 08 planning. Types are kept apart on purpose: a local-defect has evidence from a local test or measurement; an architecture-opportunity is a limit or idea with no observed live weakness; a hypothesis-needs-live-validation cannot be settled without authorised live runs. Edit this JSON, then run `python3 tools/titan_eval.py register --write`.

## Local defect (12)

### IR-01 Mutation tests assert only that some error occurred (P1, partly-fixed)

- **Problem or need:** About 110 existing tests assert `assertTrue(validator(...))`, which passes for the wrong error as well as the right one.
- **Evidence:** An AST scan of tests/ found `assertTrue(<validator call>)` in 8 files; 12 in test_titan_verify.py were strengthened in M07. (`tests/test_titan_verify.py`)
- **Capability:** Verify, Core, Design tests
- **Proposal:** Strengthen each to assert the specific message fragment; the new scenario suites already do this for verify, research, product, memory and workflow.
- **Expected benefit:** A broken validator rule can no longer hide behind another error.
- **Complexity:** small
- **Context overhead:** none
- **Security:** none
- **Verification:** Mutate the validator rule and confirm the test fails.
- **Dependencies:** none
- **Remaining uncertainty:** Which of the remaining ~100 deserve rewriting is a judgement.

### IR-03 APEX routes exceed their advisory context targets (P1, open)

- **Problem or need:** apex-premium-website plans 17,758 and apex-complete-app 18,710 estimated tokens initially (all files the route requires across phases) against advisory targets of 14,000. The targets are reported, never enforced.
- **Evidence:** M09 diagnosis (docs/unification-report.md): 5 entry points are about 8,400 tokens and 9 mode references about 8,200; the largest single contributors are the Design core references (4,727 together) and entry points. Nothing found is redundant: exact and near duplication between files is at most 4.6 percent of shingles, and the heaviest overlap is an intentional self-contained example. The all-required footprint did not shrink (+6 and +6 tokens versus M08). The planner now also reports a first-phase footprint (6,042 for both APEX routes), which says when files are needed, not that anything is unloaded. (`docs/local-evaluation-report.md`)
- **Capability:** Core, context planner
- **Proposal:** Keep the targets aspirational until live evidence shows whether APEX quality needs the full set; if it does not, demote Design core references (for example systems) to conditional retrieval and re-measure.
- **Expected benefit:** Smaller APEX footprint if quality does not suffer.
- **Complexity:** medium
- **Context overhead:** reduces
- **Security:** none
- **Verification:** Re-run `titan_eval.py context`; quality needs live comparison.
- **Dependencies:** M08 design of selective loading
- **Remaining uncertainty:** Cutting required Design or Verify guidance would risk quality in a way only live comparison can measure; phase-gated reading is a convention hosts may ignore.

### IR-21 Benchmark materials excluded by an overly broad ignore pattern (P1, fixed)

- **Problem or need:** The pattern `*-workspace/` in .gitignore matched benchmarks/tasks/design-g-settings-workspace/, so its files were never committed. A fresh clone failed benchmark integrity and ten tests, while the original working directory passed.
- **Evidence:** Clean worktree of the M09 commit: 574 tests, 7 failures and 3 errors on Python 3.11, 3.12 and 3.13. (`docs/comprehensive-evaluation.md`)
- **Capability:** Evaluation harness, repository hygiene
- **Proposal:** Anchor the pattern to the repository root, commit the files, add a regression test and a clean-clone check.
- **Expected benefit:** Reproducible evaluation from a fresh checkout.
- **Complexity:** low
- **Context overhead:** none
- **Security:** none
- **Verification:** python3 tools/titan_eval.py suite comprehensive
- **Dependencies:** none
- **Remaining uncertainty:** Found by a clean-checkout comparison; other ignored paths were not exhaustively reviewed.

### IR-22 A recorded measurement depended on the checkout path (P1, fixed)

- **Problem or need:** The efficiency fixture F3 measured output that included the absolute repository root, so the recorded value matched only at one path length.
- **Evidence:** test_recorded_results_match_a_fresh_run failed on every Python version in a clean checkout. (`docs/comprehensive-evaluation.md`)
- **Capability:** Efficiency benchmarks
- **Proposal:** Measure with a fixed root placeholder; record the method change (722 to 668 characters).
- **Expected benefit:** Reproducible evaluation from a fresh checkout.
- **Complexity:** low
- **Context overhead:** none
- **Security:** none
- **Verification:** python3 tools/titan_eval.py suite comprehensive
- **Dependencies:** none
- **Remaining uncertainty:** Found by a clean-checkout comparison; other ignored paths were not exhaustively reviewed.

### IR-25 Installer wrote through a planted temporary link, followed stale plans and left inconsistent state after a failed uninstall (P1, fixed)

- **Problem or need:** Three installer defects (temporary-file link following, replace/remove after the file changed, manifest not truthful after an interrupted uninstall) plus untyped manifest fields and no concurrency guard.
- **Evidence:** Reproduced with synthetic fixtures (SA-01 to SA-05). (`docs/security-audit.md`)
- **Capability:** Titan Connect installer
- **Proposal:** Exclusive temporaries, re-hash before change, truthful manifest on failure, typed fields, lock file.
- **Expected benefit:** User files are better protected within the documented limits.
- **Complexity:** low
- **Context overhead:** none
- **Security:** none
- **Verification:** python3 -m unittest tests.test_titan_shield
- **Dependencies:** none
- **Remaining uncertainty:** Race windows remain (AL-02); only Linux exercised.

### IR-26 Secret scan missed common categories and skipped files silently (P1, partly-fixed)

- **Problem or need:** Environment-style key names, JWTs, authorization headers, cookies, URL credentials and command-line flags were not detected; large, binary, UTF-16 and unknown-suffix artifacts were skipped without notice.
- **Evidence:** Reproduced with synthetic values (SA-07). (`docs/security-audit.md`)
- **Capability:** Result importer
- **Proposal:** More categories, every artifact scanned, NOT SCANNED warnings, bounded windows.
- **Expected benefit:** A clean scan means less than before only where stated.
- **Complexity:** low
- **Context overhead:** none
- **Security:** none
- **Verification:** python3 -m unittest tests.test_titan_shield
- **Dependencies:** none
- **Remaining uncertainty:** Heuristic; encoded or split secrets still pass (AL-04).

### IR-27 Acceptance runner and process launcher had no trusted/candidate distinction, unbounded output and incomplete timeout cleanup (P1, partly-fixed)

- **Problem or need:** Any directory ran as candidate code; output unbounded; descendants survived a timeout; launcher ran with the full environment and hid failures as None.
- **Evidence:** Reproduced (SA-08, SA-09). (`docs/security-audit.md`)
- **Capability:** Benchmark harness
- **Proposal:** Content-based modes, acknowledgement flag, tail-bounded output, process-group kill, explicit outcomes, reduced environment.
- **Expected benefit:** Candidate execution is no longer the default path.
- **Complexity:** low
- **Context overhead:** none
- **Security:** none
- **Verification:** python3 -m unittest tests.test_titan_shield
- **Dependencies:** none
- **Remaining uncertainty:** No isolation is provided (AL-01); POSIX only for descendant cleanup.

### IR-30 Package version had not followed the milestones and pre-release versions could not be ordered (P1, fixed)

- **Problem or need:** distribution/connect.json said 0.6.0-draft after eleven milestones, no release artifacts or checksums existed, and the installer compared only the numeric part of a version, so preview.1 and preview.2 looked equal.
- **Evidence:** M12 baseline: version 0.6.0-draft versus the claims registry's 0.11.0-draft; connect_lib.version_tuple ignored pre-release identifiers. (`docs/release-readiness.md`)
- **Capability:** Titan Connect, release tooling
- **Proposal:** One canonical semver in connect.json, version_key with semver precedence, release.py build/verify, a gate that checks the version where it is stated.
- **Expected benefit:** Consistent versions and reproducible, checkable release files.
- **Complexity:** low
- **Context overhead:** none
- **Security:** none
- **Verification:** tests/test_titan_experience.py (version ordering, release build, verify, reproducibility).
- **Dependencies:** none
- **Remaining uncertainty:** Fixed locally; not published.

### IR-02 Tautological assertion in the engineering harness test (P2, fixed)

- **Problem or need:** `assertLess(len(failed), ran + 1)` is true whenever the count is sane, so it checked nothing.
- **Evidence:** Found by manual audit of tests/test_engineering_benchmarks.py. (`tests/test_engineering_benchmarks.py`)
- **Capability:** Evaluation harness
- **Proposal:** Replaced by consistency checks between parsed counts and the failing-test list.
- **Expected benefit:** The harness parsing check is now meaningful.
- **Complexity:** trivial
- **Context overhead:** none
- **Security:** none
- **Verification:** tests/test_engineering_benchmarks.py
- **Dependencies:** none
- **Remaining uncertainty:** none

### IR-04 Memory and Verify disagree on email addresses in records (P2, open)

- **Problem or need:** A record containing an email address is rejected by titan-verify but only warned about by titan-memory.
- **Evidence:** Scenario memory/email-address-is-a-warning-not-an-error vs artifacts.privacy_errors. (`benchmarks/suites/scenarios/memory-scenarios.json`)
- **Capability:** Memory, Verify
- **Proposal:** Decide one policy for personal data across validators (reject, or warn everywhere) and document it.
- **Expected benefit:** Consistent privacy behaviour across capabilities.
- **Complexity:** small
- **Context overhead:** none
- **Security:** reduces unintended storage of personal data
- **Verification:** Add one scenario per validator for the chosen policy.
- **Dependencies:** none
- **Remaining uncertainty:** Warning may be intended for memory because users may choose to store contact names.

### IR-33 Installer and doctor output did not explain ownership, impact or the next step (P2, fixed)

- **Problem or need:** A conflict showed only a short reason; the plan command told users to re-run with --apply, which plan does not accept; doctor suggested update --apply for a modified file, which would not restore it.
- **Evidence:** M12 audit of the preview, update, uninstall and doctor flows in a scratch project. (`docs/installation/troubleshooting.md`)
- **Capability:** Installer, doctor
- **Proposal:** Explain ownership and options per conflict, print the exact apply command, add --json, and give doctor findings an impact and next step.
- **Expected benefit:** Users can tell what will happen before approving.
- **Complexity:** low
- **Context overhead:** none
- **Security:** none
- **Verification:** tests/test_titan_experience.py (preview, conflicts, json, doctor impact).
- **Dependencies:** none
- **Remaining uncertainty:** Wording is judged by reading, not measured with users.

### IR-36 Browser-level website checks are not automated (P2, open)

- **Problem or need:** Overflow at five widths, console errors, external-request capture and the keyboard and no-JavaScript journeys were run once with Playwright in a local Chromium; CI and tests/ run only the static check and the node contrast parity.
- **Evidence:** docs/website.md (Accessibility and layout checks done); tests/test_titan_launch.py has no browser test. (`docs/website.md`)
- **Capability:** Website
- **Proposal:** Add an optional local browser check script started through benchmarks/harness/procs.py, skipped without Playwright, covering widths, requests and the journeys.
- **Expected benefit:** Layout and interaction regressions are caught, not only markup ones.
- **Complexity:** medium
- **Context overhead:** none
- **Security:** none
- **Verification:** A deliberate overflow or a broken script fails the check.
- **Dependencies:** none
- **Remaining uncertainty:** Playwright is optional and absent from CI.

## Architecture opportunity (10)

### IR-05 Evidence records have no code-version field (P1, partly-fixed)

- **Problem or need:** A verification pass recorded before later changes cannot be detected as outdated (scenario: stale-results-from-an-earlier-code-version).
- **Evidence:** Known gap recorded in the scenario suite. M09 added evidence-freshness manifests and freshness.py (fingerprints, commit and contract version); the evidence record itself is unchanged and the manifest is optional. (`tests/test_titan_unification.py`)
- **Capability:** Verify
- **Proposal:** Add an optional commit or fingerprint per evidence item and a staleness check, as Memory already does for verification entries.
- **Expected benefit:** Detects stale verification evidence.
- **Complexity:** medium
- **Context overhead:** small
- **Security:** none
- **Verification:** Add scenarios for matching and changed fingerprints.
- **Dependencies:** Titan Memory fingerprint code
- **Remaining uncertainty:** Whether agents will fill the field in is a live question.

### IR-06 Research validator cannot compare claims with each other (P2, partly-fixed)

- **Problem or need:** Different versions of the same dependency, or one source cited with different dates, are not flagged across claims.
- **Evidence:** Two documented gaps in the research scenarios. M09 added same-source checks (one source cannot carry two versions or two read-dates in one record); contradictions between different sources still need reading. (`benchmarks/suites/scenarios/research-scenarios.json`)
- **Capability:** Research
- **Proposal:** Add optional `subject` to claims and a cross-claim consistency check.
- **Expected benefit:** Surfaces contradictory findings automatically.
- **Complexity:** medium
- **Context overhead:** small
- **Security:** none
- **Verification:** Scenarios research/different-versions... and contradictory-source-metadata... would flip to rejected.
- **Dependencies:** none
- **Remaining uncertainty:** Requires a stable subject naming convention.

### IR-07 Product briefs: no cross-checking of capabilities, priorities and acceptance (P2, open)

- **Problem or need:** Conflicting requirements, scope growth and acceptance criteria for optional capabilities are not detected.
- **Evidence:** Three documented gaps in the product scenarios. M08 added requirement-to-acceptance cross-checks for the new requirements record, not for product briefs, so this stays open. (`benchmarks/suites/scenarios/product-scenarios.json`)
- **Capability:** Product
- **Proposal:** Add optional links from acceptance criteria to capabilities and flag criteria that target optional or out-of-scope capabilities.
- **Expected benefit:** Catches priority inconsistencies.
- **Complexity:** medium
- **Context overhead:** small
- **Security:** none
- **Verification:** Scenarios product-brief/priority-inconsistency... would flip.
- **Dependencies:** none
- **Remaining uncertainty:** Contradictory requirements need human reading; only links can be checked.

### IR-08 Memory cannot detect contradictory current facts (P2, open)

- **Problem or need:** Two current entries that contradict each other are not flagged.
- **Evidence:** Documented gap. (`benchmarks/suites/scenarios/memory-scenarios.json`)
- **Capability:** Memory
- **Proposal:** A weak heuristic (same section, similar subject words, different values) would only produce warnings.
- **Expected benefit:** Fewer silent contradictions in project memory.
- **Complexity:** medium
- **Context overhead:** none
- **Security:** none
- **Verification:** Scenario memory/conflicting-current-facts.
- **Dependencies:** none
- **Remaining uncertainty:** High false-positive risk; keep as warning or skip.

### IR-09 No real tokenizer comparison (P2, open)

- **Problem or need:** All context sizes are characters/4 estimates, which can differ materially from real tokenizers.
- **Evidence:** Estimate is labelled everywhere; no measured error exists. (`docs/resource-measurement.md`)
- **Capability:** Flux, evaluation
- **Proposal:** Optionally accept a user-supplied local tokenizer count file, clearly labelled, without bundling a tokenizer.
- **Expected benefit:** Better calibration of the estimate.
- **Complexity:** small
- **Context overhead:** none
- **Security:** none
- **Verification:** Compare estimate with supplied counts on the eight routes.
- **Dependencies:** A tokenizer the contributor already has locally
- **Remaining uncertainty:** Which tokenizer matches Grok is unknown.

### IR-12 Better repository intelligence for large projects (P2, partly-fixed)

- **Problem or need:** Titan Engineering's inventory lists manifests and tests but offers no dependency or symbol map. Whether agents are held back by this is unknown.
- **Evidence:** M08 added skills/titan-engineering/scripts/repo_map.py (import graph, test links, change impact) with fixture tests; Python is analysed with the ast module, JS/TS only approximately. M09 review: repo_inventory (what exists), repo_map (observed relationships) and --impact (what may be affected) overlap little; no change was needed. Measured: repo_map takes about 0.9 s on this 400-file repository, so no optimisation was justified. (`tests/test_titan_intelligence.py`)
- **Capability:** Engineering
- **Proposal:** Evaluate a compact import graph for supported languages as an optional helper.
- **Expected benefit:** Faster, cheaper orientation in unfamiliar repositories (hypothesis).
- **Complexity:** medium
- **Context overhead:** small when used
- **Security:** reads files only
- **Verification:** Fixture repositories with known structure.
- **Dependencies:** none
- **Remaining uncertainty:** Whether agents are held back by orientation cost is still not shown; the helper is unmeasured on large live repositories and heuristic links can be wrong.

### IR-13 Reduce duplicated procedure text across skills (P2, open)

- **Problem or need:** Completion honesty, evidence statuses and security notes recur in several skills.
- **Evidence:** context_audit.py reports 0 errors and 0 warnings. M09 audit: exact or near duplication between SKILL.md and references is low (at most about 4.6 percent of 7-word shingles between any two files); the largest overlap, a JSON example shared by acceptance.md and evidence.md, is intentional so each record stands alone.
- **Capability:** All skills
- **Proposal:** Run the context audit's duplicate detector across all references after each milestone and move duplicates to one reference.
- **Expected benefit:** Less instruction duplication.
- **Complexity:** small
- **Context overhead:** reduces
- **Security:** none
- **Verification:** context_audit.py duplicate check stays at zero.
- **Dependencies:** none
- **Remaining uncertainty:** Current audit reports 0 warnings; benefit may be small.

### IR-17 Static design checks cover only source-level problems (P2, open)

- **Problem or need:** static_check.py reads HTML and CSS text; it cannot see rendered layout, contrast in context, focus order or dynamic states.
- **Evidence:** Documented limitation in the script output and skills/titan-design/references/advanced.md.
- **Capability:** Design
- **Proposal:** Keep rendered checks (layout_probe) for pages that can be opened locally; consider more source checks only if defects recur.
- **Expected benefit:** Honest division between objective source checks and rendered judgment.
- **Complexity:** small
- **Context overhead:** none
- **Security:** reads files only
- **Verification:** Fixture pages with known defects.
- **Dependencies:** none
- **Remaining uncertainty:** Unknown how many real defects source checks miss.

### IR-18 Pattern library is small and hand-authored (P2, open)

- **Problem or need:** 14 patterns and 17 failure modes cover common cases only; relevance relies on tags the agent supplies.
- **Evidence:** patterns.py check passes; retrieval is deterministic but its usefulness to live agents is unmeasured.
- **Capability:** Engineering
- **Proposal:** Grow the library only from observed failures, keeping each card short.
- **Expected benefit:** Targeted guidance without loading everything.
- **Complexity:** small
- **Context overhead:** small when used
- **Security:** none
- **Verification:** Add a fixture per new card.
- **Dependencies:** none
- **Remaining uncertainty:** May be unnecessary for strong hosts.

### IR-37 Website fonts are not bundled (P2, open)

- **Problem or need:** The design uses Inter and JetBrains Mono when installed and falls back to system fonts, so the site looks different on machines without them; the screenshots and social preview were made where they are installed.
- **Evidence:** docs/brand-guidelines.md (Type); website/src/styles.css font stacks. (`docs/brand-guidelines.md`)
- **Capability:** Website
- **Proposal:** Either bundle the fonts after recording their licences in THIRD_PARTY_NOTICES.md, or tune the fallback stacks and check them in screenshots.
- **Expected benefit:** Consistent typography.
- **Complexity:** low
- **Context overhead:** none
- **Security:** none
- **Verification:** Screenshots with and without the fonts installed.
- **Dependencies:** none
- **Remaining uncertainty:** Licence review needed before bundling; adds bytes.

## Hypothesis needs live validation (15)

### IR-10 Live behaviour of selective loading is unobserved (P0, open)

- **Problem or need:** Deferred references only help if a live agent actually reads them when needed.
- **Evidence:** Planned for the smoke suite.
- **Capability:** Core, all specialists
- **Proposal:** Run smoke tests S4-S6 and the first paired benchmarks with explicit approval.
- **Expected benefit:** Evidence that progressive disclosure works on Grok.
- **Complexity:** large (needs approved requests)
- **Context overhead:** none
- **Security:** none
- **Verification:** docs/runtime-validation.md S4-S6
- **Dependencies:** Authorised host access and a request budget
- **Remaining uncertainty:** Entirely unknown until run.

### IR-11 Execution-profile effect on quality is unknown (P1, open)

- **Problem or need:** ECO may under-serve tasks and APEX may over-spend; neither is measured.
- **Evidence:** Planned for the smoke suite.
- **Capability:** Core
- **Proposal:** Paired runs of one benchmark under each profile.
- **Expected benefit:** Evidence for or against the profile defaults.
- **Complexity:** large
- **Context overhead:** none
- **Security:** none
- **Verification:** docs/benchmark-protocol.md ablation configurations
- **Dependencies:** Authorised runs
- **Remaining uncertainty:** No data.

### IR-14 Record skill discoverability on hosts (P1, open)

- **Problem or need:** Descriptions are written to trigger on the right tasks, but trigger accuracy on Grok is unmeasured.
- **Evidence:** Planned for the smoke suite.
- **Capability:** All skills
- **Proposal:** Prepare 20 should/should-not-trigger queries and run them on an authorised host.
- **Expected benefit:** Tuned descriptions.
- **Complexity:** medium
- **Context overhead:** none
- **Security:** none
- **Verification:** docs/runtime-validation.md S3
- **Dependencies:** Authorised host
- **Remaining uncertainty:** No data.

### IR-15 Structured plans, requirement traces and hand-offs may reduce rework on large tasks (P1, open)

- **Problem or need:** Large tasks can lose requirements or repeat work across sessions; whether structured records reduce this is unknown.
- **Evidence:** M08 implemented validators for task plans, requirements, hand-offs, strategy changes and state models. Only fixture scenarios exist (evidence category C).
- **Capability:** Core, Verify, Product
- **Proposal:** Run paired live tasks with and without the records once live runs are allowed and compare omissions found by independent review.
- **Expected benefit:** Fewer dropped requirements (hypothesis).
- **Complexity:** medium
- **Context overhead:** deep references only; not loaded for simple tasks
- **Security:** records are local JSON; no execution
- **Verification:** Live paired runs imported as E/F evidence.
- **Dependencies:** live access
- **Remaining uncertainty:** Records could cost more tokens than the rework they prevent; effect size unknown.

### IR-19 Phase-gated reading may not change what hosts load (P1, open)

- **Problem or need:** The planner reports a first-phase footprint and Core tells the agent to read a phase's files when it enters that phase. Hosts keep earlier text in context, and may read more or less than planned.
- **Evidence:** M09 planner output (first phase 6,042 versus 17,758 all-required for apex-premium-website). Planned estimates only; no host observation.
- **Capability:** Core, Flux
- **Proposal:** Observe live which files a host reads per phase and whether quality changes.
- **Expected benefit:** Smaller early context on staged tasks (hypothesis).
- **Complexity:** small
- **Context overhead:** none
- **Security:** none
- **Verification:** Live runs imported as E evidence.
- **Dependencies:** live access
- **Remaining uncertainty:** Provider context is unmeasured; a host may ignore the phase guidance.

### IR-24 Run the agent benchmarks (P1, open)

- **Problem or need:** All 23 benchmarks have been validated only locally (fixtures, reference solutions, controls). No result of any agent run exists, so no class C or comparative conclusion is possible.
- **Evidence:** benchmarks/suites/suites.json future-live is not executable. (`docs/comprehensive-evaluation.md`)
- **Capability:** Evaluation harness
- **Proposal:** Run authorised live protocols and import the results with evidence categories E and F.
- **Expected benefit:** Reproducible evaluation from a fresh checkout.
- **Complexity:** low
- **Context overhead:** none
- **Security:** none
- **Verification:** Requires authorised live runs.
- **Dependencies:** none
- **Remaining uncertainty:** Depends on authorised usage.

### IR-28 Remote CI has never produced a result (P1, open)

- **Problem or need:** All GitHub Actions runs show jobs that did not start (account billing or spending-limit condition reported by GitHub). The workflow uses tag-pinned actions.
- **Evidence:** gh api actions runs and job annotation, 2026-12-17. M12 observed a fifth recorded run (the push of the M11 commit): jobs again ended without starting any step. TitanSkills changed no billing setting. (`docs/security-audit.md`)
- **Capability:** CI
- **Proposal:** When remote CI can run: pin actions by digest and record one passing run.
- **Expected benefit:** Remote evidence for local claims.
- **Complexity:** low
- **Context overhead:** none
- **Security:** none
- **Verification:** A completed remote run.
- **Dependencies:** none
- **Remaining uncertainty:** Depends on an account setting outside the repository.

### IR-29 Isolated candidate execution is not provided (P1, open)

- **Problem or need:** Candidate code runs as the current user; the runner can only refuse and label.
- **Evidence:** docs/security-audit.md AL-01. M12 states the limit in the FAQ, README and community guide; no container recipe was prepared because isolation could not be verified in this environment. (`docs/security-audit.md`)
- **Capability:** Benchmark harness
- **Proposal:** Document and, if wanted, ship a container recipe the user builds themselves; do not claim isolation.
- **Expected benefit:** Safer live evaluation.
- **Complexity:** low
- **Context overhead:** none
- **Security:** none
- **Verification:** Review plus a run inside the user's own isolated environment.
- **Dependencies:** none
- **Remaining uncertainty:** A recipe is only useful if someone isolates correctly.

### IR-31 Add Windows and macOS CI runs (P1, open)

- **Problem or need:** Add CI coverage for process termination, file locking, atomic replace, Unicode normalisation and case-insensitive file systems on Windows and macOS.
- **Evidence:** Only static name checks (case collisions, Windows reserved names) exist; M12 did not run any other operating system. (`docs/release-readiness.md`)
- **Capability:** Installer, packager, harness
- **Proposal:** Run the test suite and release check on Windows and macOS, by a contributor or on runners the owner chooses; record results as reported or verified accordingly.
- **Expected benefit:** Known behaviour on the main desktop systems.
- **Complexity:** low
- **Context overhead:** none
- **Security:** none
- **Verification:** Run python3 -m unittest discover -s tests and python3 tools/release.py check there.
- **Dependencies:** none
- **Remaining uncertainty:** No hosted runners were bought; community reports are user-reported only.

### IR-32 Release files are unsigned and CI actions are pinned by tag (P1, open)

- **Problem or need:** No signature or attestation exists, and the workflow references actions by tag, not commit digest.
- **Evidence:** docs/provenance.md; digests could not be obtained from an authorised source in M12 (the action repositories are outside the session's repository scope). (`docs/provenance.md`)
- **Capability:** Release, CI
- **Proposal:** Maintainer decides on signed tags or keyless attestation after a remote CI run exists; pin actions by verified digest.
- **Expected benefit:** Stronger provenance for downloads and CI.
- **Complexity:** medium
- **Context overhead:** none
- **Security:** medium
- **Verification:** A verified signature; a remote run using pinned actions.
- **Dependencies:** none
- **Remaining uncertainty:** Depends on the owner's choices and on remote CI becoming available.

### IR-16 Deterministic strategy suggestion may or may not match what hosts do (P2, open)

- **Problem or need:** route.py now suggests a strategy and phases from structured metadata.
- **Evidence:** tests/test_titan_intelligence.py checks determinism and mapping only.
- **Capability:** Core
- **Proposal:** Observe live whether the suggested strategy is followed and whether outcomes improve.
- **Expected benefit:** Proportionate workflow (hypothesis).
- **Complexity:** small
- **Context overhead:** none beyond route output
- **Security:** none
- **Verification:** Live observation.
- **Dependencies:** live access
- **Remaining uncertainty:** The mapping rules are judgments, not measured optima.

### IR-20 Evidence freshness depends on agents recording fingerprints (P2, open)

- **Problem or need:** freshness.py can only judge entries that list input fingerprints; an agent that omits them gets unknown_freshness.
- **Evidence:** tests/test_titan_unification.py covers the classes. (`tests/test_titan_unification.py`)
- **Capability:** Verify, Flux, Memory
- **Proposal:** Observe whether agents record and use manifests; consider generating the manifest from a test run if they do not.
- **Expected benefit:** Fewer repeated checks without trusting stale ones (hypothesis).
- **Complexity:** small
- **Context overhead:** deep reference only
- **Security:** reads files inside the project root
- **Verification:** Live paired tasks.
- **Dependencies:** live access
- **Remaining uncertainty:** Overhead of writing manifests may exceed the checks it saves.

### IR-23 Open scenario gaps need semantic reading or format changes (P2, open)

- **Problem or need:** Six of 16 documented scenario gaps remain open (for example linking acceptance criteria to capabilities, contradictory facts, scope relevance).
- **Evidence:** docs/comprehensive-evaluation.md section 5; benchmarks/suites/gap-review.json. No gap was shown to be a software defect. (`docs/comprehensive-evaluation.md`)
- **Capability:** Verify, Memory
- **Proposal:** Decide per gap whether a format change is justified; do not add keyword matching that appears to detect meaning.
- **Expected benefit:** Reproducible evaluation from a fresh checkout.
- **Complexity:** low
- **Context overhead:** none
- **Security:** none
- **Verification:** python3 tools/titan_eval.py suite comprehensive
- **Dependencies:** none
- **Remaining uncertainty:** Priority depends on whether live use shows these cases occur.

### IR-34 Confirm private vulnerability reporting (P2, open)

- **Problem or need:** SECURITY.md names GitHub private vulnerability reporting, a repository setting no code here can change or check.
- **Evidence:** SECURITY.md states the pending state; no remote setting was changed. (`SECURITY.md`)
- **Capability:** Security process
- **Proposal:** The repository owner enables it and updates SECURITY.md.
- **Expected benefit:** A private channel for reports.
- **Complexity:** low
- **Context overhead:** none
- **Security:** none
- **Verification:** Check the repository's Security tab.
- **Dependencies:** none
- **Remaining uncertainty:** Owner action.

### IR-35 The website is built but not deployed (P2, open)

- **Problem or need:** tools/titan_site.py builds and checks the site locally; no host, domain or base_url exists, so nobody outside a checkout can read it.
- **Evidence:** website/site.json base_url is empty; docs/website-deployment.md lists zero-cost options; claim website-deployed is REJECTED. (`docs/website-deployment.md`)
- **Capability:** Website
- **Proposal:** An owner chooses a free host (for example GitHub Pages from a branch), sets base_url, deploys a committed build and records it in docs/release-readiness.md.
- **Expected benefit:** A public, readable entry point with the evidence pages.
- **Complexity:** low
- **Context overhead:** none
- **Security:** none
- **Verification:** The recorded address serves the build of a recorded revision; titan_site.py check passes on that revision.
- **Dependencies:** none
- **Remaining uncertainty:** Owner action and account settings.
