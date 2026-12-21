# Titan Design

Status: **implemented** (M03).

Titan Design is a separate skill, `skills/titan-design/`, that Titan Core routes to
for UI work (ADR-014). It gives an agent:
- a mode-based workflow;
- original design references;
- structured knowledge;
- deterministic checks;
- an evidence rule for critique and refinement.

It does not render screenshots by itself, score attractiveness or replace human
design review.

## Layout

```
skills/titan-design/
  SKILL.md              entry point (~1,100 words): modes, workflow, scripts
  references/           11 files, each 370–750 words, loaded by mode and facet
  data/
    reference-index.json  modes → core/deep references; facets → additions
    archetypes.json       12 visual archetypes with failure modes and misfits
    anti-patterns.json    31 contextual anti-patterns (when fine, detect, alternatives)
    typography.json       10 type strategies with system stacks and scales
  scripts/
    contrast.py         WCAG 2.x contrast (stdlib)
    design.py           refs, lookups, brief/issue validation, token scan (stdlib)
    layout_probe.mjs    optional rendered diagnostics for local pages (Node + Playwright)
```

## The eight systems and where each one lives

| System | What it is | Implemented as |
|---|---|---|
| Art direction | Seven questions, archetypes and a concrete visual thesis | `references/art-direction.md`, `data/archetypes.json`, `design.py brief` |
| Knowledge | Typography, color, imagery, UX and interaction guidance | `references/*.md`, `data/typography.json` |
| Composition | Hierarchy, grids, spacing and density | `references/composition.md`, `references/responsive.md` |
| Components / design system | Tokens, states and component quality | `references/systems.md`, `design.py tokens` |
| Interaction / motion | States, feedback and reduced motion | `references/interaction.md` |
| Visual critic | Evidence-typed issues with severity | `references/critique.md`, `design.py issues` |
| Refinement | Bounded passes by profile | `references/critique.md` (loop table), Core's quality governor |
| Verification | Contrast, rendered probe, Core completion statuses | `contrast.py`, `layout_probe.mjs`, Core `visual_render` check |

Each item is one of three kinds:
- **software:** deterministic scripts, tested;
- **behavioural instructions:** text the agent is asked to follow;
- **documentation-derived behaviour:** facts taken from WCAG sources (see
  [research/design-intelligence.md](research/design-intelligence.md)).

## How a task flows

1. Core classifies the task. If `ui_affected` or the category is a UI one, Core adds
   `design` and loads `titan-design/SKILL.md`.
2. The agent picks one **mode** and any **facets**. The profile decides what loads
   (see [design-reference-index.md](design-reference-index.md)).
3. New surfaces and redesigns write a visual thesis and brief. ECO skips this.
4. Tokens come before screens, then the build.
5. The agent inspects rendered results with the probe if it is available. Otherwise
   it inspects the source and reports `visual_render` as `unsupported`.
6. The agent critiques with evidence and refines within the profile's pass budget.
7. The agent verifies and reports with Core's statuses.

## Profiles

| | ECO | BALANCED | APEX |
|---|---|---|---|
| References | mode core only | + facets | same as BALANCED; `deep` files on demand at every profile |
| Direction | none | thesis + key decisions | full brief with acceptance criteria |
| Refinement | targeted fix | one focused pass | up to two passes |

The profiles are behavioural policies, not model settings (ADR-007).

## Installation and platform status

- Copy both `skills/titan-core/` and `skills/titan-design/` to wherever the host loads skills from
  (see [COMPATIBILITY.md](../COMPATIBILITY.md)). Titan Design also works
  alone; it just lacks Core's routing and completion statuses.
- The probe needs Node and Playwright already installed. The skill never installs them.

| Behaviour | Status |
|---|---|
| Scripts run under Python 3.11–3.13, probe under Node 22 + Playwright | **Verified** in this repository's container |
| Hosts load SKILL.md and follow references on demand | **Documented** for the Agent Skills format |
| Rendered inspection inside Grok Build or Grok Bot | Depends on the host having a browser |
| Screenshot-based visual judgment | **Unsupported** by the tooling; only if the host provides screenshots |

## Limits

- The probe finds candidates, not verdicts, and is not an accessibility audit.
- The contrast tool implements WCAG 2.x only.
- The token scan is a heuristic.
- The knowledge is original summary of common practice, not a cited design canon.
