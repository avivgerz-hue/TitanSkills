# Platform capabilities

The `platforms` section of `registry.json` declares each host capability per
surface as `documented`, `observed`, `unverified`, `unknown` or `unavailable`.
**Nothing is `observed` yet**: TitanSkills has not run on Grok at runtime. All
sources are official docs read on 2026-12-16 (cached excerpts are listed in
`research/grok-ecosystem.md`).

| Capability | Build TUI | Agents Window | Cloud Agent | Grok Bot | Basis / note |
|---|---|---|---|---|---|
| filesystem, shell, code_edit | documented | documented | documented | fs and shell documented; code_edit unknown | Bot: "a persistent cloud computer with a browser, a command line and a filesystem" |
| test_exec | documented | documented | documented | unknown | Build: via shell. Bot: a command line is documented, but running project test suites is not; kept unknown |
| browser | unknown | documented | documented | documented | AW: `/build/agents-window/agent/tools/browser.md`; Cloud: `/build/agents-window/cloud-agent/capabilities.md` ("Computer use", "Demos and artifacts") (computer use, browser, screenshots) |
| screenshot | unknown | documented | documented | unknown | same |
| web_research | documented | documented | unknown | unknown | TUI `webfetch` permission tool |
| documents | documented | documented | documented | documented | |
| persistence | documented | documented | unknown | documented | Bot memory; Build via files and `AGENTS.md` |
| skill_discovery | documented | documented | documented | unknown | Bot skills are created conversationally; no file format is documented |
| scripts | documented | documented | documented | unknown | |
| subagents | documented | documented | documented | unknown | |
| hooks | documented | documented | documented (no `sessionStart`) | unavailable | TitanSkills never depends on hooks (ADR-003) |
| mcp | documented | documented | documented | documented | |

`generic` (any other Agent Skills client) declares everything `unknown`.

## How the router uses this

- `documented` or `observed` → the check is `available`.
- `unknown` or `unverified` → `verify_first`: the agent confirms the tool exists
  (it is in its tool list) before relying on it.
- `unavailable`, or a task-level `host_capabilities` override saying
  `unavailable`, makes the check `unsupported`. Its fallback is shown, and the
  completion ceiling drops to `completed_limited_verification` if the check was
  required.
- A capability whose `requires_host` is unavailable is listed as unavailable,
  with its reason.

## No fake detection

TitanSkills does not probe the environment, call network APIs or read host
configuration to "detect" a platform. The agent knows its own tool list. The
tools accept a declared `platform` and `host_capabilities`, and nothing more.
