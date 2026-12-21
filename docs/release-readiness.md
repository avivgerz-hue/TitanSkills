# Release readiness

Version **0.12.0-preview.1**, a **technical preview**. This page says what is finished, what was only validated locally, what nobody has verified, and what blocks a stronger label. The version is set in one place, `distribution/connect.json`.

## Status words (not interchangeable)

| Word | Meaning here |
|---|---|
| IMPLEMENTATION COMPLETE | The software exists in the repository |
| LOCALLY VALIDATED | Deterministic tests or checks passed on synthetic fixtures, on Linux, in this development environment |
| DOCUMENTATION-SUPPORTED | Dated official documentation describes the mechanism |
| LIVE-VERIFIED | An authorised live Grok host showed the behaviour. **Nothing is at this level** |
| RELEASE-READY | Every gate below passes, including the ones that need external evidence. **Not reached** |

## Baseline recorded before this milestone (Milestone 11 commit `223fb2b`)

| Item | Value |
|---|---|
| Automated tests | 683 passed (Python 3.13 in the working tree; 3.11, 3.12, 3.13 in a fresh clone) |
| Package version in `distribution/connect.json` | `0.6.0-draft` (stale: it had not followed the milestones) |
| Distribution formats | 5: plain skills, native plugin, portable agent plugin, marketplace layout, Bot kit |
| Release artifacts, checksums, manifest | none existed |
| Actually tested OS | Linux only |
| Remote CI runs | 5 recorded, 0 results: every job ended without starting any step (annotation: account payment or spending limit). Not touched by TitanSkills |
| Initial context, APEX routes (estimates) | 17,758 (premium website) and 18,710 (complete app) against advisory targets of 14,000: open as IR-03 |
| Open security limits | no sandbox, no signing, race windows, heuristic secret scan, tag-pinned CI actions |

Current numbers come from the commands below, not from this table.

## What this milestone changed (see the [changelog](../CHANGELOG.md))

One canonical semver version; reproducible release zips with a manifest and checksums, and a verifier; `release.py` gates; clearer installer previews, conflict explanations and `--json`; a doctor that states impact and next step; case-collision and Windows-name checks; start-here, configuration, FAQ, examples, provenance and contributor docs; generated website data. Milestone 13 added the static website (`tools/titan_site.py`, built and checked locally, **not deployed**: IR-35) and a [launch checklist](launch-checklist.md).

## Gates

`python3 tools/release.py check` reports each of these as `pass`, `fail` or `not-run`. **`not-run` is not a pass.**

| Gate | Command | State |
|---|---|---|
| One version everywhere it is stated | `release.py check` | checked |
| Distributions build to identical bytes twice | `release.py check`, `release.py rehearse` | checked |
| LICENSE and THIRD_PARTY_NOTICES.md in every package | `release.py check` | checked |
| Package validation (no private or development files; checksums; case and Windows-name rules) | `release.py check` | checked |
| Documented commands name real scripts and options; links resolve | `release.py check` | checked |
| Working tree equals committed source | `release.py check` | checked |
| Skills, registry, context audit, compatibility matrix, reference graph, claims, register, benchmark integrity, comprehensive evaluation, tests on 3.11 to 3.13, in a fresh clone | `python3 tools/clean_clone.py` | local reproduction of CI |
| Release artifacts verify against the manifest | `release.py build` then `release.py verify` | checked |
| Remote CI result | none | **not-run** (jobs do not start; not a TitanSkills defect and not changed by it) |
| Live Grok discovery and behaviour | `docs/runtime-validation.md` | **not-run** |
| Signature | none | **not-run** (artifacts are unsigned) |

A local clean-clone run is not a remote CI run, and nothing here claims otherwise.

## Release blockers versus disclosed limitations

**A blocker** is a defect that would make a preview harmful or dishonest. None is open at this commit. The conditions that would **become** blockers: the installer overwriting or deleting an unrelated user file under documented use; a package missing a required resource or licence notice; a fresh-clone check failing; an untrusted record causing command execution; a public claim shown to be false.

**Disclosed preview limitations**, each stated wherever a user meets it:

| Limitation | Where stated |
|---|---|
| Unsigned artifacts | provenance, release manifest |
| Heuristic secret detection | security audit |
| No candidate-code sandbox | security audit, community evaluation, FAQ |
| Filesystem race windows remain; the installer is not a transaction | security audit |
| APEX routes exceed advisory context targets (IR-03) | improvement register, website context lab |

Judgement: these limits are acceptable for a **technical preview** that says so, and are the reason it is not labelled beta, release candidate or stable.

## Platforms

| | Status |
|---|---|
| Linux, macOS, Windows | Python 3.11, 3.12, 3.13 |
| Windows, macOS | Names that Windows cannot create, and names that differ only by case, are rejected when building or installing |

To run the checks on your own machine: `python3 -m unittest discover -s tests` and `python3 tools/release.py check`.

## Remaining work before a stronger label

Live Grok discovery evidence (IR-24 and the runtime plan); one real remote CI run (needs the account condition resolved by the repository owner); digest-pinned CI actions (digests could not be obtained from an authorised source, so tags remain); Windows and macOS runs; a signing and provenance decision ([provenance](provenance.md)); private vulnerability reporting enabled (a repository setting, not changed here).

## Windows test status (checked 2026-12-19)

The development environment for this milestone was Linux-style. On a Windows machine with default settings, `python -m unittest discover -s tests` still fails or errors in roughly two dozen tests after `.gitattributes` forced LF checkouts. The causes seen: tests that write fixture text with the platform line ending, tests that expect `python3` in printed commands, case-insensitive file system behaviour, optional Playwright not being installed, and a recorded fixture hash that does not match on Windows. Tests that need symbolic links now skip when the platform will not create them. These are test portability gaps, not known defects in the shipped skills. CI therefore runs Linux only until they are fixed. The skillcost tests (`tests/test_skillcost.py`) pass on Windows.
