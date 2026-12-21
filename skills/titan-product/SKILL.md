---
name: titan-product
description: Product thinking that makes software useful, not just functional. Use it when you build a new app or substantial feature from a loose request, scope or priorities are unclear, the user wants something "complete" or "premium", or an app's user journeys need checking end to end. It writes a compact brief with prioritized scope, maps core journeys and finds dead ends without inventing user research. Skip it for well-specified fixes and backend tasks.
license: MIT
compatibility: Companion to titan-core; works alone. Needs no tools beyond reading and writing; the optional validator needs Python 3.
metadata:
  project: titanskills
  version: "0.4.0-draft"
  status: experimental
---

# Titan Product

A technically excellent app can still be useless, because it solves the wrong
problem, buries the main task or stops halfway through a journey. This skill
decides **what** to build and checks that a user can actually get through it.

**Who owns what.**
- Titan Core sets the profile.
- Titan Design owns the visual and interaction quality.
- Titan Engineering builds it.
- Titan Verify proves the journeys work.

Product supplies the brief and the journeys they all work from, so don't
duplicate their guidance here.

## Boundaries

- The user's explicit requirements beat your product preferences. Suggest
  changes; don't silently substitute them.
- Never invent user research, testimonials, metrics or validated personas. A
  persona you made up is a hypothesis and is labelled as one.
- Don't block progress with questions that reasonable assumptions can answer.

## Load only what the task needs

| Mode | When | References |
|---|---|---|
| `scope` | clarify or trim the scope of a request | brief |
| `new-product` | a new app or substantial feature from a loose request | brief, journeys |
| `journey-review` | check that an existing app's journeys are complete | journeys |

| Facet | Adds |
|---|---|
| copy: labels, errors, empty states or onboarding text matter | journeys |

All files are in `references/`. Profiles load files as in
`data/reference-index.json`.

## 1. Clarify only what changes the result

Find the one or two ambiguities that would change what you build, for example
"single user or a team?" or "do payments need to be real?". If context can't
settle them, ask one focused question. Otherwise proceed on stated
assumptions. Don't ask about details you can decide sensibly and adjust later.

## 2. Write a compact brief (substantial work)

For a new app or a large feature, capture these in a few lines each:
- problem;
- audience, and how you know it (stated by the user, assumed, or research);
- primary outcome;
- core journey;
- required capabilities with priorities;
- constraints;
- non-goals;
- acceptance criteria;
- known uncertainties.

`references/brief.md` has the format, which `artifacts.py product-brief` can
check. The brief is the shared source of truth: Design and Engineering read it
rather than restating it, and its acceptance criteria seed Titan Verify's
contract.

## 3. Prioritize outcomes, not features

| Priority | Meaning | Rule |
|---|---|---|
| essential | the product fails its purpose without it | build first, fully |
| important | clearly improves the main experience | build after the essentials work |
| optional | nice to have | only if cheap, or if the user asks |
| out of scope | unrelated or premature | list it under non-goals |

A finished essential journey beats ten half-built features. Don't add features,
settings or "enterprise" complexity to make the result look sophisticated.

## 4. Design complete journeys

For each core journey, list the steps from entry to outcome, plus the states and
branches a real user hits:
- first use and empty states;
- invalid input;
- errors and recovery;
- loading;
- success feedback;
- editing and undoing;
- deleting;
- coming back later (persistence);
- the devices that matter.

`references/journeys.md` covers this, including friction, onboarding,
navigation and product copy.

## 5. Check the product, not just the pages

Walk each journey end to end, in the running app if possible, otherwise through
the code. Look for:
- dead ends and broken or circular navigation;
- actions with no feedback, and controls that do nothing;
- missing loading, empty or error states, and errors with no way to recover;
- unclear terminology, or labels that don't match what the user wants to do;
- important actions that are hard to find or inaccessible.

Report each gap with where it is, its impact on the journey and the fix.
Hand rendered checks to Titan Design and functional proof to Titan Verify.

## 6. Release readiness, practically

Before calling the product done, confirm that:
- every essential journey works with evidence;
- important journeys work, or are listed as gaps;
- placeholders and demo data are labelled;
- the user knows what is not built.

Use Titan Verify's precise completion language. Never call something launch-ready
because it looks finished.

## Scripts

Optional: `python3 ../titan-verify/scripts/artifacts.py product-brief FILE`
checks the brief's structure:
- required fields are present;
- at least one essential capability is listed;
- the core journey has steps;
- research is not claimed without a source.

It cannot tell whether the product idea is good.
