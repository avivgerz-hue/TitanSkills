# Architecture decision records

Format: context → decision → alternatives → trade-offs → status. Evidence IDs (A1,
B1, …) refer to [`research/evidence-and-methodology.md`](research/evidence-and-methodology.md).

## ADR-001: Agent Skills format with spec-only frontmatter

- **Context:** Both Grok Build surfaces read `SKILL.md` folders but differ on extension
  fields. The reference validator rejects non-spec fields.
- **Decision:** Shipped skills use only `name`, `description`, `license`,
  `compatibility` and `metadata` (string values). Enforced by `tests/` in strict mode.
- **Alternatives:** Use `paths`, `when-to-use` and `disable-model-invocation` for finer
  Grok control.
- **Trade-offs:** We lose surface-specific scoping and gain one artifact that
  validates everywhere. Extensions can be added per surface by a future installer.
- **Status:** Accepted.

## ADR-002: One canonical source, per-surface installation

- **Context:** Discovery directories differ (`.grok/skills`, `.agents/skills`,
  `.cursor/skills`). `~/.agents/skills` is the only documented common user directory and
  is not synced to Cloud Agents.
- **Decision:** Keep the source in `skills/`. Install by copying or linking into the
  surface's directory. A future installer must list and confirm every path it writes and
  support uninstall.
- **Alternatives:** Commit the skill under `.cursor/skills` in this repository; ship a Grok
  Build plugin (`.cursor-plugin/plugin.json`).
- **Trade-offs:** The plugin format is documented for the Agents Window but the TUI manifest
  isn't, so it is deferred until runtime verification.
- **Status:** Accepted. Plugin packaging is P2.

## ADR-003: No hard dependency on hooks

- **Context:** Hook formats differ (PascalCase `.grok/hooks/*.json` against camelCase
  `.cursor/hooks.json`). Cloud Agents skip `sessionStart`. TUI project hooks need explicit
  trust. Always-on injection raises cost (A2) and over-triggers.
- **Decision:** Core value must come from the skill alone. Hooks may later offer
  opt-in deterministic checks (for example post-edit UI checks), shipped separately per
  surface.
- **Status:** Accepted.

## ADR-004: Consolidate nine proposed modules into one router skill with on-demand packs

- **Context:** A1 (focused skills with 2–3 modules beat comprehensive docs), A3 (skills
  are sometimes not loaded), and each extra skill adds an always-loaded description.
- **Decision:** One skill, `titan-core`. Flux and the Verify contract are merged into Core.
  Design and Engineering become reference packs that the router loads by relative path.
  Research and Product merge into a "decide" pack. Memory is a plain-file convention.
  Workflow is a Grok Bot adaptation.
- **Alternatives:** Nine independent skills (as proposed); two skills (core plus design).
- **Trade-offs:** Less granular `/titan-design` invocation. Users can say "titan-core design
  …". Re-evaluate with evals in M3; export standalone skills only if measured better.
- **Status:** Accepted, provisional on M3 evidence.

## ADR-005: Minimal repository skeleton

- **Decision:** Create directories only when they hold real content. `core/`,
  `adapters/`, `examples/` and `website/` were not created.
- **Trade-off:** The structure looks less "complete", but there is no misleading
  scaffolding.
- **Status:** Accepted.

## ADR-006: Evidence-gated refinement with round caps (superseded by ADR-010)

- **Context:** C1/C2: intrinsic self-correction is unreliable; external feedback works.
- **Decision:** A refinement round requires a new failing signal (a test, tool, render or
  explicit requirement). Caps: ECO 1, BALANCED 2, APEX 3. No identical re-checks.
- **Status:** Accepted.

## ADR-007: Profiles are behavioural policies

- **Decision:** ECO, BALANCED and APEX are described only as workflow policies. They are
  never presented as model, reasoning or provider settings.
- **Status:** Accepted.

## ADR-008: Standard-library tooling

- **Decision:** Tools are Python standard library only (unittest, no PyYAML; tested on 3.11–3.13). No
  database, server, network access or paid API.
