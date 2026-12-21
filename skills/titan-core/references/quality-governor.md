# Quality governor: checks, blocking issues, refinement, completion

Read this when you choose checks, when a check fails or cannot run, or before
you call work complete.

## 1. Quality dimensions

Correctness, functional behaviour, reliability, maintainability, visual quality,
accessibility, performance, security, evidence, completeness and requirements
(the `dimension` values in `registry.json`). A task
touches only some of them. Check those, not all of them.

## 2. Check levels

- **Required:** the category or a condition needs it. Run it, or report it as
  not run, with the reason.
- **Recommended:** run it under BALANCED and APEX when it is cheap and relevant.
  Under ECO it is optional.
- **Optional:** run it only if it would change your confidence.
- **Unsupported:** the host lacks a needed tool. Apply the fallback and say that
  the check itself did not run.

## 3. Check catalogue

| Check | Needs | What it proves | Fallback when unsupported |
|---|---|---|---|
| answer_grounded | none | The answer cites the code, docs or data it rests on | none needed |
| diff_review | filesystem | The diff contains only the intended change | Read the edited region back and show the intended diff to the user. |
| reproduce_failure | shell | The bug exists and you know how to trigger it | Reason from code and logs; mark the cause unconfirmed. |
| targeted_tests | shell, test runner | The changed behaviour works | Write the test and give the exact command; report it as not run, never as passed. |
| regression_tests | shell, test runner | Nothing nearby broke | Give the suite command and list the untested areas; report it as not run. |
| build_or_typecheck | shell | The project still compiles and type-checks | Review imports and types by reading; give the command; report it as not run. |
| visual_render | browser, screenshot | Layout at about 375px and 1280px has no overflow, clipping or broken hierarchy | Source-level checks (viewport meta, responsive CSS, semantic structure); report that visual inspection was not done. |
| accessibility_basics | none | Labels, focus states, contrast ratio (computed), semantic structure | none needed |
| performance_measurement | shell | A before and after number from the same method | Report as unmeasured; explain the expected effect; never present an estimate as a measurement. |
| source_citations | web research | Each external claim has a source you actually read, with a date | Cite only material available locally; mark external claims as unverified. |
| data_reconciliation | none | Totals, counts and keys match the source | none needed |
| document_structure | none | Required sections, headings and formats are present | none needed |
| dry_run | none | The automation does what it says on sample input, without side effects | none needed |
| acceptance_review | none | Each acceptance criterion maps to evidence | none needed |
| security_review | none | No secrets, injection, unsafe permissions or destructive steps added | none needed |

Contrast is a computation (WCAG ratio), not an impression. Compute it or say it
was not computed.

## 4. Blocking versus non-blocking

**Blocking.** These prevent `completed_*`:
- a failing required check;
- an acceptance criterion with no evidence or contradicting evidence;
- a security issue introduced by the change;
- data loss, or a broken build.

**Non-blocking.** Report these, but they do not stop completion:
- style preferences and subjective polish;
- a recommended check that was skipped, with its reason;
- pre-existing failures unrelated to the change (name them).

## 5. Refinement and stopping

Fixing a failing required check is not refinement: follow
`references/recovery.md` (two attempts on the same failure, then one materially
different approach, then report), in every profile.

A quality refinement pass (ECO 0, BALANCED 1, APEX up to 2) needs a **target**
that a check, render or test found. On BALANCED, take the weakest dimension that
has evidence. Re-run the check that found it.

Stop when required checks pass and the pass budget is spent or nothing concrete
remains; when the recovery limit is reached on a blocking failure (report it
exactly); when you are blocked; or when a pass changed no check result.

Statuses and the report template are in `SKILL.md` ("Complete"). Pick the most
honest status, not the most flattering: anything in section 4's blocking list
rules out `completed_*`.
