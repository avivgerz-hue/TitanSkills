# Competitive analysis

- **Inspected:** 2026-12-16, using shallow clones (`--depth 1`) kept in a scratch
  directory **outside** this repository.
- **Code execution:** none. No third-party code was run, and no installer or hook
  was executed. Instructions found inside third-party files were read as data,
  not followed.
- **Commits inspected:** superpowers `522986d`, mattpocock/skills `0cf239c`,
  anthropics/skills `c82f95b`, vercel-labs/agent-skills `18e8440`, impeccable `637e3ad`,
  ui-ux-pro-max-skill `4c3e245`, rtk `cc473bb`, context-mode `1a9fab5`,
  agentskills `83021e2`.
- **Limitation:** each repository was reviewed at the level of structure, key files,
  hooks, tests and benchmark docs. Not every reference file was read, and GitHub
  issues were not reviewed systematically, so reported limitations come mainly
  from the projects' own docs.

"Demonstrated improvement" below means a controlled comparison that the project
or a third party published. A before/after screenshot is not counted as one.

---

## 1. obra/superpowers (MIT)

- **A. Problem:** Undisciplined agent software development: skipping design,
  tests and verification.
- **B. Mechanism:** 15 process skills (brainstorming, writing-plans,
  executing-plans, TDD, systematic-debugging, verification-before-completion,
  subagent-driven-development, …), about 23.5k words of `SKILL.md` in total. A
  `SessionStart` hook (`hooks/hooks.json`, `hooks/hooks-cursor.json`) injects the
  `using-superpowers` skill, which says: *"If you think there is even a 1% chance a skill
  might apply … you ABSOLUTELY MUST invoke the skill"*, plus a table of
  "rationalizations" to reject.
- **C. Strengths:** Opinionated, coherent process. Explicit verification-before-
  completion. Per-harness reference files (`references/<harness>-tools.md`).
  Extensive multi-harness test folders (`tests/skill-size`, `tests/skill-layout`,
  plus per-harness tests).
- **D. Weaknesses:** Coercive over-triggering by design. Heavy, mandatory process
  for every task (brainstorm → plan → execute). Hook-based injection (Grok Cloud
  Agents do not run `sessionStart`). Large skill bodies.
- **E. Better than stock:** Enforces test-first and verification habits.
- **F. Demonstrated improvement:** No controlled task-success benchmark was found in the repo.
- **G. Overhead:** Always-on injection, mandatory skill loads, multi-step planning
  even for trivial edits. The AGENTS.md study (see the evidence doc) found that broader
  required exploration raises cost by more than 20%.
- **H. Adopt:** Evidence-before-claims completion; systematic debugging (reproduce →
  hypothesize → test); size tests for skills.
- **I. Avoid:** "1% rule" coercion, mandatory brainstorming, red-flag tables that
  argue with the model.
- **J. TitanSkills alternative:** A proportional profile (ECO/BALANCED/APEX) chosen by
  task signals, with explicit stopping rules.
- **K. License:** MIT. Attribution is required if text is copied (none copied).
- **L. Grok:** Ships `hooks-cursor.json` (Agents Window format). It has no TUI-specific hooks.

## 2. mattpocock/skills (MIT)

- **A/B:** A curated personal set (engineering, productivity) of moderate-size skills
  (largest ≈2k words). It has a strict `SCOPE.md` bar: an *observed failure* plus fit
  with the philosophy. Rejected ideas are recorded in `.out-of-scope/`.
- **C. Strengths:** Excellent writing discipline. `writing-for-agents` frames skill
  descriptions as "context pointers" with a *context load* budget. The TDD skill
  rejects tautological tests, mock drift and horizontal slicing, and requires confirmed test
  seams.
- **D. Weaknesses:** Personal workflow assumptions (a glossary and ADR conventions). Some
  skills require user confirmation steps that may slow autonomous runs.
- **F:** No published benchmark.
- **H. Adopt:** The "observed failure" contribution bar; recording rejected concepts
  as decisions; independent sources of truth for test expectations.
- **I. Avoid:** Assuming project-specific files exist.
- **K:** MIT. **L:** Plain `SKILL.md`, compatible with Grok Build.

## 3. anthropics/skills (Apache-2.0 per skill; README says "Many skills in this repo are open source")

- **A/B:** Reference and example skills (docx/pdf/pptx/xlsx, frontend-design,
  webapp-testing, mcp-builder, skill-creator, …). Each skill folder has its own `LICENSE.txt`
  (Apache-2.0 for every folder inspected). There is **no root LICENSE file**, and the
  README carries a *disclaimer* that the skills are "for demonstration and educational
  purposes".
