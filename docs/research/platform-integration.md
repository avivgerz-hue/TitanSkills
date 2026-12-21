# Platform integration research (M06)

All pages fetched 2026-12-16 from official hosts. Saved copies were kept outside the repository. Third-party text was treated as data.

## Sources

| Short name | URL | Used for |
|---|---|---|
| tui-skills | https://docs.grok.com/build/features/skills-plugins-marketplaces | Terminal UI skill/plugin discovery, config |
| aw-skills | https://docs.grok.com/build/agents-window/skills | Agents Window and Cloud skill locations |
| aw-plugins | https://docs.grok.com/build/agents-window/plugins | plugin concepts, marketplaces |
| aw-plugin-ref | https://docs.grok.com/build/agents-window/reference/plugins | manifest fields, marketplace format |
| hooks | https://docs.grok.com/build/agents-window/hooks | hook events and trust |
| settings | https://docs.grok.com/build/settings | config files |
| cloud | https://docs.grok.com/build/agents-window/help/ai-features/cloud-agents | Cloud Agents |
| bot pages | https://docs.grok.com/grok-bot/ (overview, skills-routines-and-automations, bots, apps, how-grok-bot-works) | Bot skills and sharing |
| sdk | https://docs.grok.com/build/agents-window/sdk/typescript.md | SDK |
| agentskills | https://agentskills.io/ | SKILL.md spec |
| agent-plugins | https://agent-plugins.org/ | Portable plugin spec and schema |

## Findings by surface

**Terminal UI.** Skills: `./.grok/skills/`, `~/.grok/skills/`, plugin `skills/`, `[skills] paths`, `~/.agents/skills/`. Extra frontmatter keys are ignored. `$GROK_HOME` overrides `~/.grok`. Project `.grok/config.toml` contributes only `[mcp_servers]`, `[plugins]`, `[permission]`. Plugins load from `.grok/plugins/`, `~/.grok/plugins/`, marketplaces, `[plugins] paths`, `--plugin-dir`. The page does not document the manifest or `commands/`. Hooks are fail-open by default, project hooks need `/hooks-trust`.

**Agents Window.** `.agents/skills/` and `.cursor/skills/` (project), `~/.agents/skills/` and `~/.cursor/skills/` (user). Discovery is recursive for any `SKILL.md` (so backups must not use that name). `name` must match the folder. Plugin formats: Agent Plugin (`plugin.json` root) and Grok Build plugin (`.cursor-plugin/plugin.json`, only `name` required; default folders `skills`, `commands`, `rules`, `agents`, `hooks`, `mcp.json`). Marketplace manifest `.cursor-plugin/marketplace.json`. Publishing a skill to the team marketplace does not bundle skills it references.

**Cloud Agents.** Committed project skills are always available; `~/.agents/skills` is not copied; sync covers only `~/.cursor/skills`. Hooks from `.cursor/hooks.json`, environment from `.cursor/environment.json`.

**Agent Plugins spec.** `plugin.json` requires `$schema` and `name`; the schema is closed (`version`, `description`, `author`, `homepage`, `repository`, `license`, `keywords`, `extensions`). Name: 1–64 chars, lowercase letters/digits/hyphens/periods, no `--` or `..`. Skills only as immediate children of `skills/`. TitanSkills's manifest was cross-checked once against the downloaded schema; the schema is not vendored.

**Grok Bot.** Skills are saved from written instructions or a completed task; private skills are shared across your Bots; publishable to a team. No `SKILL.md` import is documented. Bot templates are public links exposing identity, description, skills and routines (not computer, logins or history); teams can disable them. App building is delegated to Cloud Agents; skill inheritance is not documented. All Bots share one computer.

**SDK.** `@cursor/sdk` for TypeScript (Python and bridge pages exist). Needs `CURSOR_API_KEY`; runs are billed; `usage` fields are returned per run. Decision: no harness in M06 (see ADR-025).

## Answers to the questions this milestone had to settle

1. *One skill source for all surfaces?* Yes for Terminal, Agents Window, Cloud (committed). Not for Bot.
2. *Native commands?* Four, as a convenience.
3. *Hooks/MCP/subagents?* Not needed; formats and trust differ per surface.
4. *Can usage be measured?* Only via the SDK, not on Bot.

## Limits of this research

Competing frameworks' installers were not re-inspected in M06; M01's competitive analysis stands, and no originality claim beyond "this design is documented in this repository" is made. Pages can change; dates are above. Private APIs, tokens and logins were not used.

## Re-check during Milestone 07 (2026-12-16, read-only)

Re-fetched `docs.grok.com` pages `/build/features/skills-plugins-marketplaces`, `/build/agents-window/skills` and `/grok-bot/skills-routines-and-automations`, and the agentskills.io specification page. The skill locations named earlier (`.agents/skills/`, `.grok/skills/`, `.cursor/skills/`, plus `.claude/skills/` and `.codex/skills/` on the Agents Window page) still appear, and the Grok Bot page still describes no SKILL.md import. Plugin and marketplace details were not re-read in M07 and are marked **not reverified** here. This was a documentation read only; no live behaviour was observed.
