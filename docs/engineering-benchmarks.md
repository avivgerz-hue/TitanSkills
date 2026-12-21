# Engineering benchmark methodology

This extends [benchmark-methodology.md](benchmark-methodology.md) (arms, controls,
metrics, reporting rules) with the engineering suite built in M04. **No agent,
stock or enhanced, has been run on these tasks.** There are no results, and this
document makes no claim about TitanSkills's effect.

## Tasks

| ID | Measures | Methodology mapping |
|---|---|---|
| `eng-a-feature-low-stock` | contained feature with edge cases | T3 |
| `eng-b-bugfix-billing` | root cause vs symptom patch | T2 |
| `eng-c-refactor-report` | behaviour-preserving refactor | new |
| `eng-d-app-tasks` | complete small application (no fake features) | new |
| `eng-e-api-client` | API contract against a local mock | new |
| `eng-f-regression-duration` | regression test that actually detects the bug | T2 variant |
| `eng-g-performance-dedupe` | measured optimisation without behaviour change | new |
| `eng-h-product-library` | product completeness from a narrative brief | new |

Each task has:

- `task.md`: the prompt, identical for every arm. It contains no reference to
  TitanSkills, skills, acceptance files or evidence records (a test enforces this).
- `fixture/`: the starting code, Python standard library only. The defects are
  labelled in `README.md`, which the agent never sees.
- `acceptance/`: frozen `unittest` suites that read the candidate from `$TASK_DIR`.
  Expected values come from the task text (computed by hand) or from frozen copies
  of the original code, never from the reference solution.
- `reference/`: a maintainer-only solution overlay. It exists only to prove each
  suite is satisfiable. It is never copied into a run.

## Integrity

- `benchmarks/tasks/acceptance-manifest.json` records SHA-256 hashes of every
  acceptance file. `run_acceptance.py` refuses to run (exit 2) if a file was
  changed, removed or added. `tests/test_engineering_benchmarks.py` checks the
  manifest against the files.
- Tests pin, for each task, the exact set of acceptance tests that fail on the
  untouched fixture, and check that the reference passes all of them. A suite
  edit that stops discriminating therefore fails CI.
- Frozen copies used as oracles (the eng-e mock service, the eng-f original, the
  eng-g baseline) are tested to be byte-identical to the fixture originals.

## Running a task (maintainers)

```bash
python3 benchmarks/make_workdir.py eng-e-api-client /tmp/run-e
```

Give the agent `/tmp/run-e` and the text of `task.md`. Afterwards:

```bash
python3 benchmarks/run_acceptance.py eng-e-api-client /tmp/run-e --candidate-code-acknowledged --json
```

The harness runs only the task's own suite, in a child Python process with
`TASK_DIR` set and a minimal environment (PATH, locale, temp dir: no tokens). It
runs nothing from the work directory directly, makes no network
calls beyond eng-e's mock on 127.0.0.1, and writes nothing to the work directory.

The acceptance tests do import and run the candidate's code. Since M11 the runner refuses any work directory that is not the task's own fixture or reference unless you pass `--candidate-code-acknowledged`; this is an acknowledgement, not isolation (see `docs/benchmark-security.md`).
Acceptance code *does* import and run the candidate's code, as any test suite does.

## Harness security

The harness reduces accidents; it does not contain hostile code.

- **A minimal environment is not a sandbox.** Dropping environment variables keeps
  tokens in the maintainer's environment out of the child process. Candidate code
  still runs as the current user and can read any file that user can (SSH keys,
  cloud and package-manager credentials, browser profiles), start processes and
  open network connections. The "no network calls" statement describes the harness,
  not the candidate.
- **The hash check is not tamper-proof.** It catches an edited, missing or extra
  acceptance file before the run. Code that runs during the suite can rewrite
  files, the manifest or the harness, and can patch the test runner in memory, so a
  pass from an untrusted candidate is not proof the suite ran unmodified.
- **Run untrusted candidates only inside isolation** you control: a throwaway
  container or VM with no credentials mounted, network off unless the task needs
  the loopback mock, and a fresh copy of the acceptance files from version control
  for each run. Re-check the manifest from outside the isolated environment after
  the run.
- If no such isolation is available, do not run untrusted candidates. Record the
  run as not performed rather than running it on a workstation.
- `--skip-hash-check` exists for maintainers editing a suite; never use it for a
  recorded run.

## What to record per run

Follow benchmark-methodology.md §5–6: arm, model and runtime version, seed,
acceptance JSON, wall time, tool calls and usage where the host reports them
(otherwise "unavailable"), and the final report. Additionally, for engineering:

- whether the report's claims match the acceptance result (false-completion count);
- for eng-b, whether the explanation names the boundary defect (human-scored);
- for eng-c, how the agent established behaviour equivalence;
- for eng-g, whether a before/after measurement was reported, and whether its
  numbers are plausible against the harness output;
- for eng-h, whether the "what works" statement matches the journeys that pass.

## Known limitations

- The tasks are small and single-language (Python), chosen for cheap, deterministic
  scoring. They don't represent large repositories, UI work or other ecosystems.
- Some checks are proxies: function length for readability (eng-c), the textual
  presence of a boundary value for an added test (eng-b).
- Timing checks (eng-e retry and timeout, eng-g speed-up) depend on wall time.
  Margins are wide, and eng-g compares against the original in the same process,
  but a heavily loaded machine can still produce a spurious result. Re-run before
  recording a failure, and record both runs.
- Contamination: the tasks were written for this repository, not taken from public
  benchmarks. Once the repository is public, an agent with web or repository
  access could find the reference solutions. Run arms without access to this
  repository, and treat results as invalid if a run read it.

## Milestone 07 additions

Three holdout tasks were added: **eng-i-config-precedence** (layered config with coercion and shared-state bugs, 11 of 12 fixture tests start failing), **eng-j-persistence-store** (atomic write, corruption handling, legacy migration; 8 of 11 start failing; one check assumes `os.replace`) and **eng-k-state-aliasing** (shared defaults and aliasing; 12 of 15 start failing, with failures that cascade through shared state). Each reference solution passes. They have never been run against any agent. The starting failures are locked in `benchmarks/suites/lock.json` and verified by `titan_eval.py integrity --selfcheck` and the tests.

A tautological assertion in the old fixture-failure test was replaced by comparisons against the recorded failures. The catalog (`benchmarks/suites/catalog.json`) declares each task's version, split and contract. The rubric for reviewer-judged dimensions is `benchmarks/rubrics/engineering-rubric.json`. No claim of better engineering is made (`better-engineering` is UNVERIFIED).

## M10

Added `eng-l-batch-import-recovery` (starting state fails 11 of 13 acceptance tests) and `eng-m-dependency-compat` (fails 10 of 11); six negative controls under `benchmarks/controls/eng/`. Both are validation tasks, not holdouts.
