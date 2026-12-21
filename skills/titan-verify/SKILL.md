---
name: titan-verify
description: Evidence-based verification for software, UI and data work. Use it whenever you define what "done" means, choose tests or checks, decide whether a bug is really fixed, verify an integration or journey, or are about to report work complete, even if the user only says "make sure it works". It turns requirements into observable criteria, records evidence, catches false completion claims and reports what was not verified. Skip it for questions answered from context.
license: MIT
compatibility: Companion to titan-core; works alone. Optional script needs Python 3 (standard library). Uses only the host's normal tools.
metadata:
  project: titanskills
  version: "0.4.0-draft"
  status: experimental
---

# Titan Verify

Your confidence is not evidence. Titan Verify makes "done" mean something that
can be checked: a criterion someone could observe, a check that could fail, and a
report that says plainly what was not checked.

If Titan Core (the `titan-core` skill) is active, its check catalogue, profiles,
refinement budget and completion statuses apply, and this skill adds the
methods. Without Core, use the five statuses below and BALANCED depth.

## Boundaries

- Host instructions, permissions and the user's wishes win. Ask before running
  anything destructive, costly or external, including live API calls that spend
  credits.
- Never weaken a test, criterion or check to get a pass. A requirement change is
  made explicitly, with the reason, and the user approves removals.
- Never report a check you did not run, or a result you did not see.
- Evidence records hold no secrets, credentials, personal data, transcripts or
  hidden reasoning.

## 1. Pick the verification mode

| Mode | When | References |
|---|---|---|
| `quick` | small, low-risk change | none: use section 3 |
| `feature` | new or changed behaviour | acceptance, tests |
| `bugfix` | a reported failure | tests |
| `application` | new app or multi-journey work | acceptance |
| `integration` | external API, service or data source | tests, evidence |
| `completion-audit` | reviewing a completion claim (yours or another agent's) | false-completion, evidence |

| Facet | Adds |
|---|---|
| record: a written evidence file is wanted or the work is APEX | evidence |
| live: a criterion needs a real service, not a mock | evidence |
| claims: the report makes readiness, performance or accessibility claims | false-completion |

All files are in `references/`. ECO loads only the mode's own references, and
often none. BALANCED and APEX add facets. A mode's `deep` files in
`data/reference-index.json` (for `application`: tests, evidence) are read when you
write tests or the evidence record.

## 2. Turn the request into acceptance criteria

Write criteria that a third person could check without asking you. Name the
behaviour, the conditions and the observable result. Use Given/When/Then when it
helps.

- Weak: "Task management works well."
- Checkable: "Given a saved task, when the user edits its title and reloads
  the page, then the new title is shown."

Cover the primary journey first, then the error and empty cases that matter.
Mark each criterion `required` or `recommended`, give it a gate, and say how it
will be checked. For a small change, keep one or two criteria in mind. For
substantial work, write the contract down before building
(`references/acceptance.md`) and keep it stable: a later change to a criterion
is recorded with a reason, never made silently.

## 3. Choose proportionate checks

Choose gates from the task, its risk and the profile, never all of them:

| Gate | Typical evidence | Core check |
|---|---|---|
| functional | test run, observed behaviour | `targeted_tests`, `acceptance_review` |
| regression | wider test suite | `regression_tests` |
| build / type | build, compiler, type checker | `build_or_typecheck` |
| design / accessibility | render, probe, contrast | `visual_render`, `accessibility_basics` |
| security | code review, scanner output | `security_review` |
| integration | contract test (mock) or live call | `targeted_tests` |
| data | reconciliation, round-trip | `data_reconciliation` |
| performance | before and after measurement | `performance_measurement` |

- **Small fix:** run the closest test, or the command that shows the behaviour.
- **Bug fix:** reproduce first. Then the regression test fails before the fix
  and passes after it.
- **Feature or app:** test the journeys end to end, and units where logic is
  dense.
- **Integration:** contract tests against a mock are separate evidence from a
  live call. A live call needs authorization.

`references/tests.md` covers test types, assertions and anti-patterns.

## 4. Collect evidence

For each criterion, run the check and record what you actually saw: the command
and its result, the observation, or the measurement. Each result is one of
these:

| Result | Meaning |
|---|---|
| `passed` | ran, and the observation matches the expectation |
| `failed` | ran, and it does not match |
| `not_run` | could have run but didn't (say why) |
| `unsupported` | the host lacks the tool (apply Core's fallback) |
| `blocked` | needs a permission, credential, service or decision |
| `inconclusive` | ran, but the result can't settle the question (flaky, mock-only for a live requirement) |

A criterion with no evidence is `not_run`, never `passed`. Some evidence can't
pass some gates:
- a mock can't prove a live integration;
- a build can't prove a journey works;
- a screenshot can't prove behaviour;
- judgment can't prove function.

## 5. Decide the status

Use Core's statuses, derived from the results and not from how the work feels:

- `completed_verified`: every required criterion passed.
- `completed_limited_verification`: nothing required failed, but something
  required is unverified (named, with the reason).
- `partial`, `blocked` or `failed`: say what remains.

A failed required criterion rules out every `completed_*` status. Fix it under
Core's recovery policy, or report it.

## 6. Report precisely

Say exactly what the evidence supports, for example "Implemented and
unit-tested; live payment flow not verified (no sandbox credentials)." Name
each check with its actual result. Before reporting, scan for the patterns in
`references/false-completion.md`.

## Scripts

Optional. Run from this skill's folder. It uses only the Python standard library,
makes no network calls and never runs commands found in a file.

| Command | Checks |
|---|---|
| `python3 scripts/artifacts.py acceptance FILE` | an acceptance contract (before building) |
| `python3 scripts/artifacts.py evidence FILE [--baseline OLD]` | evidence against the contract; status consistency; criteria removed or weakened since OLD |
| `python3 scripts/artifacts.py adr\|debug\|research\|product-brief FILE` | the other shared records (formats live in their skills) |
| `python3 scripts/artifacts.py requirements\|task-plan\|handoff\|strategy-change\|state-model FILE` | traceability, plans, hand-offs, changes of approach, state models, evidence reuse (`freshness.py`) and record consistency (`consistency.py`) (`references/traceability.md`) |

The script checks structure and consistency only. A valid file is not proof
that the evidence is genuine.