- **Trade-off:** The frontmatter parser supports a YAML subset (documented in the tool's
  docstring) and fails loudly on anything else.
- **Status:** Accepted.

## ADR-009: Benchmark before claims

- **Decision:** README and docs make no performance claims until the paired benchmark
  (`docs/benchmark-methodology.md`) has produced results. Negative results are
  published.
- **Status:** Accepted.

## ADR-010: Separate failure recovery from budgeted refinement passes

- **Context:** M01 capped "fix rounds" at 1/2/3, which mixed two things: repairing a
  failing required check, and optional quality improvement. A cap on repairs can
  end work while a blocking failure remains; an uncapped improvement loop wastes
  usage (C1–C3).
- **Decision:** Failures of required checks follow the recovery policy in every
  profile: at most 2 attempts on the same failure, then one materially different
  approach, then report. Optional quality passes are budgeted per profile: ECO 0,
  BALANCED 1, APEX 2 (+1 only for a concrete blocking issue). Every pass needs a
  target found by a check. A pass that finds nothing ends refinement.
- **Status:** Accepted (M02). The budgets are design choices, to be tested in the M04 benchmark.

## ADR-011: The capability registry is the source of truth

- **Context:** Routing rules written only in prose drift, and can't be checked.
- **Decision:** `skills/titan-core/registry.json` defines capabilities, categories,
  conditions, checks and platforms. `tools/titan_registry.py` validates it
  (including dependency cycles). Tests require the routing tables in `SKILL.md`
  and `references/routing.md` to match it exactly. Planned capabilities are
  contracts only and are never loaded.
- **Trade-off:** The registry ships in the skill folder (about 5k estimated
  tokens) but is data for tools, not agent reading. The prose tables carry the
  same rules more compactly.
- **Status:** Accepted (M02).

## ADR-012: Semantic classification, deterministic routing from structured metadata

- **Context:** Keyword routers fail on paraphrase and are steerable by text in the
  task (prompt injection). Pure model judgment is not reproducible or testable.
- **Decision:** The agent judges task dimensions (category, complexity, risk,
  uncertainty, UI, sources, session, quality bar, budget). `tools/route.py`
  maps them deterministically to the profile, capabilities, checks and ceiling, and
  ignores free text. Using the tool is optional; the same rules exist in prose.
- **Status:** Accepted (M02).
  (it needs live evals).

## ADR-013: Explicit completion statuses and local execution records

- **Decision:** There are five statuses (`completed_verified`,
  `completed_limited_verification`, `partial`, `blocked`, `failed`). A missing
  tool makes a check `unsupported`, never passed. Optional execution records are
  local JSON without prompts, transcripts or secrets, and measurements are tool
  values with a source, or `"unavailable"`. `tools/validate_record.py` enforces
  this. No telemetry.
- **Status:** Accepted (M02).

## ADR-014: Titan Design ships as a sibling skill routed by Core

- **Context:** ADR-004 put capability detail in `skills/titan-core/references/`.
  Design needs about 11 references plus structured data and scripts. Nesting them
  under `references/design/` breaks the one-level-deep reference rule that
  `validate_skills.py --strict-spec` enforces, and it would make a design-only
  install (for example a critique on Grok Bot) carry the whole Core.
- **Decision:** Titan Design is `skills/titan-design/`, a separate skill whose
  `references/`, `data/` and `scripts/` are each one level deep. The registry entry
  for `design` gains an optional `skill` field. `tools/titan_registry.py` resolves
  its references against that folder, and `tools/route.py` emits
  `titan-design/SKILL.md` in `load`. Core's `SKILL.md` names the sibling and keeps
  short craft notes as the fallback when it is not installed.
- **Alternatives:** Nested references (fails strict validation). Merging design
  into Core's entry point (exceeds the context budget for non-UI tasks). One skill
  per design subsystem (eight entry points competing for activation).
- **Trade-off:** Users install two folders for the full experience.
- **Status:** Accepted (M03).

## ADR-015: Optional Node layout probe (exception to ADR-008)

