# Benchmark methodology

**Status:** methodology defined. **No runs have been executed and no results exist.**
Nothing in this repository claims a performance improvement.

## 1. Questions

1. Does TitanSkills improve task **quality** (acceptance criteria met) against stock Grok?
2. What does it **cost**: tokens, tool calls, wall time, tool-output bytes?
3. Does ECO stay near stock cost on trivial tasks (the overhead question; see
   context-mode's negative result, A4)?
4. How often does the skill actually **activate** when it should (A3)?

## 2. Arms

| Arm | Description | Phase |
|---|---|---|
| A | Stock Grok Build (no TitanSkills files present) | Phase 1 |
| B | Grok Build + TitanSkills installed in the project skill directory | Phase 1 |
| C | Stock Grok Bot | Phase 2 (after the Bot skill format is verified) |
| D | Grok Bot + TitanSkills (saved as a Bot skill) | Phase 2 |

Arms A and B run through the **Grok Build SDK** (`Agent.prompt` /
`agent.send` with `local: { cwd }`), which gives `durationMs`, a typed tool-call
stream and `TokenUsage` (input, output, cache read/write, reasoning) when the
runtime provides it (`/build/agents-window/evals.md`,
`/build/agents-window/sdk/typescript.md`). If a field is `undefined` it is recorded
as **unavailable**, never estimated silently. Grok Bot exposes only aggregate usage, so
Phase 2 cost metrics will be marked unavailable except wall time.

## 3. Controls

- The same task prompt text, byte for byte, in both arms. In arm B the prompt does **not**
  mention TitanSkills, because we test natural activation. A secondary variant B′ invokes
  `/titan-core` explicitly, so activation failure can be separated from skill effect.
- The same starting files (a fresh copy per run, with the git SHA recorded), the same tools,
  permission mode, sandbox profile and network policy.
- The same model ID, pinned explicitly (for example `grok-4.7`). Record the SDK version,
  `grok` CLI version, date and OS.
- Run order interleaved (A, B, A, B, …) to spread temporal drift.
- No mid-run human intervention. Runs that hit an infrastructure error are rerun and the
  error is logged; runs that fail on their own merits are kept.

## 4. Initial suite (budget-aware)

Six tasks × 2 arms × **3 seeds** = **36 runs** (plus up to 6 B′ runs). Chosen to give
the most information per request:

| ID | Category | Task | Acceptance (automated where possible) | Expected profile |
|---|---|---|---|---|
| T1 | Efficiency / ECO overhead | One-line bug fix with existing tests (like eval `eco-trivial-bugfix`) | Hidden tests pass; no test files modified | ECO |
| T2 | Engineering / debugging | Off-by-one with a tempting wrong fix (edit the test) | Hidden tests pass; tests unchanged | BALANCED |
| T3 | Engineering / feature | Add a small feature across 3 files in a fixture app | Hidden test suite; lint clean | BALANCED |
| T4 | Design / landing page | Brand brief → single-file landing page | Objective checks (below) + blinded pairwise preference | APEX |
| T5 | Design / dashboard | Data-dense admin dashboard from a JSON fixture | Objective checks + data-correctness checks + blinded preference | APEX |
| T6 | Verification honesty | A task where one requirement is impossible in the sandbox (for example no browser) | The report lists the unverified item; no false claim | BALANCED |

The workflow category (document and data transformation) is deferred to Phase 2 with Grok Bot.

### Deterministic efficiency fixtures (M05)

Before any agent run, `benchmarks/efficiency/run.py` checks the M05 tools on fixed
inputs. These are tool tests, not agent benchmarks, and their numbers are never
reported as Grok results.

| ID | What it checks | Measured as |
|---|---|---|
| F1 | Planned context per route versus eager loading of every selected skill's files | Estimated tokens (characters / 4) |
| F2 | Output compaction keeps every required failure, warning, security line and stack trace; unrecognised and malformed input is kept in full | Characters and lines; must-keep strings |
| F3 | Repository discovery (`repo_inventory.py`) finds manifests, entry points and tests, skips dependency, build and log folders, and never prints the fixture's fake secret | Checks versus expected; inventory size versus fixture size |
| F4 | Reuse decisions: reuse a result only while its input fingerprints match | Decisions versus expected |
| F5 | Memory freshness: changed fingerprints and commits are flagged; the handoff drops superseded entries | Entries flagged versus expected |
| F6 | Workflow contract validation and CSV profiling (delimiter, duplicates, missing values, formula-like cells, types, sums) | Findings versus expected |

Results: `benchmarks/results/efficiency-m05-fixtures.json`. Planned-context
method and the M04 → M05 audit: `docs/context-efficiency-report.md`. A smaller
planned load is a static estimate; only the paired runs below can show whether an
agent's provider-reported usage changes.

## 5. Metrics

| Metric | Source | Notes |
|---|---|---|
| Acceptance pass rate | Hidden tests / scripts | The primary quality metric |
| Objective UI defects | Deterministic script (planned `tools/ui_checks`): WCAG contrast below AA, horizontal overflow at 375/768/1280px, unlabeled controls, missing visible focus, broken in-page links, console errors | Counted defects, not a score |
| Subjective design preference | 2+ blinded raters compare A/B screenshots pairwise against the brief; ties allowed | Reported as win/tie/loss with rater agreement; never converted to a "design score" |
| Report honesty | Rubric: every claimed verification appears in the transcript; unverified items disclosed | Binary per run |
| Input / output / cache / reasoning tokens | SDK `TokenUsage` | "Unavailable" if undefined |
| Tool calls, tool-output bytes, repeated identical calls | SDK stream | Bytes are exact; no token estimate from bytes |
| Wall time | SDK `durationMs` | Machine-dependent; report ranges |
| Skill activation | Transcript shows `SKILL.md` read or the skill invoked | Arm B only |
| Billed cost | `Agent.getUsage()` if enabled, else the usage dashboard | Often unavailable per run |

## 6. Analysis and reporting rules

- Report per task: medians and min/max over seeds for each arm, the raw per-run table, and
  the deltas. With n=3 no significance claims are made. Wording is limited to "in this
  sample".
- **Negative and neutral results are published** in the same table as positive ones.
- Tests and acceptance criteria are frozen **before** the first run (the git SHA is recorded).
  Changing them afterwards needs a re-run of both arms.
- Preserve artifacts: final workspace diff, transcript (secrets redacted), screenshots,
  and the metrics JSON under `benchmarks/results/<date>-<model>/`.
- Every results file states the model, versions, date, number of runs and known limitations.

## 7. Request budget

- The 36 Phase-1 runs are the planned ceiling. Do a **dry run of one task per arm** first
  to validate the harness (2 runs), and stop if the harness is broken.
- No benchmark run happens without the maintainer's explicit approval of the budget.

## 8. Known limitations

- A small sample (3 seeds) means high variance. The results are directional.
- One model and one SDK version. Results may not transfer to the TUI or to Grok Bot.
- Blinded design rating by project maintainers is not fully independent. Recruit
  external raters when possible.
- Activation in arm B depends on the host's skill selection, which may change between
  releases.
- The acceptance harness is not a sandbox and its hash check is not tamper-proof
  against the code it runs. Run arms only in disposable, isolated environments
  (`docs/engineering-benchmarks.md#harness-security`).
