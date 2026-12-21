# Plugin architecture

Facts below come from official pages inspected 2026-12-16 (docs.grok.com `/build/agents-window/plugins`, `/build/agents-window/reference/plugins`, `/build/features/skills-plugins-marketplaces`, and the Agent Plugins spec at agent-plugins.org). The Terminal UI page does not document a manifest format or `commands/`; do not assume the Agents Window format applies there.

| Distribution | Manifest | Contents | Basis |
|---|---|---|---|
| `agent-plugin` | `plugin.json` with `$schema` and `name` (closed schema) | `skills/` | agent-plugins.org spec |
| `native-plugin` | `.cursor-plugin/plugin.json` (only `name` required) | `skills/`, `commands/` | Grok docs, plugin reference |
| `marketplace` | `.cursor-plugin/marketplace.json` (`name`, `owner`, `plugins[]`) | native plugin in a subfolder | same |

Skills are discovered as immediate children of `skills/` in both plugin forms. Grok Build expands `${CURSOR_PLUGIN_ROOT}`; TitanSkills does not use plugin-root variables, because the skills reference each other by relative path (`../titan-verify/scripts/...`), which resolves in any layout where siblings are kept together.

**Siblings.** Specialist skills mention helpers in sibling skills as *optional*. A single skill installed alone still works; the packager and doctor report which optional helpers are absent. Publishing one skill to a team marketplace does not bundle its siblings (documented), so use `--with-uses` or the full set.

**Not shipped:** hooks, MCP, subagents, rules. The plugin cannot grant itself permissions, run at startup or touch configuration. The generated manifest also passed validation against the official JSON Schema in a one-time local cross-check; the schema is not vendored (license unknown), and tests use the in-repo validator.

**Version.** The package version comes from `distribution/connect.json` (the only place it is set); individual skill versions are unchanged.
