# Changelog

Format: grouped by Added, Changed, Fixed, Security, Compatibility and Known limitations. Dates are given only where a git commit date exists. **No version has been published, tagged or released yet**; the sections below the first describe internal development milestones, which are not versioned releases.

## [0.12.1-preview.1] - 2026-12-21

### Added
- The core skill is renamed from `groktitan` to `titan-core` (folder, `name`, slash command `/titan-core`) so no skill carries a single host's name. Manifest and schema identifiers (`.groktitan-manifest.json`, `groktitan-install/1`) are unchanged. Historical benchmark baselines keep the old name.
- Renamed the project to TitanSkills and repositioned it for any AI agent that reads Agent Skills. New install scopes `claude-project` and `claude-user`, `--dest` for any other folder, and `docs/installation/other-agents.md`. Internal identifiers (`titan-core` core skill, manifest schemas) are unchanged.
- `tools/skillcost.py`: standalone, standard-library audit of any folder of Agent Skills. Estimated context cost per skill (characters / 4, labelled an estimate), `SKILL.md` word count against a budget, broken relative references, frontmatter problems, a ranked table, and `--json` / `--markdown` output. Local only; documented in `docs/skillcost.md` with tests in `tests/test_skillcost.py`.
- Windows PowerShell and macOS/Linux quick starts on the website and in the README; the installer prints platform-correct commands.

### Changed
- New banner and social preview; README, site and docs describe a skill pack for any AI agent.
- Context estimates fell by about 2 tokens per route (shorter compatibility text); stored context records and locks were regenerated.

## [0.12.0-preview.1] - 2026-12-19 (technical preview)

### Added
- `tools/release.py`: `plan`, `check`, `build`, `verify`, `rehearse`. Deterministic zips for all five distributions, `SHA256SUMS` and `release-manifest.json` (source revision, sizes, checksums, "unsigned", platform and validation status).
- Start-here guide, configuration reference, FAQ, usage examples, release process, release readiness, provenance and skill-authoring docs; rewritten quickstarts for each Grok surface.
- `distribution/guide.json` (one source for distribution choice and profile text) and `tools/website_data.py`, which generates `docs/website-data.json` for the website.
- Issue and pull-request templates; `CHANGELOG.md`; draft release notes.
- `tools/clean_clone.py` runs the release check and a two-build reproducibility rehearsal.
- Public website (Milestone 13, not deployed): `tools/titan_site.py build|check` generates a static site from canonical sources (home, capabilities, playground with routing, contrast and pattern labs, context lab, install centre with a command builder, evidence centre, releases, security, contribute, 52 documentation pages with local search). Brand assets in `website/src/brand/`; `docs/website.md`, `docs/website-deployment.md`, `docs/brand-guidelines.md`, `docs/launch-checklist.md`; local launch drafts in `docs/launch/` (nothing posted or submitted). `tools/clean_clone.py` and the CI workflow run `titan_site.py check`.
- Website redesign: a How to use page (one-minute path, environments, 15 example requests, profiles, local demos, removal); real installer and doctor output captured at build time and replayed as a terminal; a request-anatomy walkthrough computed by `tools/route.py`; an animated route monitor with a pausable tour, scroll reveals, count-ups and growing bars, all off under `prefers-reduced-motion` and none of it needed to read the page. The home page now computes how many routes exceed their context target instead of stating a fixed number.
- Installer: the printed apply and doctor commands use `python` and Windows quoting on Windows, `python3` elsewhere. Website: the quick start has macOS/Linux and Windows PowerShell tabs with `cd GrokTitan`, an explained project placeholder and how to start `grok` from the project; the command builder has the same choice.

### Changed
- One canonical semantic version (`distribution/connect.json`), replacing the stale `0.6.0-draft`. Pre-release identifiers now order correctly (`preview.2` is newer than `preview.1`).
- Installer previews summarise large creates per skill, explain each conflict (who owns the file, what each option does), print the exact apply command, and support `--json`.
- Titan Doctor reports impact, whether a finding blocks, and the next step; it also reports a leftover lock file and the installed versus packaged version.
- Every distribution now includes `THIRD_PARTY_NOTICES.md` next to `LICENSE`.
- `README.md` restructured for newcomers; the component table moved to `docs/components.md`.

### Fixed
- A confusing "re-run with `--apply`" hint on the `plan` command; the doctor's suggestion for modified files (it pointed at a command that would not restore them).
- `validate_record.py` now names the file when the JSON is invalid.

### Security
- Installer refuses to treat a file whose name differs only by letter case as free to create (it would collide on macOS and Windows); package validation rejects names Windows cannot create.
- All Milestone 11 protections are unchanged.
- The website has a Content Security Policy with `connect-src 'none'` on every page, no inline scripts, and a static check that rejects network APIs, external resources, unsafe links and private-looking text. The site generator opens no socket.

### Compatibility
- Python 3.11, 3.12 and 3.13.

### Known limitations
- Unsigned artifacts; no candidate-code sandbox; heuristic secret detection; filesystem race windows remain; APEX routes exceed advisory context targets (IR-03).

## Internal development milestones (not releases)

| Milestone | Commit | Summary |
|---|---|---|
| M11 Titan Shield | `223fb2b` | Security audit with fixes: installer re-verification, exclusive temporaries, lock file, truthful state after a failed uninstall; trusted versus candidate modes; one process launcher with explicit outcomes; broader secret scan that reports what it could not scan; symlink-aware benchmark lock; explicit-expectation interaction probe; `clean_clone.py` |
| M10 Titan Evidence | `2e9de88` | Benchmark catalog (23), executable local suites, negative controls, replay records, history snapshots, hardened manual import. Fixed a `.gitignore` rule that had hidden a benchmark from fresh clones, and a path-dependent measurement |
| M09 Unification | `6dee473` | Context measurement per capability and phase, evidence freshness, record consistency, reference graph, routing scenarios |
| M08 Advanced capabilities | `7dec17b` | Strategy changes, planning records, bounded repository map and impact, pattern retrieval, design static checks |
| M07 Evaluation | `d81879e` | Result records, integrity lock, synthetic scenarios, claims registry, local measurements |
| M06 Titan Connect | `d991e7c` | Five distributions, installer, doctor, Bot kit, compatibility matrix |
| M05 Flux, Memory, Workflow | `7451668` | Context planner, three skills, efficiency fixtures |
| M04 Engineering, Verify, Research, Product | `4867e75` | Four skills, engineering benchmarks |
| M03 Titan Design | `62b421c` | Design skill, tools, fixtures |
| M01 to M02 Foundation and Core | `800731f`, `1b8daa7` | Research, architecture, Titan Core, registry, router |
