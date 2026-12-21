# Titan Connect compatibility matrix

Generated from `distribution/compat.json` by `tools/compat_matrix.py --write`. Do not edit the table by hand: a test fails if it drifts from the data.

**Status words.** `LIVE_VERIFIED` means a person ran TitanSkills on that surface and recorded evidence. `DOCUMENTED` means an official page describes the mechanism. `STATIC` means this repository's tests check it on synthetic folders. `PARTIAL`, `UNSUPPORTED` and `UNKNOWN` mean what they say.

The earlier research matrix is `docs/research/compatibility-matrix.md`. This one covers distribution and installation only.

<!-- matrix:begin -->
| Capability | GrokTitan provides | Terminal UI | Agents Window | Cloud Agents | Grok Bot |
|---|---|---|---|---|---|
| Root skill discovery | yes | **DOCUMENTED**<br>Reads ./.grok/skills (walked up to the repo root), ~/.grok/skills, ~/.agents/skills, plugin skills/, [skills] paths [tui-skills] | **DOCUMENTED**<br>Reads .agents/skills and .cursor/skills (project), ~/.agents/skills and ~/.cursor/skills (user) [aw-skills] | **DOCUMENTED**<br>Project skills committed to the repository are always available; ~/.agents/skills is not copied [aw-skills] | **UNKNOWN**<br>No skill-folder discovery is documented; skills are created in conversation [bot-skills] |
| Automatic invocation | yes | **DOCUMENTED**<br>Skills are offered to the model; disable-model-invocation defaults to false [tui-skills] | **DOCUMENTED**<br>The agent decides from the description. Same caveat [aw-skills] | **DOCUMENTED**<br>Same agent; not tested [cloud-faq] | **UNKNOWN**<br>Documented usage is asking for a skill by name [bot-skills] |
| Manual invocation (/titan-core) | yes | **DOCUMENTED**<br>User-invocable skills appear as /<skill-name> [tui-skills] | **DOCUMENTED**<br>Type / in Agent chat and pick the skill; attaches to one message [aw-skills] | **UNKNOWN**<br>Not documented for Cloud Agent runs [cloud-faq] | **DOCUMENTED**<br>Ask the Bot for a saved skill by name [bot-skills] |
| Specialist skill discovery (sibling folders) | yes | **DOCUMENTED**<br>Each folder with SKILL.md is its own skill [tui-skills] | **DOCUMENTED**<br>Recursive walk finds each SKILL.md. Same caveat [aw-skills] | **DOCUMENTED**<br>As for project skills. Same caveat [aw-skills] | **UNSUPPORTED**<br>Not provided: the Bot kit is separate text modules [bot-skills] |
| Cross-skill references (../sibling/...) | yes | **STATICALLY VALIDATED**<br>Sibling layout validated in packages and installs; no host has been observed resolving them [repo-tests] | **STATICALLY VALIDATED**<br>Same [repo-tests] | **STATICALLY VALIDATED**<br>Same, if the whole set is committed [repo-tests] | **UNSUPPORTED**<br>Not applicable: modules carry no file references [bot-skills] |
| Deterministic Python helpers | yes | **DOCUMENTED**<br>Skills may include scripts the agent runs through its tools; needs python3 on the machine [tui-skills] | **DOCUMENTED**<br>Scripts in scripts/ are documented; needs python3 [aw-skills] | **UNKNOWN**<br>Python in the cloud environment depends on its setup [cloud-faq] | **UNSUPPORTED**<br>Not provided: no scripts in the Bot kit [bot-skills] |
| Optional layout probe (Node + Playwright) | yes | **UNKNOWN**<br>Not checked [tui-skills] | **UNKNOWN**<br>Not checked [aw-skills] | **PARTIALLY SUPPORTED**<br>Cloud Agents have a desktop and browser; Node/Playwright presence depends on the environment [cloud-caps] | **UNSUPPORTED**<br>Not provided [bot-skills] |
| Native commands (/titan-eco, -balanced, -apex, -handoff) | yes (native plugin only) | **UNKNOWN**<br>Plugin commands are not described on the Terminal UI page [tui-skills] | **DOCUMENTED**<br>Plugins may include commands/*.md with name and description frontmatter; manifest validated statically [aw-plugin-ref] | **UNKNOWN**<br>Not documented [cloud-faq] | **UNSUPPORTED**<br>Not provided [bot-skills] |
| Hooks | no (evaluated, not shipped) | **DOCUMENTED**<br>Host supports hooks; TitanSkills ships none [tui-hooks] | **DOCUMENTED**<br>Host supports hooks; TitanSkills ships none [aw-plugin-ref] | **DOCUMENTED**<br>Host runs command hooks from the repository; TitanSkills ships none [cloud-faq] | **UNKNOWN**<br>Not documented [bot-skills] |
| Optional MCP integration | no (evaluated, not shipped) | **DOCUMENTED**<br>Host supports MCP servers; TitanSkills ships none [tui-settings] | **DOCUMENTED**<br>Host supports MCP; TitanSkills ships none [aw-plugins] | **DOCUMENTED**<br>Host supports HTTP and stdio MCP; TitanSkills ships none [cloud-caps] | **UNKNOWN**<br>Bot uses apps, not this mechanism [bot-bots] |
| Persistent project memory (opt-in file) | yes | **STATICALLY VALIDATED**<br>memory.py validated on fixtures; writing needs the user's agreement [repo-tests] | **STATICALLY VALIDATED**<br>Same [repo-tests] | **DOCUMENTED**<br>Same script; cloud environments are ephemeral, so commit the file if it should persist [cloud-faq] | **PARTIALLY SUPPORTED**<br>Handoff in the reply only; the Bot keeps its own memory, which TitanSkills does not touch [bot-bots] |
| Workflow templates | yes | **STATICALLY VALIDATED**<br>Example contracts validated by workflow.py [repo-tests] | **STATICALLY VALIDATED**<br>Same [repo-tests] | **STATICALLY VALIDATED**<br>Same [repo-tests] | **PARTIALLY SUPPORTED**<br>The workflow module is pasted text; contracts are not importable [bot-skills] |
| Skills inside Cloud Agents | yes (repository bundle) | **UNSUPPORTED**<br>Not applicable [cloud-faq] | **UNSUPPORTED**<br>Not applicable [cloud-faq] | **DOCUMENTED**<br>Repository skills are available; synced ~/.cursor/skills reach your own agents; marketplace plugins from GitHub marketplaces install at agent start. Nothing here has been run [aw-skills] | **UNSUPPORTED**<br>Not applicable [cloud-faq] |
| Bot reusable skills | yes (text kit) | **UNSUPPORTED**<br>Not applicable [bot-skills] | **UNSUPPORTED**<br>Not applicable [bot-skills] | **UNSUPPORTED**<br>Not applicable [bot-skills] | **DOCUMENTED**<br>A Bot saves a skill from written instructions or a completed task; the kit is validated statically, not tried [bot-skills] |
| Bot sharing (templates) | no (nothing published) | **UNSUPPORTED**<br>Not applicable [bot-bots] | **UNSUPPORTED**<br>Not applicable [bot-bots] | **UNSUPPORTED**<br>Not applicable [bot-bots] | **DOCUMENTED**<br>A template shares identity, description, skills and routines through a public link; TitanSkills has published none [bot-bots] |
| Bot to Build delegation | partly (handoff template) | **UNSUPPORTED**<br>Not applicable [bot-apps] | **UNSUPPORTED**<br>Not applicable [bot-apps] | **UNSUPPORTED**<br>Not applicable [bot-apps] | **DOCUMENTED**<br>The Bot hands app builds to Cloud Agents [bot-apps] |
| Runtime usage measurements | no (not implemented) | **UNKNOWN**<br>No documented per-run usage output [tui-settings] | **DOCUMENTED**<br>TypeScript SDK reports token usage per run and billed usage; needs an API key; not used here [sdk-ts] | **DOCUMENTED**<br>SDK cloud runtime reports usage; not used here [sdk-ts] | **UNKNOWN**<br>No documented per-run usage output [bot-bots] |

Sources (inspected 2026-12-16):

- `agent-plugins`: https://agent-plugins.org/plugin-authors/manifest
- `aw-plugin-ref`: https://docs.grok.com/build/agents-window/reference/plugins
- `aw-plugins`: https://docs.grok.com/build/agents-window/plugins
- `aw-skills`: https://docs.grok.com/build/agents-window/skills
- `bot-apps`: https://docs.grok.com/grok-bot/apps
- `bot-bots`: https://docs.grok.com/grok-bot/bots
- `bot-skills`: https://docs.grok.com/grok-bot/skills-routines-and-automations
- `cloud-caps`: https://docs.grok.com/build/agents-window/cloud-agent/capabilities
- `cloud-faq`: https://docs.grok.com/build/agents-window/help/ai-features/cloud-agents
- `repo-tests`: tests/test_titan_connect.py (synthetic, no Grok host)
- `sdk-ts`: https://docs.grok.com/build/agents-window/sdk/typescript
- `tui-hooks`: https://docs.grok.com/build/features/hooks
- `tui-settings`: https://docs.grok.com/build/settings/reference
- `tui-skills`: https://docs.grok.com/build/features/skills-plugins-marketplaces
<!-- matrix:end -->
