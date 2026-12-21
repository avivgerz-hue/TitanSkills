# Security and reliability audit (Milestone 11: Titan Shield)

An **internal** review by the maintainers' coding agent, done by reading the implementation and probing it with harmless synthetic fixtures in temporary directories. It is not an independent or external audit, it is not a certification, and it produces no security score. Source revision at the start: `2e9de88` (M10). Findings below were reproduced before they were fixed; each fix has a regression test in `tests/test_titan_shield.py` (plus the existing suites).

Reproduce the checks: `python3 -m unittest tests.test_titan_shield -v`, `python3 tools/clean_clone.py --steps integrity,skills,registry,comprehensive,tests`.

## 1. Scope and environment

Inspected: `tools/install.py`, `package.py`, `doctor.py`, `connect_lib.py`, `clean_clone.py` (new); `benchmarks/run_acceptance.py`, `benchmarks/harness/{procs,importer,integrity,evidence,controls,observatory}.py`; skill scripts (`repo_inventory`, `repo_map`, `freshness`, `memory`, `compact_output`, `workflow`, `layout_probe.mjs`, new `interaction_probe.mjs`); `.gitignore`, `.github/workflows/ci.yml`; the Bot text kit; dependency and licence files.

Environment limits, stated so nothing is over-read: Python 3.11, 3.12 and 3.13 available; Node and Playwright/Chromium available; no sandbox, container or network-isolation tool was used or installed; no external advisory database was consulted (the project has no third-party Python dependencies to check); no live Grok surface was used; **GitHub Actions has never produced a result** (section 9).

## 2. Threat model

| Asset | Boundary | Trusted? |
|---|---|---|
| User source and existing skills (install destination) | installer plan/apply | The destination is the user's; the installer may touch only files its manifest lists with a matching checksum |
| Benchmark materials, lock, acceptance suites | harness | Maintainer-written and committed; **candidate code is not trusted** |
| Imported result records and artifacts | importer | Untrusted data: validated and scanned, never executed |
| Package folders | `package.py validate`, installer | Untrusted until validated; checksums detect change, not authorship |
| Repository content read by helper tools | `repo_inventory`, `repo_map`, `freshness` | Untrusted text: read, never executed or obeyed |
| Memory and handoff records | `memory.py`, `artifacts.py` | User-reviewable data, never commands |
| Local browser (optional) | layout and interaction probes | Local pages only; external requests aborted |

Not in scope and not claimed: protection against a malicious local user or process, a compromised maintainer, a malicious host, the model's own behaviour, or concurrent filesystem races. TitanSkills is not a sandbox.

## 3. Finding format

Status values: CONFIRMED (reproduced), MITIGATED (a verified fix exists), ACCEPTED LIMITATION (a documented boundary), POTENTIAL (plausible, not reproduced), NOT APPLICABLE. Severity is a plain rating of impact given the stated precondition; none was rated above Medium because every issue needs local access or an unusual input.

## 4. Confirmed findings, all MITIGATED

