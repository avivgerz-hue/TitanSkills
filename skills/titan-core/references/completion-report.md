# Completion report

End substantive work with this report. Keep it short: ECO three to five lines,
BALANCED and APEX up to about fifteen. Use plain language and leave out any line
that has nothing to say, except **Not verified**.

```markdown
**Status:** <completed_verified | completed_limited_verification | partial | blocked | failed>
**Done:** <what changed, in one to three bullets, with file paths where useful>
**Verified:** <each check you ran and its actual result, e.g. "npm test: 48 passed">
**Not verified:** <what you could not or did not check, and why; write "nothing" only if true>
**Assumptions:** <decisions made without explicit confirmation>
**Follow-ups:** <real remaining issues or risks; omit if none>
```

## Rules

- Report only checks you actually ran in this session, with their real results.
- A failing or skipped check goes in the report. It is never omitted or softened.
- "It should work" is not verification. If you only reasoned about it, put it
  under **Not verified**.
- For UI work, name the viewport widths you inspected and the tools you used.
- No marketing language, no invented metrics, no claims about speed or quality
  that you did not measure.

## Example (BALANCED)

```markdown
**Status:** completed_verified
**Done:** Added CSV export to the reports page (`src/reports/export.ts`, button in `ReportToolbar.tsx`).
**Verified:** `npm test -- reports`: 14 passed, including 2 new export tests. `npm run typecheck`: clean.
**Not verified:** Export of more than 10k rows (no fixture); Safari download behaviour.
**Assumptions:** Commas inside values are quoted (RFC 4180); dates in ISO 8601.
```

## Status line

The status comes from the check results, not from how the work feels: the
rules are in `SKILL.md` ("Complete") and the blocking list in
`references/quality-governor.md`, section 4.

## Optional execution record

For BALANCED and APEX work, or when the user asks for one, you can add a compact
JSON record. Keep it local: it goes in the report, or in a file only if the user
wants one. It contains no prompts, transcripts, reasoning, secrets or personal
data.

```json
{
  "status": "completed_limited_verification",
  "category": "ui-creation",
  "profile": "balanced",
  "capabilities": ["core", "verify"],
  "checks": [
    {"id": "accessibility_basics", "level": "required", "result": "passed", "evidence": "labels on 6/6 inputs; contrast 7.1:1 computed"},
    {"id": "visual_render", "level": "required", "result": "unsupported", "reason": "no browser tool on this host"},
    {"id": "acceptance_review", "level": "required", "result": "passed", "evidence": "AC1 mapped to accessibility_basics"}
  ],
  "acceptance": [
    {"id": "AC1", "description": "Every form input has a visible label", "met": true, "verified_by": ["accessibility_basics"]}
  ],
  "measurements": {"duration_s": "unavailable", "tokens": "unavailable"},
  "limitations": ["Visual layout not inspected: no browser tool"]
}
```

Measurements are numbers that a tool reported, with their source, or the string
`"unavailable"`. Never estimate them. `tools/validate_record.py` in the
repository checks a record against these rules.
