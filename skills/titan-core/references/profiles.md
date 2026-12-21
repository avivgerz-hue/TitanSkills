# Execution profiles: detail

Read this when the profile choice is unclear or a task is drifting. The profiles
are *behavioural policies for the agent*. They do not change the model or its
reasoning settings.

## Choosing a profile

The quick rule is in `references/routing.md`, section 4: complexity sets the
starting level, then risk, uncertainty, quality bar and budget adjust it. When
that is unclear, score the task on four questions. Each "yes" pushes it up one
level.

1. Does the change span several files or components, or does it need a new
   structure?
2. Is the right approach non-obvious: an unknown cause, an unfamiliar API,
   competing designs?
3. Is it costly if wrong: production, data, security, money, public or
   brand-facing output, many users?
4. Did the user ask for high polish or a production-ready result, or for "quick"
   or "just"? The second lowers the level.

None → **ECO**. One or two → **BALANCED**. Three or more, or any irreversible
high-risk step → **APEX**.

## Context per profile

- **ECO:** only what the change touches.
- **BALANCED:** search, then the relevant files.
- **APEX:** map the affected area; official docs for uncertain APIs. Read deep
  references when their decision arrives, not all at the start.

| Example request | Profile | Why |
|---|---|---|
| "Rename this prop and update its callers" | ECO | Mechanical; the type checker verifies it |
| "Fix the typo in the footer" | ECO | Single edit; visual spot-check |
| "Add CSV export to the reports page" | BALANCED | Multi-file; needs tests |
| "Login sometimes fails on Safari" | BALANCED → APEX if the cause stays unclear | Debugging; escalate on evidence |
| "Design a landing page for our luxury watch brand" | APEX | High-polish, brand-facing, needs art direction |
| "Migrate auth to a new provider" | APEX | Security-sensitive and hard to reverse |

## What each profile includes

### ECO

- Go straight to the change. No written plan.
- Read only the files you edit, plus whatever a search shows is directly
  affected.
- Run the single most relevant check (for example the affected test file, a type
  check, or one render).
- No quality refinement pass. A failing check is still fixed, under the
  recovery policy.
- Report in three to five lines.

### BALANCED

- A short ordered plan when there are several steps. Skip it if the steps are
  obvious.
- Search first. Read the affected modules and their tests.
- Run the project's relevant tests, build or lint. For UI, render at about 375px
  and 1280px if a browser tool is available.
- One focused refinement pass, on the weakest dimension that has evidence.
- A full completion report.

### APEX

- A written plan with explicit acceptance criteria before editing. For UI,
  include the art direction statement.
- Confirm uncertain APIs against official documentation, citing the source.
- For UI: objective checks (contrast, overflow, keyboard focus, labels,
  responsive breakpoints) plus one subjective review against the stated
  direction.
- Up to two planned refinement passes. A third only for a concrete blocking
  issue found by a check.
- Subagents only for independent parallel work (for example researching two
  unrelated APIs). Never for debating with yourself.
- A full completion report with residual risks.

## Stop conditions (all profiles)

Stop and report when any of these is true:

1. Every "done means" check passes.
2. The refinement budget is spent, or the recovery limit is reached on a
   failure (`references/recovery.md`). Report the remaining failures exactly.
3. You are blocked by permissions, missing credentials, an unavailable tool or
   a decision only the user can make.
4. Two consecutive attempts made no measurable progress on the same failure.
   Change approach once, and if that also fails, report.
5. Exploration is not converging: you keep reading without forming a concrete
   next step. Summarize what you know, then either act on the best hypothesis or
   ask.

## Anti-patterns these profiles prevent

- A multi-page plan for a one-line fix.
- Re-reading the whole repository at every step.
- "Reviewing" your own output repeatedly with no new test or tool result.
- Endless polish loops on subjective taste.
- Spawning subagents or extra tool calls to look thorough.
- Calling work done when no check was run.