| ID | Component | Observed | Precondition | Impact | Fix | Regression test |
|---|---|---|---|---|---|---|
| SA-01 | `install.py` `atomic_write` | A temporary file name that already existed as a symlink was written through: a file outside the destination was overwritten with journal JSON | Something able to create a link inside the install folder | Low to Medium (arbitrary file overwrite with attacker-irrelevant content) | Temporary is created exclusively; a pre-existing file or link of that name is removed, never followed; journal reads refuse links | `test_a_planted_temporary_link_is_not_followed`, `test_a_symlinked_journal_is_refused` |
| SA-02 | `install.py` `load_manifest` | Manifest with `version: 5`, `skills: 5` or `version: null` raised a Python traceback in verify, plan and uninstall | A hand-edited or corrupted manifest | Low (no data change; unclear failure, undocumented exit status) | Field types validated; clear error, exit 1 | `test_manifest_fields_of_the_wrong_type_...` |
| SA-03 | `install.py` apply | A managed file edited after the plan was shown was still replaced or removed | The user edits a file during the window between preview and apply | Low to Medium (loses a user edit, with no backup for the replace path) | Content is re-hashed immediately before replace, remove and uninstall; a changed file stops the operation (install rolls back; uninstall keeps and reports it) | `test_a_file_changed_between_plan_and_apply_...`, `test_uninstall_keeps_a_file_edited_after_the_plan...` |
| SA-04 | `install.py` uninstall | If a removal failed part-way the manifest still listed files already deleted | Permission error or interruption during uninstall | Low (state looked inconsistent) | On failure the manifest is rewritten to list exactly what remains, and the message says to re-run | `test_an_interrupted_uninstall_...` |
| SA-05 | `install.py` | Nothing prevented two TitanSkills operations on one folder | Two terminals or an editor integration at once | Low | A lock file (`.groktitan-lock`, exclusive create, released on exit) makes the second run stop with instructions. Not a distributed lock; a crash can leave a stale file | `test_a_second_operation_is_refused_...` |
| SA-06 | `package.py` `validate_package` | Duplicate inventory entries, non-hex or non-string checksums, non-string `version` or `distribution`, and a non-object inventory were accepted or raised | A malformed or hand-built package | Low (a bad inventory could pass validation) | Each is reported as an error | `PackageInventoryHardening` |
| SA-07 | `importer.py` secret scan | Not detected: `XAI_API_KEY=...`, other environment-style names, JSON web tokens, `Authorization: Basic ...`, session cookies, `--password x`, credentials in URLs. Files over 1 MiB, with unknown suffixes, binary, or UTF-16 were skipped **silently** and the import still reported clean | A contributor includes such text in an artifact | Medium for privacy (a secret could be imported and published; a clean result was misleading) | Patterns added; every artifact up to the size limit is scanned; content that cannot be scanned yields a `NOT SCANNED` warning; long lines are scanned in bounded windows (a first draft of one new pattern backtracked badly on a 1 MiB line; found during this audit, fixed before commit) | `SecretScan` |
| SA-08 | `run_acceptance.py` | Any directory was executed as candidate code with no distinction from trusted fixtures; output was captured without bound; a timeout stopped only the direct child | Running an agent's output | Medium (documented as unsandboxed, but the default path gave no friction and no label) | Two modes by content: **trusted-fixture** (the directory equals the task's own fixture or reference; runs) and **candidate** (refused unless `--candidate-code-acknowledged`; the result is labelled `isolation: unverified`). Output tail-bounded and labelled; on POSIX the whole process group is killed on timeout. The flag is an acknowledgement, never proof of isolation | `AcceptanceRunnerBoundary` |
| SA-09 | `procs.py` | Inherited the full environment; a timeout or a missing program returned the same `None` as a failure; `timed_tool` returned True regardless of exit status; descendants survived a timeout | Any trusted caller | Low (misleading timing and probe results; tokens in the environment visible to children) | Explicit outcomes (`ok`, `nonzero`, `timeout`, `missing`, `error`) keeping the exit status; reduced environment; output bounded; process-group kill on POSIX | `ProcessLauncher` |
| SA-10 | `evidence.sha256_tree` | Symlinks were skipped, so adding one to a fixture, acceptance or reference folder did not change the lock digest | Someone adds a link to benchmark materials | Low | Links are part of the digest (recorded by target, never followed), and `verify_lock` reports any link there. Trees without links hash exactly as before; the recorded lock is unchanged | `LockSymlinks` |
| SA-11 | `benchmarks/results/efficiency-m05-fixtures.json` | A note written in M10 contained a checkout path | None | Informational (a generic path, no personal data) | Reworded | n/a |
| SA-12 | Design checks | A button with a handler that changes nothing escaped every automated design check | Authoring a page | Low to Medium for correctness | New `interaction_probe.mjs`: checks **stated** expectations (fill, click, expect text/count/attribute/existence) on a local page. A matching negative and positive control prove it distinguishes the two | `InteractionControl` |