- **Context:** Rendered checks (overflow, broken images, unnamed controls, small
  targets) need a browser engine. The only browser automation present in the
  reference environment is Node Playwright, and the Python standard library cannot render.
- **Decision:** `skills/titan-design/scripts/layout_probe.mjs` is optional. It
  loads local files or localhost only, aborts every other request and lists it,
  writes nothing, never installs anything, and exits 3 with
  `{"status": "unavailable"}` when Playwright is missing. Everything else in
  Titan Design stays standard-library Python. Without the probe, Core's
  `visual_render` check is `unsupported` and the skill falls back to source-level
  inspection, reported as such.
- **Trade-off:** It is a second runtime. Its results are candidates, not an
  accessibility audit; accessible-name detection is approximate.
- **Status:** Accepted (M03). Verified in this repository's container only (Node 22,
  preinstalled Playwright Chromium).

## ADR-016: Contextual design knowledge over prohibitions and scores

- **Decision:** Anti-patterns record when the pattern *is* appropriate and how to
  detect it; archetypes list what they are unsuitable for; critique issues must
  carry evidence and an evidence type, and blocking issues cannot rest on judgment
  alone. There is no numeric attractiveness or "design health" score; the rubric
  separates objective checks from subjective dimensions for blinded human review.
  Selective loading uses a mode-plus-facet index, not BM25 or embeddings.
- **Why:** Bans without context produce uniform output and false positives; scores
  without external raters are false precision (see Rejected concepts).
- **Status:** Accepted (M03).

## ADR-017: Qualified references; Verify becomes a sibling skill, the governor stays in Core

- **Context:** M04 adds four skills. `verify` was implemented inside Core
  (governor and completion report). Moving everything to `titan-verify` would
  remove the governor from Core's ECO path; duplicating it would create two
  governors.
- **Decision:** Registry references may be qualified as `<skill>:<path>`. The
  `verify` capability points at `titan-verify` but lists
  `titan-core:references/quality-governor.md` and
  `titan-core:references/completion-report.md`, so Core keeps check selection,
  statuses and stopping rules, and Verify supplies methods only. The validator
  checks the skill id and the relative path (no `..`, no absolute path) and that the
  file exists. The router shows Core files unprefixed and sibling files as
  `skill/path`.
- **Alternatives:** Copy the governor into titan-verify (duplication). Keep Verify
  methods in Core (Core's entry point would exceed its budget).
- **Status:** Accepted (M04).

## ADR-018: One shared artifact validator; formats documented once

- **Decision:** `skills/titan-verify/scripts/artifacts.py` validates acceptance,
  evidence, ADR, debugging, research and product-brief records. Each format is
  documented once, in its owning skill's reference, as a marked JSON example that
  tests extract and validate. The design brief stays in `design.py` and the
  completion record in `tools/validate_record.py`, which shares the result
  vocabulary.
- **Why:** One script means one result vocabulary and one privacy filter. The
  alternative, a validator per skill, would drift.
- **Trade-off:** Engineering, Research and Product depend on titan-verify being
  installed for their optional validators. Their instructions don't depend on it.
- **Status:** Accepted (M04).

## ADR-019: Repository inventory is bounded, read-only and secret-blind

- **Decision:** `repo_inventory.py` scans only under an explicit root (never `/` or
  the home directory), never follows symlinks, never opens secret-looking files,
  skips dependency and VCS directories, caps files, depth and list lengths, reads
  only small manifests as data, and executes nothing. It reports file facts and
  labels entry points as candidates.
- **Why:** An inventory is useful only if it is safe to run on any repository.
  The agent's own search tools remain the primary way to read code.
- **Status:** Accepted (M04). Tested on Linux; the symlink tests skip where
  symlinks are unavailable.

## ADR-020: Progressive Disclosure 2.0: depth from process, not from preloading

- **Decision:** Five context levels (L0 discovery, L1 Core essentials, L2 routed
  specialist files, L3 on demand, L4 tools and evidence). Each skill's
  `reference-index.json` renames a mode's `apex` list to `deep`: deep files are on
  demand at **every** profile, read when the decision they cover comes up. The
  registry's `reference_profiles` accepts `on_demand` (listed, never loaded up
  front); Core's quality governor and completion-report references use it, and
  Core `SKILL.md` carries the blocking list and report template they used to
  duplicate. A few heavy mode lists were trimmed (design `new-surface`,
  engineering `feature` and `new-app`, verify `application`).
