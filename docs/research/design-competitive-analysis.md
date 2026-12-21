# Design skills: competitive analysis (M03)

Inspected 2026-12-15/16 from local clones kept outside the source tree. The clones were read
and none of their code was run. Counts below were measured on these commits; no third-party
text or code was copied into TitanSkills. See `docs/research/licensing.md`.

| Project | Commit (date) | Licence |
|---|---|---|
| pbakaus/impeccable | `637e3ad` (2026-12-15) | Apache-2.0 with NOTICE |
| nextlevelbuilder/ui-ux-pro-max-skill | `4c3e245` (2026-12-16) | MIT |
| anthropics/skills, `frontend-design` | `c82f95b` (2026-12-04) | Apache-2.0 (skill's own LICENSE.txt) |
| vercel-labs/agent-skills, `web-design-guidelines` | `18e8440` (2026-12-11) | MIT (README) |
| obra/superpowers | `522986d` (2026-12-11) | MIT |

None of these projects publishes a controlled comparison against a stock agent. Nothing
below is evidence that any of them, or Titan Design, improves output.

## impeccable

- **Shape:** a router `SKILL.md` of about 1,050 words. It dispatches to 45 reference
  command files of about 53k words in the `.claude` copy, plus copies for other hosts.
  It also has a Rust crate with a live detector and a large TypeScript/Bun toolchain,
  a browser extension and a VS Code extension.
- **Strengths:**
  - deep critique material: `critique-rubric.md` (about 3k words) built on
    usability heuristics, cognitive load and personas;
  - an audit flow with P0–P3 severities;
  - a machine-readable anti-pattern list (63 entries, with id, name, category and description) used by a detector;
  - many specialised commands (polish, animate, typeset and others);
  - mature multi-host packaging.
- **Weaknesses for our goals:**
  - The audit produces a "health score" out of 20 with rating bands, a numeric
    quality figure with no external calibration.
  - Anti-pattern entries are prohibitions; none records when the pattern is
    appropriate.
  - The full command set is large if an agent loads several references.
  - The toolchain is heavy and multi-runtime.
- **Remains stronger than Titan Design:** breadth of commands, depth of critique
  heuristics, a live in-browser detector, packaging for many hosts, and real-world use.

## ui-ux-pro-max-skill

- **Shape:**
  - a main `SKILL.md` of about 2,540 words, plus six sub-skills;
  - CSV knowledge bases of about 3.2 MB: 194 `ui-reasoning` rows, 194 products,
    194 colour rows, 89 styles, 74 typography pairings and many stack files;
  - a BM25 search script and design-system generation.
- **Strengths:** a large searchable catalogue, quick lookups by product type, and
  stack-specific guidance.
- **Weaknesses for our goals:**
  - Catalogue breadth invites template-like results.
  - The typography data points at Google Fonts URLs, a runtime network dependency
    if followed.
  - The entry point is over the 2,000-word budget TitanSkills uses.
  - Retrieval is lexical, so quality depends on query wording.
- **Remains stronger:** catalogue size and stack coverage.

## anthropics/skills: frontend-design

- **Shape:** a single `SKILL.md` of about 1,500 words of prose: ground the design in
  the subject, commit to a direction, show restraint, critique before finishing.
- **Strengths:** short, opinionated and pushes away from generic output.
- **Weaknesses:**
  - no tools, data, severity model or verification;
  - nothing a reviewer can check deterministically.

## vercel-labs: web-design-guidelines

- **Shape:**
  - a 257-word `SKILL.md` that reviews files against a bundled rules file of about
    1,050 words, pinned to an upstream commit with a SHA-256;
  - it says not to fetch rules from the network at review time;
  - updating the snapshot is a documented manual step.
- **Strengths:** a compact, auditable review checklist with supply-chain pinning.
- **Weaknesses:** it covers review only, with no art direction, build guidance or rendered checks.

## obra/superpowers

A process skill library (planning, TDD, debugging, reviews) with no design content.
It is relevant only as a model for workflow discipline, which Titan Core already covers.

## What Titan Design does differently

Each difference is a design choice. None is a measured advantage.

1. **Selective loading by mode and facet.**
   - A JSON index replaces search; `design.py refs` prints the exact files and size.
   - For example, a component fix on ECO loads two references (about 1,170 words), while
     a new surface on APEX with three facets loads about 5,900 words.
   - Tests pin the index to the `SKILL.md` tables.
2. **Contextual knowledge.**
   - Every anti-pattern has `appropriate_when`, `detect` and `alternatives`.
   - Every archetype lists `failure_modes` and `unsuitable_for`.
3. **Evidence-typed critique.**
   - Issues carry `evidence_type` (rendered, measured, source, artifact or judgment).
   - Blocking issues cannot rest on judgment alone.
   - Measured defects cannot be filed as preferences.
   - `design.py issues` enforces this.
4. **No attractiveness score.** The rubric separates objective checks from subjective
   dimensions for blinded human review.
5. **Small, local, optional tooling.**
   - Contrast and data tools use the Python standard library.
   - The rendered probe is optional, loads only local pages and aborts external requests.
6. **Core integration.**
   - Core's router decides whether design loads at all; non-UI tasks never load it.
   - Core's verification statuses keep missing rendered checks visible as `unsupported`.

## What we deliberately did not adopt

- numeric health scores;
- large catalogues of named styles;
- runtime font or rule fetching;
- per-host duplicated copies of the skill;
- a browser extension.

## Open questions for the benchmark milestone

- Does contextual anti-pattern data reduce generic output compared with prohibitions?
- Does evidence typing reduce false "verified" claims in live runs?
- What is the cost of the mode/facet step on small tasks? The
  estimated ECO upfront load is in `docs/design-reference-index.md`.

## Originality check (2026-12-16)

A shingle comparison checked every 8-word sequence in `skills/titan-design/`
(Markdown and JSON, 12,228 sequences) against the studied design projects:
- impeccable's `.claude` skill;
- ui-ux-pro-max `src/` and `.claude/`;
- frontend-design;
- web-design-guidelines.

Result: **10 overlapping sequences, all from one CSS idiom** in
`references/interaction.md`, the common reduced-motion reset
(`animation-duration: 0.01ms !important; animation-iteration-count: 1 !important; …`).
This is a widely used functional snippet, not expressive text, and it was kept. No other
overlap was found. The script ran outside the source tree and is not shipped.
