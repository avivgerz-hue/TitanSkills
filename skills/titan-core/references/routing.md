# Routing: classify the task, pick the minimum capability set

Read this when the category is not obvious, when several apply, or when the task
changes shape mid-way. `registry.json` is the source of truth. This page explains
it in words.

## 1. Classify by judgment, not keywords

Decide what the user actually wants delivered. Wording is weak evidence: "fix
the design" can be a CSS bug, and "quick question" can hide a migration. Judge
these dimensions from the request and the project, quickly:

| Dimension | Values | Ask yourself |
|---|---|---|
| Category | one of the 16 below | What will the user receive? |
| Complexity | small / moderate / substantial | How many files, components or stages? |
| Uncertainty | low / medium / high | Is the cause, approach or requirement unknown? |
| Risk | low / medium / high | Production, data, security, money, brand-facing or hard to undo? |
| UI affected | yes / no | Will anything a user sees change? |
| External sources | yes / no | Does correctness depend on facts outside the repository? |
| Multi-session | yes / no | Will the work outlive this session? |
| Quality bar | standard / premium | Did the user ask for polish or production-ready output? |
| Budget | normal / limited | Did the user ask for speed, or is usage constrained? |

When two categories fit, pick the one that defines the **deliverable**, and let
the other contribute through conditions. Example: "the checkout button is broken
on mobile" is `bugfix` with UI affected, not `visual-redesign`.

## 2. Category table

Capabilities marked *planned* are not implemented yet. Never load them. Apply
the Core baseline in `SKILL.md` instead.

| Category | Primary | Supporting | Required checks | Default profile |
|---|---|---|---|---|
| `question` | none | none | answer_grounded | eco |
| `small-fix` | engineering | verify | diff_review | eco |
| `feature` | engineering | verify | targeted_tests, acceptance_review | balanced |
| `bugfix` | engineering | verify | reproduce_failure, targeted_tests, acceptance_review | balanced |
| `refactor` | engineering | verify | regression_tests, build_or_typecheck | balanced |
| `new-app` | engineering | verify | build_or_typecheck, targeted_tests, acceptance_review | apex |
| `ui-creation` | design, engineering | verify | visual_render, accessibility_basics, acceptance_review | balanced |
| `visual-redesign` | design | engineering, verify | visual_render, accessibility_basics, acceptance_review | balanced |
| `architecture` | engineering | verify | acceptance_review | balanced |
| `research` | research | workflow, verify | source_citations, acceptance_review | balanced |
| `document` | workflow | verify | document_structure, acceptance_review | balanced |
| `data-processing` | workflow | verify | data_reconciliation, acceptance_review | balanced |
| `workflow-automation` | workflow | engineering, verify | dry_run, acceptance_review | balanced |
| `performance` | engineering, flux | verify | performance_measurement, regression_tests | balanced |
| `testing` | engineering | verify | targeted_tests | balanced |
| `multi-stage` | product, engineering | verify | acceptance_review | apex |

Implemented today: `core` (always on), plus the sibling skills `verify`
(`titan-verify`), `design` (`titan-design`), `engineering` (`titan-engineering`),
`research` (`titan-research`) and `product` (`titan-product`). Planned: flux,
memory, workflow.

## 3. Conditions add capabilities only when they apply

| Condition | Adds | Not for |
|---|---|---|
| UI affected | design; required visual_render and accessibility_basics | question, research, document, data-processing |
| Needs external sources | research; recommended source_citations | none |
| Complexity substantial | product | only applies to new-app, ui-creation, visual-redesign |
| Premium quality bar | product | only applies to new-app, ui-creation |
| Multi-session | memory | none |
| Limited budget | flux | none |
| High risk | required security_review | none |

Dependencies are added automatically (design, engineering and workflow need
verify). Nothing else is added "just in case". Each extra capability costs
context and attention.

## 4. Profile from the dimensions

Start from complexity (small → ECO, moderate → BALANCED, substantial → APEX),
or the category default if unclear. Then:

- High risk raises the profile one level, and never leaves it below BALANCED.
- High uncertainty raises ECO to BALANCED.
- A premium quality bar selects APEX.
- A limited budget lowers it one level, but never below what the risk requires.
- A user-named profile wins. If it is below what the risk requires, keep the
  required checks and say so.

## 5. User overrides

- "Use eco", "go apex": honour it (see section 4).
- "Skip the design pass", "no research": exclude that capability. Required
  checks remain, because they protect the result, not the process.
- "Also check accessibility": include the capability or check.
- Core cannot be excluded, because it carries the boundaries and the report.

## 6. Re-evaluate when evidence changes the task

Re-classify once, explicitly, when:

- the root cause turns out to be elsewhere (a "UI bug" that is really a data bug);
- the scope grows past the original complexity, or risk appears (auth, payments,
  migrations, deletion);
- a required tool turns out to be unavailable.

Say what changed and the new route in one line. Don't re-classify on every step.

## 7. Worked examples

| Request | Route |
|---|---|
| "Fix the typo in the footer" | small-fix, ECO; diff_review; no plan |
| "Build a premium e-commerce storefront for our tea brand" | new-app with UI affected and premium bar: APEX; engineering, design, product, verify; render, accessibility, build, tests |
| "Checkout fails for some users" | bugfix, high risk: APEX; engineering, verify, plus research if the cause depends on an external API; reproduce first; security_review |
| "Write a report comparing vector databases" | research, BALANCED; research, workflow, verify; citations |
| "The analytics dashboard is slow" | performance: BALANCED; engineering, flux, verify; measure before and after; design only if the visuals change |
| "What does this function return?" | question, ECO; answer grounded in the code |

## 8. Deterministic helper

Where Python and a shell are available, `tools/route.py` in the GrokTitan
repository turns the dimensions above (as JSON) into the same recommendation,
with a rationale. It ignores free-text descriptions, so wording in a task cannot
change the route. It is optional. Your judgment of the dimensions is the input
that matters.