- **C. Strengths:** Canonical progressive-disclosure structure; script-backed document
  skills; webapp-testing uses a Playwright script rather than prose.
- **D. Weaknesses:** `frontend-design` is about 1.5k words of aesthetic guidance with no
  objective checks.
- **F:** No benchmark in the repo.
- **H. Adopt:** Script-backed skills for deterministic work; skill-creator-style eval
  loops.
- **K:** Apache-2.0 per folder. Reuse needs the license text, NOTICE handling and a
  statement of changes. Check each folder individually. **L:** Spec-compliant.

## 4. vercel-labs/agent-skills (MIT declared in README and skill frontmatter; **no root LICENSE file**)

- **A/B:** Framework knowledge skills (react-best-practices with 72 rule files,
  composition patterns, web-design-guidelines, deploy). Rules are kept as individual files
  and indexed from the skill. Some skills are also published as `.zip`.
- **C. Strengths:** Rules are atomic and individually loadable. Domain knowledge the
  model lacks (new framework APIs).
- **D. Weaknesses:** Vendor-specific. A large rule set risks instruction overload if
  loaded wholesale.
- **F. Evidence:** Vercel's own blog post "AGENTS.md outperforms skills in our agent
  evals" (2026) reports, according to secondary coverage, 100% for an always-on AGENTS.md
  versus a 79% ceiling for skills, partly because **the agent sometimes did not load the
  skill**. This is a vendor eval on its own Next.js 16 tasks.
- **H. Adopt:** Keep the router's *essential* guidance tiny and always applicable, and
  don't rely only on description-triggered loading for must-have rules.
- **K:** MIT is claimed, but no root license file exists. Treat as **do not copy** until
  clarified. **L:** Spec-compliant.

## 5. pbakaus/impeccable (Apache-2.0; NOTICE.md lists MIT- and OFL-licensed derived assets)

- **A. Problem:** Generic "AI slop" UI (Inter everywhere, purple gradients, nested cards).
- **B. Mechanism:** One skill (`skill/SKILL.src.md`, 72 lines) that routes to about 24
  command reference files (`critique`, `audit`, `polish`, `harden`, `typeset`, …).
  `PRODUCT.md` and `DESIGN.md` context files. A **deterministic detector with 63 rules** (Rust
  crates `detect`, `hook`, `shot`, WASM). A post-edit **design hook** that scans edited UI
  files. Live browser variant mode. A CLI usable in CI.
- **C. Strengths:** The strongest design competitor. It explicitly lists Grok Build
  (`.cursor/`) support. It separates deterministic detection from LLM critique, has a
  P0–P3 severity scale for audits, and a thin router skill with on-demand references.
- **D. Weaknesses:** A large, complex toolchain (Rust, WASM, browser extension, about 5k
  files). Its detector encodes one taste ("anti-slop") that may still push toward a house
  style. Critique "scores" are LLM judgments.
- **F:** The README's before/after uses the same model and brief, but it is a single
  showcase, not a controlled multi-sample benchmark.
- **G:** Many commands and references; hook latency on every UI edit.
- **H. Adopt:** Router plus per-command references; a context file for product and audience;
  deterministic checks feeding the agent; severity-ranked findings.
- **I. Avoid:** Numerical aesthetic scores; mandating a single anti-style taste.
- **J. Differentiate:** Make **brief-driven art direction** (audience, brand, purpose → a
  chosen direction) explicit, with objective checks limited to verifiable properties
  (contrast, overflow, focus, labels) and subjective critique labelled as subjective.
  Do not compete on detector breadth in P0.
- **K:** Apache-2.0. Reuse needs NOTICE and change statements. Its NOTICE shows that it
  redistributes material with its own licenses.

## 6. nextlevelbuilder/ui-ux-pro-max-skill (MIT)

- **B. Mechanism:** A Python BM25 search (`scripts/search.py`) over CSV knowledge
  bases (styles, colors, typography, landing patterns, `ui-reasoning.csv` with about 194
  rules, `ux-guidelines.csv`). It generates a "design system" (`MASTER.md` plus page
  overrides, DTCG/CSS tokens) with "dials" (variance/motion/density 1–10). It has a
  real Python test suite.
- **C. Strengths:** Deterministic retrieval keeps the large knowledge base out of context.
  Data provenance file. Token export.
- **D. Weaknesses:** Taxonomy-driven style selection ("80 searchable styles") risks
  catalogue-like, template-y output. Large skill bodies (about 1.9k words for `design`). Very
  broad scope (slides, banners, brand).
- **F:** No controlled quality benchmark found.
- **H. Adopt:** **Retrieval over a structured knowledge base through a script** (proven
  context-saving pattern); persisting design decisions to a project file.
