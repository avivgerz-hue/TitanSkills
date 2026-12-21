# Usage examples

Original examples of what to ask and what TitanSkills's guidance asks the agent to do. Each lists the check that would tell you whether it worked. Suggested profile is advice, not a setting.

Every example assumes the skills are installed ([getting started](getting-started.md)). Say the prompt in your Grok Build session.

## Design (Titan Design)

| Goal | Example prompt | Profile | Expected workflow | Verify |
|---|---|---|---|---|
| A distinctive landing page | "Design a landing page for a small ceramics studio. Warm, tactile, no stock-startup look." | APEX | Art-direction brief with a visual thesis and archetype, type and colour decisions, then build and inspect | Contrast with `contrast.py`; the layout probe at 390 and 1280 px if Node and Playwright exist |
| Improve an existing interface | "The settings page feels cramped and confusing. Improve it without changing the brand." | BALANCED | Critique with evidence types, bounded refinement of the findings | Re-check the specific defects; no new overflow |
| Critique a dashboard | "Critique this dashboard screenshot; don't redesign it." | ECO or BALANCED | Evidence-typed critique that separates measurable defects from taste | Each finding cites what was seen |
| Redesign but keep the brand | "Redesign the checkout. Keep our colours, type and tone." | BALANCED | Brand preserved as a constraint, density and states reviewed | Tokens unchanged (`design.py` token scan); interaction checks you write |

Limits: TitanSkills cannot tell that a button is dead unless you write an expectation for the interaction probe.

## Engineering (Titan Engineering, Titan Verify)

| Goal | Example prompt | Profile | Expected workflow | Verify |
|---|---|---|---|---|
| Root-cause a defect | "Totals are wrong when a discount and tax both apply. Find the cause and fix it." | BALANCED | Reproduce, hypothesise, one change at a time, classify the outcome | A failing test that now passes; the rest still passes |
| Complete a feature | "Add CSV export to the reports page, with tests." | BALANCED | Acceptance contract first, implement, test | Each criterion has evidence of the right kind |
| Refactor safely | "Split `orders.py` without changing behaviour." | BALANCED | Characterisation tests before moving code | Same tests, same results before and after |
| Understand a repository | "Map this repo and tell me what would break if I change `auth.py`." | ECO | Bounded, read-only map and change impact | `repo_map.py ROOT --impact PATH` output (a heuristic) |

## Research (Titan Research)

| Goal | Example prompt | Profile | Expected workflow | Verify |
|---|---|---|---|---|
| Verify version-specific facts | "Does library X 3.2 support Y? Cite the docs for that version." | ECO | Source hierarchy, version pinned, confidence stated | Each claim links a source and a version |
| Compare approaches | "Compare two documented ways to do background jobs in framework Z." | BALANCED | Only documented behaviour, uncertainty marked | Sources dated; opinions labelled |

## Workflow (Titan Workflow, Titan Memory)

| Goal | Example prompt | Profile | Expected workflow | Verify |
|---|---|---|---|---|
| Organise a report | "Turn these notes into a two-page report with a summary." | BALANCED | Lifecycle for documents; approval before any consequential step | You review the draft |
| Validate structured data | "Profile this CSV and tell me what is wrong with it." | ECO | `workflow.py profile-csv data.csv --key id` (read-only) | Counts match what you see |
| Project handoff | "Write a handoff so I can continue tomorrow." | ECO | Handoff record with sources and freshness | `memory.py validate` on the file |

## Product (Titan Product)

| Goal | Example prompt | Profile | Expected workflow | Verify |
|---|---|---|---|---|
| A complete user journey | "Define the journey from signup to first report for a small-team tool." | BALANCED | Compact brief; essential / important / optional / out of scope | Every journey step has an outcome |
| Missing acceptance criteria | "Here is my spec; what acceptance criteria are missing?" | ECO | Given/When/Then gaps, no silent weakening | You agree each criterion is checkable |

## Local deterministic demonstrations

These use no model. They show what the tools do, not how Grok behaves.

```bash
echo '{"category":"new-app","complexity":"substantial"}' | python3 tools/route.py -
```

Prints the profile, capabilities, files to load and the rationale for a substantial new application.

```bash
python3 tools/context_audit.py
```

Context cost per level, as estimates.

```bash
python3 skills/titan-design/scripts/design.py check-data
```

Validates the design data and index.

```bash
python3 tools/titan_eval.py list
```

Lists the 23 benchmark tasks.