- **Why:** The M04 APEX route loaded 26 files (~29k est. tokens) before any work.
  APEX is defined by planning, checks and refinement passes; reading every file up
  front added context without a decision to use it. Deferred files stay listed,
  so the host can still reach them.
- **Trade-off:** Deferral lowers the *initial* load, not necessarily the total read
  over a long task: the expanded estimate fell only slightly (see
  `docs/context-efficiency-report.md`).
- **Status:** Accepted (M05).

## ADR-021: Titan Flux is instructions plus read-only helpers; no hooks or interception

- **Decision:** Flux ships guidance, `scripts/compact_output.py` (reads existing
  output from a file or stdin; never runs commands) and the repository tool
  `tools/context_plan.py` (planned, estimated context per route). No command
  rewriting, hooks, MCP server, background service, database or telemetry.
- **Why:** Command interception hides information and adds a runtime dependency
  (ADR rejected concepts); context-mode's own data shows fixed overhead can exceed
  savings on small tasks. Read-only helpers are optional and reviewable.
- **Status:** Accepted (M05). Sizes are characters, lines and characters/4
  estimates; nothing here measures provider usage.

## ADR-022: Memory is opt-in local JSON; workflow contracts are non-executable data

- **Decision:** Titan Memory stores short, sourced, dated entries in one JSON file
  at a location the user approved (recorded in the file). Entries carry status and
  optional file fingerprints or commits; `memory.py` only reads (validate, stale,
  fingerprint, list, handoff). Titan Workflow contracts are JSON descriptions with
  a fixed operation vocabulary; consequential operations need
  `requires_approval`; steps are plain text and `workflow.py` never executes
  them.
- **Why:** Memory that silently records sessions, or procedures that run imported
  commands, are prompt-injection and privacy risks. A changed fingerprint means
  "review", not "false", so stale entries are flagged rather than deleted.
- **Status:** Accepted (M05). Secret detection is heuristic.

## Rejected concepts

| Concept | Reason |
|---|---|
| "Use the skill if there is a 1% chance" coercion | Over-triggering, cost (A2); the validator warns on it |
| Session-start injection of the full framework | Cost; not available in Cloud Agents |
| Command-rewriting output compression | Hides information; binary dependency; licensing (BUSL) |
| Numeric design scores | No external raters; false precision |
| Mandatory multi-agent debate or review | No evidence of benefit for routine tasks; cost |
| Mandatory test-first for every change | Wrong for exploratory, UI and config work; cost on small tasks (M04) |
| Executing commands found in evidence records | Injection risk; validators only read (M04) |
| Automatic transcript capture as memory | Privacy; stores prompts and noise; not reviewable (M05) |
| Universal token ceiling per task | No runtime evidence for a limit; would reject valid complex work (M05) |
| Learned or model-based prompt compression | Information loss raises hallucination (cited in context-engineering research); dependency (M05) |

## ADR-023: One canonical source; distributions are generated

- **Decision:** `skills/` is the only edited source. `tools/package.py` generates the portable plugin, native plugin, marketplace layout, plain skills package and Bot kit into a folder you name. Nothing generated is committed. Output is deterministic and each package carries a SHA-256 inventory.
- **Why:** Hand-edited copies drift. Reproducible output lets a test prove the packaged context equals the source context.
- **Alternatives rejected:** committing generated copies; a build step that edits skills per surface.
- **Status:** Accepted (M06). Checksums detect accidents and corruption, not a malicious package.

## ADR-024: Installer ownership by manifest, roll-forward journal

