# Titan Research

`skills/titan-research/` is for targeted technical research: verifying an API or
CLI against the installed version, choosing or upgrading a dependency, comparing
options, and synthesising an answer the user will rely on.

| Part | Kind | Status |
|---|---|---|
| `SKILL.md` (≈820 words): source hierarchy, verify-before-use, conflicts, uncertainty | Behavioural instruction | Implemented |
| `references/sources.md`, `dependencies.md`, `records.md` | Reference knowledge | Implemented |
| Research records | Validated by `titan-verify/scripts/artifacts.py research` | Implemented, tested |
| Web access | Host capability | TitanSkills makes no network calls. External lookups use the host's own tools when the user's permissions allow them; without them the skill works from local sources and says so |

## Modes

`lookup` (no reference), `api-verification` and `dependency` (dependencies),
`comparison` (sources), `synthesis` (sources, records). Facets: `record` adds
records; `conflict` adds sources.

## Source hierarchy

Installed source and type definitions outrank documentation for what is actually
installed. Official docs, official repositories and release notes are primary.
Maintainer statements are strong but dated. Standards and established references
are strong for concepts. Community posts are leads, not proof.

## API and dependency verification

Before relying on an unfamiliar API: pin the version in use, read the primary
source for that version, confirm the exact name and signature (in installed code
where possible), and record what was checked and when. Before adding a package,
confirm that it exists under that exact name in the official registry, that it is
maintained, and that its licence fits. This defends against hallucinated package
names, an observed failure mode of code-generating models (see
[engineering-research.md](research/engineering-research.md)).

## Records

A research record lists claims, each with a source, a source type, the version it
applies to, the date it was checked and a confidence level. The validator rejects
high confidence without a primary source and a version, high confidence from
community sources, and assumptions presented as anything but low confidence.