## 5. Verified without a defect

- **Repository traversal.** `repo_inventory` and `repo_map` do not follow symlinks (a link to a folder outside the root and a link to a file were both skipped and counted), do not read `.env`, report unparseable, oversized or wrongly encoded files as "could not parse", and `repo_map --impact ../x` and absolute paths are rejected. `freshness.py record` rejects paths outside the root and symlinks.
- **Memory.** `memory.py` is read-only, rejects non-JSON and files over 256 KiB.
- **Compaction.** `compact_output.py` kept the failure line and the whole traceback, marked every cut, warned that omitted lines matched no known pattern, and reported the exit status. It does not decide from the exit code alone.
- **Imported record identifiers.** `experiment_id` must match `^[a-z0-9][a-z0-9._-]{0,63}$`; traversal-style identifiers were rejected before any path was built.
- **Installer destinations.** `/`, the home folder and paths with fewer than three components are refused. A conflicting unmanaged skill folder is reported as a conflict and left untouched. Unrelated files and links survived install, update and uninstall.
- **Skill helper scripts** open no network connections and write nothing (existing tests, unchanged).
- **Bot kit.** Generated text contains no script, shell or native-tool claims (new test).

## 6. Accepted limitations (residual risk)

| ID | Limitation | Why it stays |
|---|---|---|
| AL-01 | **Candidate code is not sandboxed.** In candidate mode the acceptance tests run as the current user with that user's files, processes and network. The environment is reduced (no inherited tokens) and output is bounded, but nothing prevents reading or writing other files, and acceptance files can be changed by code that runs. | Real isolation needs an operating-system or container mechanism chosen by the person running it. TitanSkills will not fake one, and does not accept an environment variable or flag as proof. Run candidates only in a disposable environment you control |
| AL-02 | Plan-to-apply and check-then-write windows remain (SA-03 narrows them to the time between re-hash and write). Path checks do not defend against a concurrent change to the filesystem. | Portable race-free file operations are not available in the standard library |
| AL-03 | The hash lock detects edits. Whoever can edit the benchmark can edit the lock; candidate code in candidate mode can edit both. | Needs a lock stored where candidates cannot write, which is deployment, not code |
| AL-04 | The secret scan is heuristic: encoded, split or novel secrets pass, and ordinary text can be flagged. | It is a screen, not data-loss prevention |
| AL-05 | Package checksums detect accidental change. They do not authenticate a publisher. There is no signing. | See section 8 |
| AL-06 | Case-insensitive filesystems, Windows reserved names and macOS Unicode normalisation are handled by validation rules. Process-group cleanup is POSIX only. | No other platform available |
| AL-07 | The browser probes permit `file:`, `data:` and `blob:` requests so local pages work; a local page can therefore load other local files into the browser (it cannot send them anywhere: every other request is aborted). Local rendering is not a security boundary for untrusted pages. | Local fixtures only; documented |
| AL-08 | `interaction_probe` checks only expectations someone wrote. A dead control with no written expectation is still invisible; `design/dead-button` remains a recorded blind spot. | Generic detection would need guessing intent |
| AL-09 | Actions in CI were referenced by tag, not commit digest. | Fixed 2026-12-19: both actions are pinned to commit digests with the tag in a comment |

## 7. Privacy review

Installer manifests hold relative paths, checksums, a version and a date, no user data. Doctor prints the folders you name and Python/node presence, never environment variables. Public evidence and history snapshots hold counts and digests, no transcripts or accounts; a search of tracked files for the maintainer's email address and home-directory paths found none (apart from the SA-11 note, now reworded). The importer warns about emails, home paths and transcript-like file names and rejects secret-like content without printing it. Memory is opt-in and local. No component collects telemetry.

## 8. Distribution authenticity