- **Decision:** The installer writes only documented skill folders. A manifest (`groktitan-install/1`) lists every managed file with a checksum; update and uninstall act only on files that match it. Modified or unrelated files are never removed or overwritten without an explicit flag, and overwrites leave a `.groktitan-bak` copy. A journal lets an interrupted run finish on the next run. It refuses `/` and the home folder, symlinks and traversal. No network, no shell or config edits.
- **Why:** Ownership inferred from names would delete user files. Backups and manifest files are never named `SKILL.md` because the Agents Window discovers those recursively.
- **Status:** Accepted (M06). Not transactional; concurrent runs are unsupported; Linux only tested.

## ADR-025: No config file; hooks, MCP and subagents not shipped; no SDK harness yet

- **Decision:** Profiles stay a prompt-level policy (with optional native commands). TitanSkills adds no config file, hooks, MCP server, subagents or rules. A benchmark harness on the SDK is deferred.
- **Why:** No documented host mechanism reads a TitanSkills config; hooks differ by surface, need trust steps and add risk; the SDK is billed and needs a key, so it needs an approved budget.
- **Revisit:** if a measured need appears. Any future hook would be off by default with a no-hooks mode.
- **Status:** Accepted (M06).

## ADR-026: Grok Bot gets text briefs, not files

- **Decision:** The Bot kit is authored briefs (JSON rendered to Markdown) to paste and save as skills, each under about 420 words and free of local-file references, plus a handoff template.
- **Why:** No `SKILL.md` import is documented and a Bot cannot read local folders.
- **Status:** Accepted (M06).

## ADR-027: Doctor evidence levels never infer live evidence

- **Decision:** Doctor computes only `STATICALLY_VALID` and `DOCUMENTATION_SUPPORTED`. `HOST_DISCOVERED` and `LIVE_VERIFIED` are shown only from an evidence file and labelled as claimed.
- **Why:** A tool that cannot see a Grok host must not report it saw one.
- **Status:** Accepted (M06).

## ADR-028: Evidence categories A–F and claims registry

- **Decision:** Every public claim is registered with an evidence category (static, deterministic, synthetic, documented, live runtime, live comparative) and a status. Live and comparative categories can only be satisfied by imported records.
- **Why:** Offline checks show structure and determinism, not model quality. Mixing them is the commonest way to overclaim.
- **Status:** Accepted (M07).

## ADR-029: Frozen, hash-locked benchmarks with development and holdout splits

- **Decision:** A catalog and lock pin each benchmark by SHA-256. Holdout benchmarks must not be used to tune skills, and skills must not name benchmark ids.
- **Why:** A benchmark that can be edited or learned from cannot show improvement. The lock detects edits only; it is not a security boundary.
- **Status:** Accepted (M07).

## ADR-030: Missing is null; no composite scores; synthetic is labelled

- **Decision:** Unmeasured values are null, percent change is undefined for a zero baseline, comparisons are refused when benchmark, fixture, prompt or model differ, and synthetic records cannot be live evidence.
- **Why:** Zero-filled or blended numbers hide what was not measured.
- **Status:** Accepted (M07).

## ADR-031: Advanced capabilities extend existing skills; one validator CLI with sibling modules

- **Decision:** M08 adds no top-level skill. New record kinds are validated by `plan_artifacts.py`, loaded by path from `artifacts.py` so the single CLI (ADR-018) still works under `python3 -I` and from installed copies. Advanced guidance lives in deep or on-demand references.
- **Why:** Nine skills already cover the capability areas; a second validator CLI would duplicate privacy, size and secret checks, and loading advanced guidance for every task would add context to simple ones.
- **Status:** Accepted (M08).

## ADR-032: Strategy suggestion is deterministic metadata mapping

- **Decision:** `route.py` maps structured fields to a strategy and phase plan. Free text is ignored; ECO gets no planning artifact. The host agent still decides.
- **Why:** Repeatable, auditable and not steerable by request text. The mapping is a judgment, not a measured optimum (IR-16).
- **Status:** Accepted (M08).

## ADR-033: Static analysis states its limits

- **Decision:** The repository map uses `ast` for Python and approximate regex for JS/TS; heuristic links are labelled as guesses and results say that absence of dependents is not proof. Design static checks mark findings objective or candidate.
- **Why:** Over-confident impact or accessibility output would be worse than none.
- **Status:** Accepted (M08).

