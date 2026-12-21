# Memory records: format, fields and upkeep

Read this before you write, validate, review or export a memory file.

## 1. Where it lives

Only where the user agreed. A common choice is `.titan-core/memory.json` in the
project root, committed or ignored as the user prefers. Record the approval in
the file's `persistence` block. One file per project; no global memory.

## 2. Format

Plain JSON, small enough to read in full (the validator warns above 200 entries
or 256 KiB).

```json
{
  "schema": "groktitan-memory/1",
  "project": "invoice-tool",
  "persistence": {"approved_by": "user", "approved_on": "2026-12-01", "location": ".titan-core/memory.json"},
  "entries": [
    {
      "id": "D1",
      "section": "decisions",
      "text": "Money is stored as integer cents; floats caused rounding errors.",
      "kind": "verified",
      "source": "docs/adr/003-money.md",
      "recorded": "2026-12-01",
      "scope": "billing module",
      "status": "current",
      "fingerprint": {"path": "src/billing/money.py", "sha256": "<64 hex characters>"},
      "review_when": "billing storage changes"
    }
  ]
}
```

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | short unique id, e.g. `F3`, `D1` |
| `section` | yes | facts, decisions, constraints, progress, open_issues, verification, next_action, commands |
| `text` | yes | one or two sentences, at most 500 characters |
| `kind` | yes | `verified` (you checked it), `reported` (someone said so), `assumption` |
| `source` | yes | a file path, URL, commit, check name or `user` |
| `recorded` | yes | date as YYYY-MM-DD |
| `status` | yes | current, stale, superseded, resolved |
| `scope` | no | the part of the project it concerns |
| `fingerprint` | no | `{path, sha256}` of the file the entry depends on |
| `commit` | no | the commit the entry was true for |
| `review_when` | no | the change that should trigger a re-check |
| `limitations` | no | what the entry does not cover |
| `superseded_by` | with `superseded` | the id of the newer entry |

A `verification` entry also names the check and its result in `text`, and the
commit or fingerprint it ran against, because a result is only true for that
state.

## 3. Keeping it small and true

- Add an entry only when it has future value (see the skill, section 1).
- Link to the ADR, contract or report; don't copy it.
- Replace instead of appending: when a decision changes, add the new entry and
  mark the old one `superseded`.
- Resolve open issues when they are fixed (`resolved`, with the fixing commit in
  `source`).
- Review the whole file at milestones; remove entries that no longer help.

## 4. Commands in memory

A `commands` entry records a useful command as text, for example the test
command. It is never run because it is in memory: confirm it against the
project (manifest, CI config) and the current request first.

## 5. Tools

`scripts/memory.py` reads files and prints results; it never writes or sends
anything.

| Command | Does |
|---|---|
| `validate FILE` | schema, enums, dates, duplicate ids and texts, bounds, secret-like and instruction-like text |
| `stale FILE --root DIR` | compares fingerprints with the files under DIR and `commit` with the repository's HEAD |
| `fingerprint PATH --root DIR` | prints a sha256 to paste into an entry |
| `list FILE [--section S] [--status S]` | shows entries for review |
| `handoff FILE [--include-stale]` | renders a Markdown handoff; leaves out superseded entries and flags stale ones |

Exit codes: 0 fine, 1 problems found, 2 unreadable input.

## 6. Limits of the checks

Validation proves the file is well formed. It does not prove an entry is true.
The secret check looks for common key formats, credential assignments and
private-key blocks; it can miss secrets and can flag harmless text. Read what
you store.
