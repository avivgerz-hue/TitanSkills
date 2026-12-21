# Capability registry

`skills/titan-core/registry.json` is the single source of truth for capabilities,
task categories, conditions, checks and platforms (ADR-011). It ships inside the
skill folder so that tools and humans can read it. The agent itself follows the
prose versions in `SKILL.md` and `references/routing.md`, which tests keep in
sync with it.

Validate it with:

```bash
python3 tools/titan_registry.py
```

## Capabilities

| id | Status | Depends on | Notes |
|---|---|---|---|
| core | implemented | none | Always loaded. Entry point, loop, routing, profiles, recovery, platforms |
| verify | implemented | none | Sibling skill `titan-verify` for methods; Core's quality governor and completion report through qualified `titan-core:` references (ADR-017); loaded from BALANCED |
| design | implemented | verify | Sibling skill `titan-design` (field `skill`). Loads its `SKILL.md` from ECO; the skill loads its own references by mode and facet |
| engineering | implemented | verify | Sibling skill `titan-engineering`; loads its references by mode and facet |
| flux | implemented | none | Sibling skill `titan-flux`; staged loading, output compaction, reuse. Core keeps the lean-work rules |
| research | implemented | none | Sibling skill `titan-research`; external lookups use the host's web tools when available, otherwise local sources |
| memory | implemented | none | Sibling skill `titan-memory`; opt-in, local, user-reviewable records and handoffs |
| product | implemented | none | Sibling skill `titan-product`; substantial, premium or multi-stage product work only |
| workflow | implemented | verify | Sibling skill `titan-workflow`; documents, reports, data and non-executable workflow contracts |

Each entry has these fields: `id`, `name`, `purpose`, `status`, `platforms`,
`requires_host`, `activate_when`, `skip_when`, `categories`, `depends_on`,
`optional`, `load_from_profile`, `references`, `planned_references`, `outputs`,
`verification`, `resources` and `limitations`.

One field is optional: `skill`. It names a sibling skill folder under `skills/` that
holds the capability, as `design` → `titan-design` does (ADR-014). The
validator checks that the folder has a `SKILL.md` and resolves `references` against
that folder. The router reports them as `<skill>/<path>`, for example
`titan-design/SKILL.md`.

A reference may be **qualified** as `<skill>:<path>` to point into another skill
folder (ADR-017). `verify` uses this to load Core's governor
(`titan-core:references/quality-governor.md`) alongside `titan-verify/SKILL.md`.
The validator checks that the skill id is well formed, that the path is relative
without `..`, and that the file exists. The router shows Core files unprefixed
and other skills' files as `<skill>/<path>`.

Another optional field, `reference_profiles`, maps a reference to a higher
profile than the capability's `load_from_profile`, or to `"on_demand"` (ADR-020).
Below that profile, or always for `on_demand`, the router lists it under
`on_demand` instead of `load` (`titan_registry.loads_up_front`). `verify` uses
`{"SKILL.md": "apex"}` and marks Core's governor and completion report
`on_demand`: a BALANCED task reads neither up front, because Core's `SKILL.md`
carries the blocking list, statuses and report template.

Each sibling skill's `data/reference-index.json` (schema 1.1) lists per mode the
`core` files read up front and the `deep` files read on demand at every profile;
facets add files at BALANCED and APEX. Before M05 the second list was named `apex`
and loaded at APEX; `tools/context_plan.py` still reads that name to measure old trees.

## Invariants enforced by `titan_registry.validate`

- Ids are unique and lowercase-hyphenated. Unknown fields are rejected.
- `implemented` or `partial` capabilities list references that exist.
  `planned` capabilities list no loadable references, and their
  `planned_references` must not exist yet (no half-shipped packs).
- `depends_on` targets exist, and no capability depends on itself or forms a
  cycle (DFS colouring).
- Categories reference known capabilities and checks, primary and supporting
  don't overlap, and neither do required and recommended.
- Conditions use known task keys and values, and their category scopes exist.
- Every check that needs a host capability defines a fallback.
- Every platform declares every host capability with a valid status and a
  source.

## Routing

`tools/route.py` takes **structured task metadata** and returns:

- the profile;
- the selected, unavailable (with reason) and excluded capabilities;
- the references to load upfront and on demand;
- the checks, with level and availability (`available`, `verify_first` or
  `unsupported`, with a fallback);
- the refinement budget;
- the completion ceiling;
- a rationale.

```bash
echo '{"category":"ui-creation","complexity":"moderate","platform":"grok-build-tui","host_capabilities":{"browser":"unavailable"}}' | python3 tools/route.py -
```

The task keys are: `category`, `complexity`, `risk`, `uncertainty`,
`ui_affected`, `needs_external_sources`, `multi_session`, `quality_bar`,
`budget`, `profile`, `include`, `exclude`, `platform` and `host_capabilities`.
`id` and `description` are accepted and ignored. Unknown keys are rejected.

Planned capabilities are never loaded. They appear under `unavailable` with "not
implemented yet; follow the Core baseline". Dependencies are resolved
transitively, and an explicit `exclude` is never re-added. Excluding a capability
never removes required checks.

## Adding a capability later

1. Write the reference files, keeping each under about 1,200 words.
2. Move the paths from `planned_references` to `references`, and set `status`
   to `implemented` or `partial`.
3. Update the routing tables in `SKILL.md` and `references/routing.md`.
   `tests/test_titan_core.py` fails until they match.
4. Run `tools/titan_registry.py`, `tools/context_audit.py` and the tests.
