# Compatibility matrix

Inspected 2026-12-16. Sources and confidence are in [`grok-ecosystem.md`](grok-ecosystem.md).
Legend: ✅ documented · ⚠️ documented with caveats or contradictions · ❓ undocumented
or unverified · ❌ documented as unsupported. **Nothing in this table was verified at
runtime yet.**

## Capability by surface

| Capability | Grok Build TUI | Grok Build Agents Window | Grok Build Cloud Agents | Grok Bot |
|---|---|---|---|---|
| Reads `SKILL.md` skill folders | ✅ | ✅ | ✅ (repo `.cursor/skills/`; synced `~/.cursor/skills/`) | ❓ |
| Project skill dir | `.grok/skills/` | `.agents/skills/`, `.cursor/skills/`, `.claude/skills/` | repo `.cursor/skills/` (other dirs ❓) | n/a |
| User skill dir | `~/.grok/skills/`, `~/.agents/skills/` | `~/.agents/skills/`, `~/.cursor/skills/` | only synced `~/.cursor/skills/` | private skill library (UI) |
| Common dir across Build surfaces | ⚠️ `~/.agents/skills/` only (per the AW docs); `.claude/skills/` claimed by both pages but unconfirmed for the TUI project level | ← | ❌ `~/.agents/skills/` is not synced | — |
| Spec-only frontmatter | ✅ | ✅ | ✅ | ❓ |
| `paths` scoping | ✅ | ✅ | ✅ (AW semantics) | ❓ |
| Model-chosen activation | ✅ | ✅ | ✅ | ⚠️ "ask by name"; descriptions used |
| Explicit `/skill` | ✅ | ✅ (one message) | ❓ | by name / `@` |
| Session-long skill (Custom Mode) | ❓ | ✅ | ❓ | n/a |
| Bundled scripts | ✅ (via shell, permission-gated) | ✅ | ✅ | ⚠️ command line exists, approval-gated, packaging ❓ |
| `references/` progressive loading | ✅ | ✅ | ✅ | ❓ |
| Always-on instructions | `AGENTS.md` family (no size cap) | rules `.mdc` | repo rules / `AGENTS.md` ❓ | per-Bot memory rules |
| Hooks | ✅ `.grok/hooks/*.json` (trust needed) | ✅ `.cursor/hooks.json` | ⚠️ project command hooks only; **no `sessionStart`** | ⚠️ enterprise "inference hooks" only |
| Context injection by hook | ❓ (stdout ignored for passive events) | ✅ `additional_context` | ⚠️ not at session start | ❌ |
| Plugins | ✅ (manifest format ❓) | ✅ Agent Plugins + `.cursor-plugin` | ✅ team/marketplace | ✅ apps/plugins (MCP + skills) |
| MCP | ✅ | ✅ | ✅ (HTTP MCP runs on backend) | ✅ |
| Subagents | ✅ | ✅ | ✅ | ❓ (Bots hand off to other Bots) |
| Headless/programmatic | ✅ `grok -p`, ACP | ✅ SDK | ✅ API/SDK | ❓ webhooks for routines |
| Per-run token usage | ❓ (`json` schema not inspected) | ✅ SDK `TokenUsage` | ✅ SDK | ❌ aggregate only |
| Delegation | n/a | n/a | receives from Bot | ✅ to Cloud Agents (influence via skill ❓) |
| Browser / screenshots (added M02) | ❓ (`webfetch` permission tool only) | ✅ browser tool with screenshots (`/build/agents-window/agent/tools/browser.md`) | ✅ computer use, browser, screenshots (`/build/agents-window/cloud-agent/capabilities.md`) | ✅ browser on the Bot computer; screenshots ❓ |

## Implications for TitanSkills (decisions recorded in ADR-002 and ADR-003)

1. **One canonical source tree** (`skills/<name>/SKILL.md`) restricted to spec
   fields, so a single artifact validates everywhere.
2. **Install per surface**: copy or link into `~/.agents/skills/` (both local Build
   surfaces), `.agents/skills/` or `.grok/skills/` (project), and `.cursor/skills/` for
   Cloud Agents. The installer is P1 and must list every path it writes.
3. **Grok Bot** gets a *content* adaptation (instructions written so the Bot can
   save them as a skill), not a file installer, until the format is verified.
4. **No hook dependency for core value**: hooks differ across surfaces and are
   missing at Cloud Agent session start. Hooks may only be optional add-ons.