## ADR-034: Phase footprints describe timing, not unloading

- **Decision:** The context planner keeps the all-required footprint as the comparable "initial" figure and adds a first-phase footprint and per-capability attribution. The M08 measurements are frozen in `benchmarks/context/baseline-m08.json`.
- **Why:** Hosts keep earlier text in context, so a phase view cannot honestly be reported as a saving. Keeping the old definition prevents moving the goalposts (IR-03).
- **Status:** Accepted (M09).

## ADR-035: Evidence reuse is fingerprint-based and advisory

- **Decision:** An optional `evidence-freshness` manifest records input hashes, commit and contract version; `freshness.py` classifies each result and never edits the original record. Missing fingerprints mean unknown freshness.
- **Why:** Re-running unchanged checks wastes effort, while trusting an old pass after a change is worse. A database or dependency tracker would be disproportionate.
- **Status:** Accepted (M09).

## ADR-036: One identifier rule, separate status vocabularies

- **Decision:** `artifacts.ID_RE` serves every record kind that references another; statuses stay per kind.
- **Why:** References must resolve across records; statuses describe different things and merging them would blur meaning.
- **Status:** Accepted (M09).

## ADR-037: Catalog schema 2 and scope levels

- **Decision:** Each benchmark documents a scope level (1 to 5, by task scope, not difficulty), coverage tags, inputs, security assumptions and the evidence category it would produce when run. Coverage topics map documented topics to tags.
- **Why:** Users could not tell what a benchmark covers or what running it would prove. A difficulty rating would be an unmeasured claim.
- **Status:** Accepted (M10).

## ADR-038: Negative controls as trusted fixtures

- **Decision:** Deliberately wrong fixtures live in `benchmarks/controls/`, outside any installed package. An unexpected pass means missing coverage; the check is strengthened, never relaxed. Undetectable deficiencies are recorded as blind spots.
- **Why:** A check that has never failed proves little.
- **Status:** Accepted (M10).

## ADR-039: Replay records and one process launcher

- **Decision:** Registered checks produce replay records (definition, inputs, harness digest, revision, environment, outcome digest). Only `benchmarks/harness/procs.py` starts processes, with fixed argument lists and read-only git queries.
- **Why:** Reproduction must not execute arbitrary commands read from a record, and the subprocess surface needs one reviewable place.
- **Status:** Accepted (M10).

## ADR-040: Observatory history is append-only snapshots

- **Decision:** Snapshots are JSON files, never edited; method changes are logged separately. Reports are generated, offline and script-free. No database or server.
- **Why:** Trends need stable history, and changes of method must not look like changes of result.
- **Status:** Accepted (M10).

## ADR-041: Contributor evidence tiers are not automatic beyond two

- **Decision:** An import can reach `self-reported` or `artifact-supported` only. Higher tiers need maintainer or independent review. All imports are marked contributor-reported.
- **Why:** The importer cannot verify that a run happened, so it must not imply it.
- **Status:** Accepted (M10).

## ADR-042: Evaluation modes by content, never by assertion

- **Decision:** The acceptance runner treats a work directory as trusted only if it equals the task's own fixture or reference tree; everything else is candidate code and is refused unless the user acknowledges running it, and the result is labelled `isolation: unverified`. No flag, variable or boolean is accepted as proof of isolation.
- **Why:** TitanSkills cannot verify isolation and must not imply it. Content equality is checkable; a promise is not.
- **Status:** Accepted (M11).

## ADR-043: One launcher with explicit outcomes and a reduced environment

- **Decision:** `procs.py` returns an `Outcome` (`ok`, `nonzero`, `timeout`, `missing`, `error`) with the exit status, passes only a small environment, bounds output to the tail and kills the process group on timeout (POSIX). `tools/clean_clone.py` is the only other process-starting tool, with fixed steps.
- **Why:** A timeout or missing program must never read as success, and children should not inherit tokens.
- **Status:** Accepted (M11).

