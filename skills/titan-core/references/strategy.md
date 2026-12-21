# Strategy, requirements, handoffs and adaptation

Read this for a moderate or larger task, when requirements are unclear, when
capabilities disagree, or when the first approach stops working. A small, clear
task needs none of it. Everything here is guidance you apply with judgment; the
optional scripts only check the structure of what you write.

## 1. Pick a strategy, then size the effort

| Situation | Strategy | Visible plan? |
|---|---|---|
| clear, small, reversible | act directly, check once | no |
| unknown facts that files or docs can answer | discover first: search, read, then decide | no |
| essential ambiguity only the user can settle | ask one specific question; proceed on stated assumptions for the rest | no |
| something fails or behaves wrongly | debug: reproduce, one hypothesis at a time | notes only |
| structural choice, costly to undo | write a decision record with alternatives (`titan-engineering`) | the record |
| interface or look with real alternatives | weigh directions in the brief, then build one | the brief |
| several dependent parts | working vertical slice first, then dependent parts, then integration | short plan |
| behaviour must not change | small verified steps | short plan |

Weigh intent, deliverable, uncertainty, reversibility, dependencies, what you
can run and what a mistake would cost. The route's `strategy` field (from
`tools/route.py` in the GrokTitan repository) is a transparent suggestion from structured metadata, not an
understanding of the request: override it when the facts differ.

## 2. Decompose only as far as it helps

A work unit has a deliverable boundary, an acceptance criterion and known
dependencies. Do not split to make a longer list. For a complete application:
requirements, constraints, vertical slice, dependent features, connected
journeys, integration check, targeted refinement. For an existing project prefer
increments that keep working behaviour working.

For a substantial plan you may write a `task-plan` record and run
`python3 titan-verify/scripts/artifacts.py task-plan FILE --order`: it finds duplicate ids,
missing or circular dependencies, tasks without acceptance criteria, "done"
tasks with unfinished prerequisites, and shows which tasks are independent.
Independent does not mean you may run them concurrently or start other agents.

## 3. Decisions and uncertainty

Reversible choices: take the simplest option that meets the requirements. Costly
or hard-to-reverse choices (data formats, public interfaces, dependencies):
record alternatives, the evidence and how to undo. Where evidence is missing,
say so and choose the more reversible option.

Label what you rely on: **known** (read or ran it), **inferred** (follows from
evidence), **assumed** (provisional so work can continue; say so), **unknown**,
**contradicted** (evidence conflicts). Ambiguity that changes the deliverable
needs evidence or a question; a preference you can safely default does not. Do not ask what
the project already answers. Give a short rationale and the observable evidence,
not your reasoning.

## 4. Keep the requirements intact

Sort what the user asked: **MUST**, **SHOULD**, **MAY**, **MUST NOT**, **UNKNOWN**.
Keep their meaning; never turn your own assumption into a MUST. For a substantial
task write a `requirements` record linked to acceptance criteria and evidence
(`python3 titan-verify/scripts/artifacts.py requirements FILE [--acceptance FILE]`). It flags requirements
with no criterion, criteria with no requirement, removed MUSTs without approval and
"verified" without evidence. It checks bookkeeping, not the implementation. Before
you finish, compare the result with the request: deliverable, format, required
features, exclusions, untouched files, disclosed assumptions, checks run.

## 5. Hand work between capabilities without re-deriving it

Each shared fact has one owner: brief and journeys with product; visual direction
with design; architecture with engineering; sources with research; acceptance and
evidence with verify; context and resource policy with flux; continuity with
memory; routing with core. Pass a compact `handoff` (deliverable, requirements,
established decisions, state, constraints, evidence, open questions, next action),
not transcripts or copied instructions. Keep established facts unless new
evidence changes them, and record why. Validate with `artifacts.py handoff FILE`.

When capabilities conflict, decide in this order, applied with context: host
instructions and permissions; explicit user requirements; correctness and
security; accessibility and basic usability; established project constraints;
maintainability; efficiency; optional taste. Do not drop an explicit requirement
because a specialist suggests something simpler. If the trade-off cannot be
settled from evidence, state the choice and why.

## 6. Adapt when the evidence changes

Triggers: documented API missing, technology differs, dependency incompatible, a
check fails, a tool is unavailable, an asset is missing, an assumption is
contradicted, the task is bigger than estimated, a change causes regressions.
Then: keep the observed failure; say what was tried and what it taught you;
classify it (transient, unsupported, invalid assumption, incorrect
implementation, external, permission, missing requirement, environment); change
the approach in a way that differs materially; keep the work that still
holds; verify; report what remains. Retry only transient failures, with a reason.
Never work around a permission or limit, make destructive changes on a guess, or
install unrelated dependencies to "recover". Record a notable change with
`artifacts.py strategy-change FILE`.

Escalate the profile when new evidence shows more complexity or risk, or a
required check keeps failing. De-escalate when the problem is simpler than
thought. A profile is a work policy, never permission to spend money or requests,
and it never changes the host's model or settings. Respect a profile the user chose.

## 7. Choose the right tool

Use a script for stable rules (totals, schema checks, ordering), file search for
repository questions, official documentation for unfamiliar APIs, rendering for
how it looks, tests for behaviour. Do not invent tools, call optional integrations
unasked, or take external actions without permission.
