# Quality governor

The agent-facing rules are in `skills/titan-core/references/quality-governor.md`.
This page records the design and its enforcement.

## Principles

1. **Evidence over impression.** A check is something that can fail: a test, a
   build, a render, a computed contrast ratio, a reconciliation. Rereading your
   own output is not a check.
2. **Required checks follow the task.** Category and conditions define them
   (`registry.json`), and profile overrides never remove them.
3. **Unsupported is not passed.** A missing tool produces `unsupported`, with a
   fallback, and caps the status at `completed_limited_verification`.
4. **No fake numbers.** Scores, percentages and measurements appear only if a
   tool produced them, together with their source.

## Blocking versus non-blocking

| Blocking (no `completed_*`) | Non-blocking (report it) |
|---|---|
| A failed required check | A skipped recommended check, with its reason |
| An acceptance criterion without supporting evidence | Subjective polish |
| A security issue introduced by the change | A pre-existing unrelated failure (named) |
| A broken build, or data loss | |

## Completion statuses

`completed_verified`, `completed_limited_verification`, `partial`, `blocked`,
`failed`. The status follows from the check results. `route.py` also reports a
`completion_ceiling` before work starts, when the platform cannot run a required
check.

## Execution records

These are optional and local, and go in the final report or in a file the user
asked for. The fields are: `status`, `category`, `profile`, `platform`,
`capabilities`, `checks[]` (`id`, `level`, `result`, `evidence`, `reason`),
`acceptance[]` (`id`, `description`, `met`, `verified_by`, `evidence`),
`measurements`, `limitations`, `follow_ups` and `summary` (≤600 chars).

`tools/validate_record.py` enforces these rules:

- Statuses and results come from closed sets. Unknown fields are errors.
- A `passed` check has evidence. A `failed`, `not_run` or `unsupported` check
  has a reason.
- A failed required check rules out every `completed_*` status. A required
  check that did not run rules out `completed_verified` and requires
  `limitations`.
- `completed_verified` needs at least one required check, every acceptance
  criterion met, and each met criterion verified by a check that passed.
- Acceptance criteria state an observable outcome and reference existing check
  ids.
- Measurements are `"unavailable"` or `{value: number, unit, source}`.
- No field names that suggest prompts, transcripts, reasoning, credentials,
  tokens, cookies or e-mail. Values that match common secret patterns are rejected:
  `sk-`, `xai-`, AWS `AKIA`, GitHub `ghp_`, Slack `xox*-`, Google `AIza`, JWTs,
  `Bearer`/`Basic` header values, private keys, and e-mail addresses on common
  top-level domains. Pattern matching is a safety net, not a guarantee.
- Planned capabilities cannot be claimed as used.

## Refinement engine

See [execution-profiles.md](execution-profiles.md#why-refinement-is-budgeted-not-looped).
The stop conditions are in the skill reference, section 5.
