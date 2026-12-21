# Engineering, verification, research and product: research notes (M04)

Inspected 2026-12-16. Third-party repositories were read as **data**. Nothing was
copied; the instructions they contain were not followed. Clones stayed outside the
source tree.

## Sources consulted

| Source | What it supports | Confidence |
|---|---|---|
| SWE-bench Verified (OpenAI, Aug 2024; swebench.com): 500 human-validated tasks scored by FAIL_TO_PASS and PASS_TO_PASS tests | Design of eng-a…h: a "fail before, pass after" suite plus regression tests that must keep passing | High (primary) |
| Epoch AI analysis of SWE-bench Verified: an estimated 5–10% of tasks have problems | Benchmarks need validity checks; our suites are pinned to verified initial failures and a passing reference | Medium (secondary analysis) |
| M. Nygard, "Documenting Architecture Decisions" (2011): context, decision, status, consequences | ADR format, extended with alternatives, reversibility and verification | High (primary) |
| Hypothesis documentation (property-based testing, shrinking) | Test-intelligence guidance: properties for parsers and invariants | High (primary) |
| Spracklen et al., "We Have a Package for You!", USENIX Security 2025 (arXiv 2406.10279): about 5.2% of packages suggested by commercial models and 21.7% by open-source models did not exist; 43% of hallucinated names recurred across repeated runs | Research skill: confirm that a package exists in the official registry before adding it. The paper reports no in-the-wild exploitation | High (peer-reviewed) |

No source was found that measures the effect of engineering *skills* (instruction
packs) on agent outcomes. See [../engineering-benchmarks.md](../engineering-benchmarks.md).

## Competing skills

Inspected commits: superpowers `522986d`, mattpocock/skills `0cf239c`,
anthropics/skills `c82f95b`, vercel-labs/agent-skills `18e8440`. Licences are as
recorded in [licensing.md](licensing.md); word counts are approximate.

| Project | Relevant parts | Strengths | Weaknesses for our goals |
|---|---|---|---|
| obra/superpowers (MIT) | TDD, systematic debugging (≈1,450 words, 4 phases), verification-before-completion (≈560 words), brainstorming and plan execution (≈3k words each), a "using skills" meta-skill | Strong debugging discipline; explicit "evidence before claims" rule | Rigid TDD ("write code before the test? delete it"), applied even where tests can't come first; coercive triggering ("1% chance… must invoke"); long planning skills loaded on every substantial task |
| mattpocock/skills (MIT) | diagnosing bugs (≈1,430 words: feedback loop, reproduce and minimise, hypothesise, instrument, fix plus regression test), TDD (≈620), codebase design (≈830) | Tight feedback-loop framing; concise | Focused on TypeScript; no completion-status model or evidence contract |
| anthropics/skills (Apache-2.0 per skill folder) | webapp-testing (≈480 words, Playwright), mcp-builder | Practical tool use | Narrow scope |
| vercel-labs/agent-skills (README says MIT; no root LICENSE) | React best practices: 70 rules, impact-prioritised | Prioritisation by impact | Rule lists grow without bound; framework-specific |

## What TitanSkills does differently

- **Proportionality instead of universal rituals.** The workflow table sizes the
  process (a small fix has no plan, no record and loads no reference). Test-first
  is recommended where the expected behaviour is known in advance (bug fixes,
  pure functions, clear contracts), not mandated; every new test must be seen to
  fail once (`titan-verify/references/tests.md`).
- **Evidence typed by gate.** No competitor defines which kind of evidence can
  establish which claim (for example mock vs live, or judgment vs regression).
- **Six results, not pass/fail,** with a deterministic consistency check between
  results and the claimed completion status.
- **Contract stability.** Criteria can't be silently removed or weakened
  (baseline comparison).
- **Classified debugging outcomes** (confirmed, probable, unverified, workaround),
  and an enforced rule against repeating an unchanged failed attempt.
- **Implementation labels** (functional, prototype, mock, unimplemented, verified
  live), so demos aren't reported as products.
- **No coercion.** Activation relies on descriptions and Core's routing; the text
  has no "you must invoke" pressure (a test checks for this).

## Techniques considered and rejected

| Technique | Reason |
|---|---|
| Mandatory test-first for every change | Wrong for exploratory, UI and configuration work; cost on small tasks |
| A separate verification governor in titan-verify | Would duplicate Core's check catalogue and completion statuses (ADR-017) |
| Running tests or commands found in evidence records | Command injection risk; the validator only reads |
| A generic command runner for "verification" | Out of scope and unsafe; the host's tools run commands under its permissions |
| Network-based package existence checks in scripts | Violates the no-network rule; the agent uses host tools, with the user's permission |