## ADR-044: Installer re-verifies before it changes a file

- **Decision:** Replace, remove and uninstall re-hash the file immediately before acting, write temporaries exclusively, keep the manifest truthful after a failed uninstall and use an exclusive lock file. It remains a per-file atomic writer, not a transaction.
- **Why:** The window between preview and apply is where user edits are lost; a stricter transaction layer would be disproportionate.
- **Status:** Accepted (M11).

## ADR-045: Explicit-expectation interaction probe

- **Decision:** Functional controls are checked by a probe that runs written expectations (fill, click, expect) on local pages. No inference from handlers or source.
- **Why:** Handlers can exist without behaviour, and flagging every control would be wrong; a stated expectation is deterministic.
- **Status:** Accepted (M11); the generic blind spot remains documented.

## ADR-046: Silence is not a clean scan

- **Decision:** The importer scans every artifact within the size limit and reports anything it could not read as `NOT SCANNED`; matched values are never echoed.
- **Why:** An unscanned file reported as clean is a false assurance.
- **Status:** Accepted (M11).

## ADR-047: One canonical version, semver pre-release labels

- **Decision:** `distribution/connect.json` holds the only release version. It follows Semantic Versioning with a pre-release label (`0.12.0-preview.1`) and a `maturity` of `technical-preview`; pre-release identifiers take part in ordering. A release check fails when documents that state the version disagree.
- **Why:** The version had silently stayed at `0.6.0-draft` through eleven milestones, so installers, plugins and documents could not say what they were. A stable-sounding number would also overstate evidence that is local and Linux-only.
- **Status:** Accepted (M12). Do not move to 1.0.0 until live discovery evidence, a remote CI result and the other blockers in `docs/release-readiness.md` are resolved.

## ADR-048: Reproducible artifacts, honest manifest, no publication step

- **Decision:** `tools/release.py` builds deterministic zips, `SHA256SUMS` and `release-manifest.json` (source revision and cleanliness, sizes, checksums, "unsigned", validation scope). It verifies, rehearses reproducibility and reports gates as `pass`, `fail` or `not-run`. It never publishes, uploads, tags, signs or pushes, and has no network or process access.
- **Why:** A script that publishes removes the maintainer's decision. A checksum shows integrity relative to a trusted value, not the publisher, so the manifest says so.
- **Status:** Accepted (M12).

## ADR-049: Progressive documentation, one data source for choosing and for the website

- **Decision:** Entry points per audience link to short pages (start here, one page per surface, configuration, FAQ, troubleshooting); detail stays in architecture pages. Distribution and profile text lives once in `distribution/guide.json`; the website data is generated from canonical sources and a test fails when it is stale. Documented commands are checked against the scripts and options that exist.
- **Why:** Documentation that describes commands that do not exist, or a website that retypes numbers, drifts from the truth.
- **Status:** Accepted (M12).

## ADR-050: A generated static website with no runtime, no network and no copied figures

- **Decision:** `tools/titan_site.py` (standard library) builds a static site from canonical sources at build time: website data, registry, guide, claims, register, catalog, compatibility data, curated Markdown, and in-process runs of `route.py`, `context_plan.py`, `patterns.py` and an in-memory release build. Demos are either real in the browser (contrast, a port of `contrast.py` with parity checks on every load and in tests) or precomputed and labelled. Every page carries a CSP with `connect-src 'none'`; scripts build DOM with `textContent`; a static check rejects network APIs, external resources, unsafe links and private-looking text. The tool opens no socket (preview with the standard library's `http.server`), writes only into its own output folder and invents no domain: canonical links and a sitemap appear only when `website/site.json` names a real address.
- **Alternatives:** A JavaScript framework or static-site generator (dependencies, supply chain, a second toolchain); hand-written pages (numbers drift); live demos calling the Python tools (a server, a network surface).
- **Why:** The website's job is to show the evidence as plainly as the repository does. Generating it from the same records, with the same checks in CI and in the fresh-clone run, keeps it from saying more than the repository can support.
- **Status:** Accepted (M13). Not deployed (IR-35).