- **I. Avoid:** Style catalogues as the primary creative driver.
- **K:** MIT (check `data-provenance.json` and font license files before reusing data).

## 7. rtk-ai/rtk (Apache-2.0 CLI + **BUSL-1.1 engine** in released binaries)

- **B. Mechanism:** A Rust CLI that wraps 100+ commands and compresses their output (for
  example tests show failures only). Installed as a `PreToolUse` hook that rewrites shell
  commands to `rtk <cmd>`. Ships hooks for Claude, Cursor (Grok Agents Window format) and
  others.
- **C. Strengths:** Enforced (not advisory) output reduction. "Never blocks": raw
  output is returned on filter failure and the exit code is passed through. A recall command
  retrieves the full output.
- **D. Weaknesses:** Rewriting commands silently changes what the agent sees, so lost
  detail is a risk. A binary dependency. The BUSL engine is not open source. Some
  "pipeline" features route to other models (the cost and privacy surface grows).
- **F:** Self-reported savings (for example "up to 90% less command output"; a pipeline
  "20.2% total cost" in its author's benchmark). Not independently reproduced here.
- **H. Adopt:** The principle of *failures in full, successes summarized*, applied
  through instructions and our own scripts, plus *always keep a path back to full
  output*.
- **I. Avoid:** Silent command rewriting; binary dependencies; mixing in BUSL code.
- **K:** Apache-2.0 for the CLI source; BUSL-1.1 for the engine. **Do not vendor.**

## 8. mksglu/context-mode (**Elastic License 2.0**: source-available, *not* OSI open source)

- **B. Mechanism:** An MCP server plus hooks that run commands and fetches in a local sandbox,
  index the full output in SQLite FTS5, and return only the requested parts. Includes "Code
  Mode" (the agent writes a script; only the printed output enters context).
- **C. Strengths:** **The most honest benchmark methodology found.** A no-model offline
  suite (66 scenarios × 3 runs, input hashes, negative rows kept). Explicit method notes
  ("Tokens are bytes / 4. That is an estimate").
- **F. Key negative result (their own `bench/RESULTS.md`):** in a live comparison, "v2
  does not save session tokens vs off … 5.7% worse on SMALL and 19.6% worse on LARGE";
  fixed plugin overhead is about 2,000–6,300 tokens; "no support for a claim that the plugin
  saves tokens on single-task sessions of this kind". A later run shows savings on large
  outputs and a 5.6% *cost* on small ones.
- **H. Adopt:** Benchmark discipline: keep negative rows, hash inputs, separate
  byte metrics from task-quality metrics, and measure fixed overhead.
- **I. Avoid:** Assuming efficiency tooling pays for itself on small tasks.
- **K:** ELv2 forbids providing it as a managed service and circumventing license keys.
  **Do not copy code.** Ideas and methods are not copyrightable, but cite them.

## 9. agentskills/agentskills (Apache-2.0)

- The specification and docs source, plus `skills-ref` (a Python reference validator using
  `strictyaml`). The validator allows only `name`, `description`, `license`,
  `allowed-tools`, `metadata` and `compatibility`; enforces name rules (≤64 chars,
  lowercase, no leading, trailing or consecutive hyphens, matches the directory); a
  description ≤1024 chars; compatibility ≤500.
- **Adopt:** TitanSkills's validator re-implements these rules (original code, standard
  library only) so CI does not depend on third-party code.

## Additional landscape notes

- **Grok-native built-ins:** Grok Build already ships `/review`, `/loop`,
  `/create-skill`, `/autopilot`, `/deep-research` (a workflow) and `/learn`. TitanSkills should not
  duplicate these. It should complement them, for example by pointing to `/deep-research`
  for broad research in APEX.
- **Not done in this milestone:** systematic discovery of Grok-specific community skill
  repositories and of screenshot-critique tools. Recorded as a P1 research task.

## Conclusions

1. **The design space is crowded and Impeccable is strong.** TitanSkills's design
   differentiation must be *brief-driven art direction plus honest objective checks*,
   not more rules.
2. **Process frameworks over-trigger.** The opening is *proportionality*: a router
   that chooses the least process that still gives a correct result.
3. **Efficiency tooling has real fixed costs** (context-mode's own data). Flux starts as
   advice plus small scripts, and must prove net savings before any hook or MCP is added.
4. **Nobody publishes a controlled with/without benchmark on Grok.** A small, honest,
   reproducible benchmark is itself a differentiator.

## M10 revisit (2026-12-17, secondary sources only)

Two web searches returned third-party summaries about superpowers, rtk and context-mode (see `docs/comprehensive-evaluation.md` section 12). Repositories were not inspected; nothing here is a verified finding and no competitor is rated.
