# Capability coordination

Nine skills ship (Core and eight specialists). They share artifacts, but no piece of guidance has two
owners. This page is the map.

## Ownership

| Concern | Owner | Others |
|---|---|---|
| Task category, profile, capability selection, required checks, completion statuses, stopping rules | Titan Core (`titan-core`) | Read the route; don't redefine profiles |
| Scope, audience, priorities, journeys | Titan Product | Design and Engineering read the brief |
| Visual and interaction quality, art direction, design critique | Titan Design | Verify checks design gates using Design's tools |
| Repository understanding, architecture, implementation, debugging, refactoring, performance, production readiness | Titan Engineering | |
| Acceptance criteria, test selection, evidence, false-completion review | Titan Verify | Core's governor decides which checks are required |
| Source quality, API and dependency verification | Titan Research | Engineering calls it before relying on an unfamiliar API |
| What to read, run and keep; output compaction; reuse of unchanged results | Titan Flux | Core keeps the short lean-work rules; Verify still decides what counts as evidence |
| Project memory and session handoffs | Titan Memory | Flux decides when a stored result must be re-checked; Verify decides what is verified |
| Documents, reports, data transformations, workflow contracts | Titan Workflow | Research supplies sources; Verify checks the result |

Core keeps orchestration. There is no second governor: the `verify` capability
lists Core's `quality-governor.md` and `completion-report.md` (qualified
`titan-core:` references, ADR-017), on demand since M05 (ADR-020), together with
the Verify skill's methods.

## Shared artifacts (single source of truth)

| Artifact | Written by | Format documented in | Validated by |
|---|---|---|---|
| Product brief | Product | `titan-product/references/brief.md` | `artifacts.py product-brief` |
| Design brief | Design | `titan-design/references/art-direction.md` | `design.py brief` |
| Acceptance contract | Verify (seeded by the product brief) | `titan-verify/references/acceptance.md` | `artifacts.py acceptance` |
| Evidence record | Verify | `titan-verify/references/evidence.md` | `artifacts.py evidence` |
| Architecture decision | Engineering | `titan-engineering/references/architecture.md` | `artifacts.py adr` |
| Debugging record | Engineering | `titan-engineering/references/debugging.md` | `artifacts.py debug` |
| Research record | Research | `titan-research/references/records.md` | `artifacts.py research` |
| Completion record | Core | `titan-core/references/completion-report.md` | `tools/validate_record.py` |
| Memory file | Memory (only with the user's agreement) | `titan-memory/references/records.md` | `memory.py validate` |
| Handoff | Memory | `titan-memory/references/handoff.md` | `memory.py handoff` drafts it |
| Task plan, requirements, hand-off, strategy change, state model (M08) | Core / Verify / Engineering by topic | `titan-verify/references/traceability.md` | `artifacts.py` kinds |
| Evidence-freshness manifest (M09) | Verify | `titan-verify/references/traceability.md` | `artifacts.py evidence-freshness`, `freshness.py check` |
| Workflow contract | Workflow | `titan-workflow/references/contracts.md` | `workflow.py validate` |

Each format is documented once. The six `artifacts.py` kinds use a fenced JSON
example preceded by `<!-- artifact: KIND -->`; memory and workflow formats are
tested by their own tool tests. `tests/test_titan_verify.py` extracts every example,
checks that each kind is documented exactly once, and validates it. All validators
except the design brief and the completion record live in one script
(`titan-verify/scripts/artifacts.py`, ADR-018), so result vocabularies can't drift.

Records are optional. ECO tasks write none. The agent writes them only when the work
is substantial, when the user asks, or when another step will read them.

## Typical flows

- **Small bug fix (ECO):** Core → Engineering (bugfix mode, debugging reference
  only when the cause isn't obvious) → Verify quick mode. No product, design or
  research. Tested in `tests/test_titan_engineering.py`.
- **Premium new app (APEX):** Core → Product brief → Design direction (reads the
  brief) → Engineering (new-app mode) → Verify (application mode, evidence record).
- **API integration:** Core → Research (api-verification) → Engineering
  (integration mode) → Verify (integration mode; mock evidence is labelled mock).

## Duplication control

`tests/test_titan_engineering.py::Duplication` fails if any 12-word passage
appears in two skills (frontmatter and the shared loading sentence excepted).
Skills refer to each other by name, for example "see Titan Verify's testing
guidance", rather than copying text.

## Working alone

Each skill states how to behave when it is used alone.
