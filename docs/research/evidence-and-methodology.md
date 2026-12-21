# Evidence and methodology

How the research findings turn into TitanSkills engineering decisions. Each entry
gives what the source supports, how strong it is, and the decision it drives.
Sources were checked on 2026-12-16 through search-result abstracts and summaries.
**Full papers were not read end to end in this milestone.** Effect sizes are
quoted only where the abstract or a primary page states them. Vendor and project
self-reports are labelled as such.

## A. Skills: when they help, when they hurt

| # | Source | Type | Finding | Strength |
|---|---|---|---|---|
| A1 | **SkillsBench**: Li et al., arXiv:2602.12670 (2026; NeurIPS 2026 poster) | Benchmark, preprint. Versions differ in task counts. | Curated skills raised the average pass rate by about 16 points over no skills. **Self-generated skills: about −1.3 points.** Effects vary widely by domain (about +4.5 pp software engineering, about +52 pp healthcare). 16 of 84 tasks had *negative* deltas. Focused skills with 2–3 modules beat comprehensive documentation. | Medium: single benchmark; the SoK survey (arXiv:2602.20867) notes it was not peer reviewed at the time |
| A2 | **Evaluating AGENTS.md**: Gloaguen et al., arXiv:2602.11988 (ICLR 2026) | Controlled study | Repository context files **did not improve, or reduced,** task success and **increased inference cost by more than 20%** through more exploration and testing. LLM-generated files hurt; developer-written files helped slightly. The authors recommend describing only minimal requirements. | Medium-high |
| A3 | **Vercel**, "AGENTS.md outperforms skills in our agent evals" (2026) | Vendor eval | Always-on docs reached 100% versus a 79% ceiling for skills on Next.js 16 API tasks (per coverage). One cause: agents **did not always load the skill**. | Low-medium: vendor, single task family |
| A4 | **context-mode** `bench/RESULTS.md` | Project self-report, including negative rows | The efficiency plugin's fixed overhead (about 2k–6.3k tokens) made small sessions 5.6–19.6% *more* expensive. Savings appeared only on large outputs. | Medium: transparent but not independent |

**Decisions:**

- **D-A1 (curation):** Every TitanSkills instruction is hand-curated and traced to an
  observed failure or a cited practice. No auto-generated skill content is
  shipped without human review and an eval.
- **D-A2 (minimal always-on text):** The router body stays small (target ≤ ~2,000 words,
  validator-enforced). TitanSkills does **not** ship a large `AGENTS.md` for user
  projects.
- **D-A3 (activation is unreliable):** The router description is written to trigger
  on broad build, design and debug work. Domain modules are loaded **by the router
  through relative file reads** (`references/`), not only by description matching.
  Benchmark runs record whether the skill actually loaded.
- **D-A4 (overhead is real):** Profiles have explicit budgets. ECO must cost
  close to stock on trivial tasks. This is measured, not assumed (see the
  benchmark methodology).

## B. Instruction load and context length

| # | Source | Finding | Strength |
|---|---|---|---|
| B1 | **IFScale**: Jaroslawicz et al., arXiv:2507.11538 (NeurIPS 2025) | Instruction-following accuracy falls as the instruction count rises. The best frontier models reach about 68% at 500 simultaneous instructions. There is a bias toward earlier instructions. | Medium-high (synthetic keyword task) |
| B2 | **Context Rot**: Hong, Troynikov, Huber, Chroma technical report (2025-07-14), 18 models | Performance becomes less reliable as input length grows, especially with semantically similar distractors. The authors acknowledge the confound between task complexity and length. | Medium |
| B3 | **Lost in the Middle**: Liu et al., arXiv:2307.03172 (TACL 2024) | Information in the middle of long contexts is used less reliably than information at the start or end. | High (well replicated) |

**Decisions:** few, prioritized rules; critical rules first; reference files loaded
only when needed (progressive disclosure); concise tool output; no wholesale loading
of rule catalogues.

## C. Self-correction and verification

| # | Source | Finding | Strength |
|---|---|---|---|
| C1 | **Kamoi et al.**, "When Can LLMs Actually Correct Their Own Mistakes?", TACL 2024, arXiv:2406.01297 | No reliable evidence of intrinsic self-correction with prompting on general tasks. Self-correction **works when reliable external feedback exists** (tests, tools, execution). | High (critical survey) |
| C2 | **Huang et al.**, "Large Language Models Cannot Self-Correct Reasoning Yet", arXiv:2310.01798 (ICLR 2024) | Intrinsic self-correction can *degrade* reasoning performance. | High |
| C3 | **Design2Code**: Si et al., arXiv:2403.03163 | On screenshot-to-code, few models could usefully self-revise by comparing their own render to the target. Text-augmented prompting helped more. | Medium |
| C4 | Self-Refine (arXiv:2303.17651), Reflexion (arXiv:2303.11366) | Iterative refinement can help, mostly where feedback signals are informative (Reflexion uses environment and test feedback). | Medium |

**Decisions (Titan Verify core rule):** *Refinement requires new external
evidence.* A refinement round runs only when a test, linter, build, screenshot
check or explicit requirement exposes a specific defect. "Review it again"
without new evidence is forbidden. Each profile caps refinement rounds (ECO 0–1,
BALANCED ≤2, APEX ≤3). Visual critique of screenshots counts as *subjective* evidence
and cannot override objective failures.

## D. Coding agents and deterministic tooling

| # | Source | Finding | Strength |
|---|---|---|---|
| D1 | **SWE-bench**: Jimenez et al., arXiv:2310.06770 | Real-repository issue resolution is the standard benchmark style: tests decide success. | High |
| D2 | **Agentless**: Xia et al., arXiv:2407.01489 | A simple localize → repair → validate pipeline was competitive with complex agents at lower cost. | Medium-high |

**Decisions:** prefer simple localize/fix/validate workflows over elaborate
multi-agent orchestration; use deterministic scripts for checkable properties; no
mandatory subagents. Grok Build's own benchmark guidance (`/build/agents-window/evals.md`)
is used as the harness basis.

## E. Claims explicitly **not** used as evidence

- Star counts, download counts, "used by engineers at X" badges.
- Single before/after showcase images (for example in the Impeccable README).
- Self-reported savings percentages (RTK "up to 90%", context-mode "99.4%") as
  evidence of *task-level* benefit. They measure bytes, not outcomes.
- Any figure from secondary blogs that could not be traced to a primary source
  (for example the Vercel "74/100" figure that some recaps cite).

## F. Gaps to investigate later (P1 research)

- Evidence on adaptive "effort routing" for agents (whether classifying task complexity
  improves cost and quality trade-offs).
- Screenshot-based design critique with external rubrics (not self-critique).
- Agent memory: evidence on summarized project memory versus re-reading the repository.
- Full reads of A1, A2 and C1 to extract per-domain effect tables.
