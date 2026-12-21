# Technical opportunities

Original opportunities for TitanSkills, ranked by expected value per unit of
effort, given the evidence in `evidence-and-methodology.md` and the gaps found in
`competitive-analysis.md`. "Status" tells *planned* apart from *implemented*.

| # | Opportunity | Why it is credible | Differs from competitors by | Priority | Status |
|---|---|---|---|---|---|
| O1 | **Proportional router with explicit profiles** (ECO/BALANCED/APEX) and stopping conditions | A2: extra required exploration raises cost >20%. B1: instruction overload. Superpowers mandates heavy process for every task. | Picks the *least* process that still gives a correct result; caps rounds and budgets | P0 | Draft in `skills/titan-core/` |
| O2 | **Evidence-gated refinement rule** | C1/C2: intrinsic self-correction is unreliable; external feedback works | Refinement only on new test, tool or screenshot evidence; round caps | P0 | Draft in the router |
| O3 | **Honest completion report** (verified / not verified / assumptions) | Agents over-claim; verification skills exist but are not structured as reports | Fixed, short report schema; failures must be listed | P0 | Draft in `references/completion-report.md` |
| O4 | **Grok-surface-aware packaging** (TUI vs Agents Window vs Cloud vs Bot) | The docs show the formats diverge (hooks, dirs, sync) | Competitors treat "Grok Build" as one `.cursor/` target | P0 | Matrix done; installer P1 |
| O5 | **Brief-driven art direction** for Titan Design: audience, purpose and brand → an explicit direction statement before code | Avoids the "tasteful default" convergence Impeccable documents without imposing one counter-style | Direction is derived from the brief, not from a catalogue or an anti-slop taste | P0 | Not started |
| O6 | **Objective UI checks script** (contrast, horizontal overflow, missing labels, focus visibility, broken anchors) using Playwright when available | Deterministic checks are reliable external feedback (C1) | Small, standard-library-first, *no aesthetic scores*; subjective critique labelled separately | P0 | Not started |
| O7 | **Bounded-output conventions** (failures in full, passes summarized, `head`/`grep` first) as *advice* plus small scripts | Ideas from RTK and context-mode without silent rewriting or a binary dependency | Advisory and transparent; never hides errors | P0 | In the router (advice) |
| O8 | **Paired micro-benchmark** using the Grok Build SDK `TokenUsage` with negative rows kept | context-mode shows the method; nobody publishes with/without on Grok | Small (≤6 tasks × 2 arms × 3 seeds), cost-aware | P0 | Methodology done |
| O9 | **Skill validator** with spec rules, Grok compatibility warnings, size budget and safety lint | Spec rules are known; nothing checks *coercive or unsafe phrasing* | Original standard-library validator; enforces TitanSkills's own budgets | P0 | **Implemented** (`tools/validate_skills.py`) |
| O10 | Grok Bot content adaptation (a "teachable" skill text the Bot can save) | Bot skill format is undocumented; conversational save is documented | Bot-specific path, not a file installer | P1 | Not started |
| O11 | Titan Memory as a reviewable `docs/decisions` convention, not hidden state | Bot has native memory; Build has `AGENTS.md`; secrets must not persist | Local, plain Markdown, user-reviewed | P1 | Not started |
| O12 | Optional Agents Window `postToolUse` hook to run the objective UI checks | Hooks exist but differ per surface; not at Cloud session start | Strictly opt-in; P2 after O6 proves value | P2 | Not started |

## Explicitly rejected opportunities

- **Always-on session injection** (superpowers-style): conflicts with A2 and B1;
  not available at Cloud Agent session start.
- **Command-rewriting compression hooks** (RTK-style): opaque, a binary dependency, and a risk of
  hiding failures. Revisit only with measured net benefit.
- **Large design-knowledge catalogues in context:** retrieval would be needed;
  deferred until O5 and O6 show what knowledge is actually missing.
- **Numeric "design scores":** not credible without external raters.
