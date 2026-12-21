# Platform capabilities and graceful degradation

Read this when a check needs a tool you may not have, or when you work on a host
other than the Grok Build Terminal UI.

## Detect by trying, not by assuming

The host's tool list is the only reliable signal. Don't infer capabilities from
the product name, and don't claim a capability you did not use. If a tool is
listed, a cheap harmless call (for example listing a directory) confirms it. If
it is not listed, treat it as unavailable.

## Documented capabilities

This is what the official docs say (read 2026-12-16). It is not runtime-verified
by GrokTitan. Sources: `docs/research/grok-ecosystem.md` and
`docs/platform-capabilities.md` in the repository.

| Capability | Build TUI | Build Agents Window | Build Cloud Agent | Grok Bot |
|---|---|---|---|---|
| Filesystem, shell, code edit | documented | documented | documented | filesystem, shell documented; code edit unknown |
| Test execution | documented | documented | documented | unknown |
| Browser and screenshots | unknown | documented | documented | browser documented; screenshots unknown |
| Web research | documented | documented | unknown | unknown |
| Skills discovery and scripts | documented | documented | documented | unknown |
| Subagents | documented | documented | documented | unknown |
| Hooks | documented | documented | documented (not sessionStart) | unavailable |
| MCP | documented | documented | documented | documented |
| Persistence across sessions | documented | documented | unknown | documented |

## Degrade, don't pretend

| Missing | Effect | What to do |
|---|---|---|
| Shell or test runner | targeted_tests, regression_tests, build_or_typecheck, reproduce_failure cannot run | Write the tests anyway; reason carefully; report the checks as not run; status at most `completed_limited_verification` |
| Browser or screenshots | visual_render cannot run | Do source-level checks (viewport meta, responsive CSS, semantic HTML, computed contrast); report that visual inspection was not done |
| Web research | source_citations limited to local material | Use local docs; mark external claims as unverified |
| Filesystem | No direct edits | Return the full changed content, clearly delimited |
| Persistence | No cross-session memory | Put continuity notes in the final report for the user to keep |
| Subagents | None | Work sequentially. Subagents are never required |
| Hooks | None | Nothing changes. GrokTitan never depends on hooks |

## Grok Bot specifics

The format for installing skill files into Grok Bot is not documented. Bot
skills are created conversationally or by "Teach a task". Bot delegates
application builds to Grok Build Cloud Agents. Whether this skill reaches a
delegated Cloud Agent is unverified, unless the repository contains it in
`.cursor/skills` or it is synced from `~/.cursor/skills`.