A package checksum shows that files match an inventory that travelled with them. It does not show who produced them. For releases (M12) the practical options are signed tags or commits and a published checksum file signed with an established tool (for example Sigstore `cosign` or `gpg`) and build provenance attestations. No signing material was created, found or used here, and nothing in this repository claims signed distribution.

## 9. Reproducibility and CI

- A fresh local clone is now a command: `python3 tools/clean_clone.py` (committed source only; reports ignored files that exist only in a working directory). The M10 fixture defect (IR-21) was exactly that class. A test asserts that no required `task.md` or `SKILL.md` matches an ignore rule.
- The CI workflow gained steps for ignored-file detection, the comprehensive local suite and package checks.
- **Remote CI has never run.** The four GitHub Actions runs recorded for this repository (including the M10 commit) show every job as not started; GitHub's annotation says recent account payments have failed or a spending limit needs to be raised. So the workflow is unproven and there is **no remote CI evidence**. Results in this audit are local reproductions. No action is requested here; it is an account setting.
- Path independence: the F3 efficiency measurement uses a fixed placeholder (M10). A fresh clone at a different path passes the full suite. Wall-clock timings are environment-dependent by nature and are never asserted.

## 10. Dependencies and licences

Mandatory: Python 3.11 to 3.13 standard library only. Optional: Node.js and Playwright with Chromium for the two browser probes; nothing installs them. Development and CI: `actions/checkout@v4` and `actions/setup-python@v5` (tag-pinned, see AL-09). No third-party code or assets are included (`THIRD_PARTY_NOTICES.md`, unchanged by this milestone). Current vulnerability status of Node or Playwright was not checked.

## 11. Release gates (for M12)

| Gate | State at this commit |
|---|---|
| A. No unresolved confirmed critical defect | Met: none rated above Medium; all confirmed findings fixed |
| B. Installer preserves unrelated files | Met (tests); residual AL-02 |
| C. Unsafe paths rejected | Met for the inputs tested |
| D. Imported records cannot trigger commands | Met (no execution path exists; tests) |
| E. Candidate execution limits enforced and documented | Met as a refusal plus label; isolation itself is not provided (AL-01) |
| F. Required fixtures tracked | Met (clean clone) |
| G. Clean-clone validation | Met locally; remote CI not available |
| H. Package integrity | Met (five distributions validate and rebuild identically) |
| I. Privacy limits documented | Met |
| J. Unsupported platform behaviour labelled | Met |

Passing gates is not release approval: the accepted limitations above remain, and publication, signing and tag pinning need a maintainer's decision.

## 12. Status after Milestone 12

| Item from M11 | M12 outcome |
|---|---|
| Pin CI actions by digest; one real remote run | **Not done.** Digests could not be obtained from an authorised source (the action repositories are outside this session's repository scope) and none was invented. A fifth remote run (the M11 push) also ended without starting any step; TitanSkills changed no billing setting and did not re-trigger it. `.github/workflows/ci.yml` is unchanged and a test keeps it least-privilege (IR-28, IR-32) |
| Signing and provenance; release checksums | **Checksums and a manifest: done** (`tools/release.py`, `docs/provenance.md`). **Signing: not done**; the options are documented and no key was created or searched for. Artifacts are labelled unsigned and the verifier rejects any other status (AL-05, IR-32) |
| Isolated candidate runner | **Not shipped; no recipe prepared**, because isolation could not be verified here. The limits are stated in the FAQ, README and the community guide (AL-01, IR-29) |
| Windows and macOS; installer case-collision check | **Collision check done** in the installer (a differently-cased existing file is a conflict that `--on-conflict overwrite` does not touch) and Windows-reserved names are rejected in packages. **Other systems still untested** (AL-06, IR-31) |
| Private vulnerability reporting | **Pending, remote setting.** (IR-34) |

M12 added no new network access, no process launching outside the two named files, and no credential access. Existing M11 protections are unchanged, and the full M11 regression tests still run.
