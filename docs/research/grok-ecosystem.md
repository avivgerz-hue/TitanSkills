# Grok ecosystem research: Grok Build and Grok Bot extension surfaces

- **Date inspected:** 2026-12-16
- **Method:** Read the official documentation as Markdown (`<page>.md`) from
  `https://docs.grok.com`. The index is `https://docs.grok.com/llms.txt`. `docs.x.ai`
  serves the same content: its `llms.txt` is byte-identical.
- **Runtime verification:** **None.** No Grok Build or Grok Bot session was run during
  this milestone, because of the request budget and because no credentials were
  available. Every claim below is **documented support**, not observed behaviour.
- **Access notes:** `grok.com/builders`, `docs.grok.com`, `docs.x.ai` and
  `agentskills.io` were reachable. `x.ai` returned HTTP 403 to automated
  fetching and was not used as a source.

Confidence levels:

- **High:** stated explicitly on a dedicated reference page.
- **Medium:** stated in passing, or one page contradicts another.
- **Low:** inferred.

---

## 1. Product landscape (as documented)

| Product | What it is | Source |
|---|---|---|
| **Grok Build: Terminal UI (TUI)** | The `grok` CLI. It runs interactively, headlessly (`grok -p`) or as an ACP agent (`grok agent stdio`). Configuration lives in `~/.grok/` and `./.grok/`. | `/build/overview.md`, `/build/cli/headless-scripting.md` |
| **Grok Build: Agents Window** | A desktop editor and agent app. Its configuration directories are named `.cursor/` (for example `.cursor/skills/`, `.cursor/hooks.json`, `.cursor-plugin/plugin.json`), and its SDK package is `@cursor/sdk`. | `/build/agents-window/skills.md`, `/build/agents-window/evals.md` |
| **Grok Build: Cloud Agents** | Agents that run in hosted VMs (or on self-hosted workers), started from the Agents Window, the API or automations. | `/build/agents-window/cloud-agent.md` |
| **Grok Bot** | "An AI teammate with a computer": a persistent cloud computer with a browser, a command line and a filesystem, plus apps (plugins/MCP), memory, skills, routines and approvals. | `/grok-bot/how-grok-bot-works.md`, `/grok-bot/computer-and-apps.md` |

> **Key discovery:** "Grok Build" is **two surfaces with different extension
> formats**: the TUI (`.grok/`, PascalCase hooks) and the Agents Window (`.cursor/`,
> camelCase hooks). The docs say so outright: "a hook written for one surface does not run on the other
> as-is" (`/build/agents-window/hooks.md`, section "How hooks differ on the two
> surfaces"). TitanSkills must treat them as separate integration targets.

---

## 2. Grok Build: Agent Skills

### 2.1 Discovery locations

| Surface | Project | User | Source | Confidence |
|---|---|---|---|---|
| TUI | `./.grok/skills/` (walked up to repo root), enabled plugins' `skills/`, `[skills] paths` in `~/.grok/config.toml` | `~/.grok/skills/`, `~/.agents/skills/` | `/build/features/skills-plugins-marketplaces.md` ("Skills", "Agents.md compatibility") | High |
| Agents Window | `.agents/skills/`, `.cursor/skills/` (also nested inside subdirectories; recursive walk) | `~/.agents/skills/`, `~/.cursor/skills/` | `/build/agents-window/skills.md` ("Skill directories") | High |
| Agents Window (compat) | `.claude/skills/`, `.codex/skills/` | `~/.claude/skills/`, `~/.codex/skills/` | same page | High |
| TUI (compat) | Says it "automatically reads Claude Code marketplaces, plugins, skills, …" | — | `/build/features/skills-plugins-marketplaces.md` ("Claude Code compatibility") | Medium: no exact paths given |

**Shared location.** The Agents Window page says `~/.agents/skills/` "is the only
directory both surfaces read". The TUI page's Claude Code compatibility
statement suggests `.claude/skills/` may also be read by both. **The two pages are
inconsistent about the project level. Treat `~/.agents/skills/` (user level) as the
only documented common location until a runtime check is done.**

**Cloud Agents:** project skills in the repository's `.cursor/skills/` reach Cloud
Agents. `~/.cursor/skills/` reaches them only if the user turns on **Sync Skills for Cloud
Agents**. `~/.agents/skills/` is **not** copied to Cloud Agents. Automations load only
repository skills (`/build/agents-window/skills.md`, "Use personal skills with Cloud
Agents"). Confidence: high.

### 2.2 `SKILL.md` frontmatter

| Field | Agent Skills spec | Grok TUI | Grok Agents Window |
|---|---|---|---|
| `name` | Required, ≤64 chars, `[a-z0-9-]`, matches the directory | Optional; the directory name is used if omitted | Required; must match the folder |
| `description` | Required, ≤1024 chars | Optional; the first paragraph is used if omitted | Required; skills without it trigger a warning in Cloud Agents |
| `license`, `compatibility` | Optional | "accepts … and does not apply them" | Not listed |
| `metadata` | Optional string map | `author`, `short-description` are shown in the UI | Arbitrary map |
| `allowed-tools` | Experimental | "Does not grant or restrict tools" | Not listed |
| `paths` | — (unknown to spec validators) | Gitignore globs; the skill is hidden until a matching file is touched | Glob scoping |
| `disable-model-invocation` | — | Slash command only | Explicit invocation only |
| `user-invocable`, `when-to-use`, `argument-hint` | — | Supported | Not listed |
| `icon`, `color` | — | — | Custom Mode badge |

Sources: `https://agentskills.io/specification.md`,
`/build/features/skills-plugins-marketplaces.md`, `/build/agents-window/skills.md`.
Confidence: high.

**Implication:** a skill with only spec fields (`name`, `description`,
`license`, `compatibility`, `metadata`) is valid on both surfaces and in the
reference validator. The official `skills-ref` validator **rejects**
unknown fields such as `paths` (see `skills-ref/src/skills_ref/validator.py`,
`ALLOWED_FIELDS`). So Grok-specific fields cost portability.

### 2.3 Activation

- **Automatic:** "The agent is presented with available skills and decides when
  they are relevant based on context" (Agents Window). The TUI uses `description` and
  `when-to-use`. Confidence: high (documented). Reliability: **unknown**, and
  independent evidence shows agents sometimes fail to load relevant skills (see
  `evidence-and-methodology.md`, Vercel eval).
- **Explicit:** `/skill-name` in both surfaces. In the Agents Window an explicit invocation
  "attaches to one message"; a skill used as a **Custom Mode** (`Alt+Enter`) stays in
  context for the whole session. Confidence: high.
- **Scoped:** `paths` globs, or skills placed in a nested project `.cursor/skills/`.

### 2.4 Scripts and progressive disclosure

Both the spec and the Agents Window docs support `scripts/`, `references/` and `assets/`,
loaded on demand. The agent runs scripts with its normal tools, so running them is subject to the
normal permission and sandbox rules. Nothing auto-executes when a skill loads.
Confidence: high.

## 3. Grok Build: other extension mechanisms

| Mechanism | TUI | Agents Window | Source | Confidence |
|---|---|---|---|---|
| Instruction files | `AGENTS.md`, `Agents.md`, `AGENT.md`, `CLAUDE.md`, `CLAUDE.local.md`, `.grok/rules/*.md`, walked from the repo root to cwd, **loaded in full, no size cap**. `grok inspect` lists files with approximate token counts. | Rules (`.mdc`, with `alwaysApply`/globs) | `/build/features/project-rules.md`, `/build/agents-window/rules.md` | High |
| Hooks | JSON in `~/.grok/hooks/*.json` and `.grok/hooks/*.json` (project hooks need `/hooks-trust`). PascalCase events: `SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PostToolUse`, `PostToolUseFailure`, `PermissionDenied`, `Stop`, `StopFailure`, `SubagentStart/Stop`, `PreCompact/PostCompact`, `Notification`, `SessionEnd`. Fail-open unless `failClosed: true`. | `.cursor/hooks.json` (`"version": 1`), camelCase events. `additional_context` can inject context (for example from `sessionStart` and `postToolUse`). Cloud Agents run **project** command hooks but **not** `sessionStart`. | `/build/features/hooks.md`, `/build/agents-window/hooks.md` | High |
| Plugins | Loaded from `./.grok/plugins/`, `~/.grok/plugins/`, marketplaces, `--plugin-dir`. Plugin hooks get `GROK_PLUGIN_ROOT`. Exact TUI manifest format **not documented** on the pages read. | Two formats: Agent Plugins (`plugin.json` at the root: skills + MCP) and Grok Build plugins (`.cursor-plugin/plugin.json`: rules, skills, agents, commands, hooks, MCP, variables). GitHub import needs `.cursor-plugin/marketplace.json`. | `/build/features/skills-plugins-marketplaces.md`, `/build/agents-window/reference/plugins.md` | High (AW); Low (TUI manifest) |
| Subagents | `general-purpose`, `explore` (read-only), `plan`. Custom types in `.grok/agents/`; personas in `.grok/personas/*.toml`. | Custom subagents (`/create-subagent`) | `/build/features/subagents.md`, `/build/agents-window/subagents.md` | High |
| Workflows | JS modules in `.grok/workflows/<name>.js` using `host.agent()`, with an `--agent-budget` cap (1–1024) | — | `/build/features/workflows.md` | High |
| MCP | `grok mcp add`, `[mcp_servers]` in `config.toml`, project scope `.grok/config.toml`. Also reads `.mcp.json`, `.cursor/mcp.json`, `~/.claude.json`. | `.cursor/mcp.json`, install links | `/build/features/mcp-servers.md` | High |
| Permissions | Modes Ask / Auto (classifier) / Always-approve. Allow/deny rules in `~/.grok/config.toml`; deny wins. | Run modes | `/build/features/permissions.md` | High |
| Sandbox | Off by default. Profiles `workspace`, `devbox`, `read-only`, `strict` (Landlock/Seatbelt). Built-ins do not protect `~/.ssh`. | Separate sandbox config | `/build/features/sandbox.md` | High |
| Headless | `grok -p`, `--output-format plain/json/streaming-json`, `--always-approve`, `--no-auto-update`; ACP via `grok agent stdio` | SDK (`@cursor/sdk`, TS and Python) | `/build/cli/headless-scripting.md`, `/build/agents-window/evals.md` | High |

### 3.1 Measuring usage

| Measurement | Availability | Source | Confidence |
|---|---|---|---|
| Per-run tokens (input, output, cache read/write, reasoning) | **Yes, through the SDK:** `run.usage` / `result.usage` (`TokenUsage`), `undefined` when the runtime doesn't report it. `Agent.getUsage()` gives billed usage and dollar cost (local agents need usage access enabled). | `/build/agents-window/sdk/typescript.md` ("Token usage") | High |
| Duration, model, git result | SDK `RunResult` (`durationMs`, model, git) | `/build/agents-window/evals.md` | High |
| Tool-call transcript | SDK `run.stream()` typed events (`tool_call` start/complete); TUI `--output-format streaming-json` | same, plus headless page | High (SDK); Medium (the TUI JSON schema was not inspected) |
| Interactive usage | TUI `/usage` (credits), status-line `context` % and cost | `/build/overview.md`, `/build/features/status-line.md` | High |
| Plan usage pools | Weekly pool (X Subscription) or monthly pools (legacy) on the dashboard | `/build/agents-window/help/models-and-usage/usage-limits.md` | High |
| SDK runs count against usage | "SDK runs follow the same pricing, request pools…" | `/build/agents-window/evals.md` | High |

## 4. Grok Bot

| Topic | Documented behaviour | Source | Confidence |
|---|---|---|---|
| Skills | "A reusable set of instructions for how to do a task". Created **conversationally** ("Save the process we just used as a skill…") or by **Teach a task** demonstration (up to 10 min of screen recording). Private skills form one library shared by all of a user's Bots; teams can publish them. | `/grok-bot/skills-routines-and-automations.md` | High |
| Skill file format | **Not documented.** No page states that Grok Bot reads `SKILL.md` folders from disk or accepts an uploaded skill directory. | all `/grok-bot/*` pages read (searched for "SKILL") | High that it is undocumented |
| Packaged skills | "Use **Connect apps** … to discover and install supported apps and packaged skills". Plugins can contain "an MCP server and skills" (tinkabot). The MCP page: MCP prompts aren't exposed; "Package reusable instructions as plugin skills instead." | `/grok-bot/skills-routines-and-automations.md`, `/grok-bot/how-grok-bot-works.md`, `/grok-bot/mcp.md` | Medium: the plugin skill format is not specified |
| Activation | "To use a skill, ask the Bot for it by name". Descriptions are used by "teammates and their Bots … to decide when it applies". | same | Medium |
| Computer | A persistent cloud computer (browser, command line, filesystem) **shared by all of a user's Bots**; screens are "not separate security boundaries". `node_modules` and venvs are not persisted. | `/grok-bot/computer-and-apps.md` | High |
| Script execution | Has a command line, and every command goes through Auto Review approval cards. | `/grok-bot/how-grok-bot-works.md`, `/grok-bot/approvals-security-and-privacy.md` | High |
| Routines | Schedule or event triggers (Slack, GitHub, webhook…); run in the cloud; each run spends usage. | `/grok-bot/skills-routines-and-automations.md`, `/grok-bot/routine-triggers.md` | High |
| Delegation to Grok Build | Apps "are built by Cloud Agents in Grok Build: … your Bot delegates the build". Bots "can also hand coding work to Grok Build cloud agents". Admins can disable delegation. | `/grok-bot/apps.md`, `/grok-bot/how-grok-bot-works.md` | High |
| Influence on delegated Cloud Agents | **Not documented.** Cloud Agents load repository `.cursor/skills/` and `.cursor/hooks.json`. Nothing says a Bot skill is forwarded. | inference from the Cloud Agent and Bot pages | Low |
| Memory | Per-Bot memory (preferences, rules, dated work log) plus shared user facts. The Bot decides what to remember. | `/grok-bot/how-grok-bot-works.md` | High |
| Security | Only the user's own messages count as instructions; Auto Review; "Ask first" custom rules; Vault/Secure Form keep credentials from the model. | `/grok-bot/how-grok-bot-works.md` | High |
| Usage measurement | Reported as aggregate "Grok Bot usage"; "Grok Bot does not show the underlying model for a request". No per-run token API is documented. Developer mode shows MCP calls and **skill loads** in logs. | `/grok-bot/faq.md`, `/grok-bot/mcp.md` | High |

## 5. Answers to the critical questions

1. **What can be shared between Build and Bot?** *Content*: methodology text,
   checklists, reference material and output templates. Not a single installable
   artifact. Build reads `SKILL.md` folders; Bot's skill storage format is
   undocumented.
2. **What needs separate implementations?** Installation and packaging for each
   surface (TUI, Agents Window, Cloud Agents, Bot), hooks (TUI and Agents Window
   formats differ), and anything that relies on scripts persisting on the Bot
   computer.
3. **Same `SKILL.md` format?** Build: yes (Agent Skills standard plus extensions). Bot:
   the route is to paste or upload instructions and let the Bot save
   them as a skill, or to package them as a plugin skill.
4. **Can a Bot skill influence delegated Cloud Agents?** **Not documented.** The
   documented path is to put the skill in the target repository's `.cursor/skills/`
   (or the user's synced `~/.cursor/skills/`), which Cloud Agents load directly.
5. **Deterministic helper scripts?** Yes on Build (skill `scripts/`, run through the agent's
   shell, subject to permissions). On Bot, possible through its command line, but
   approval-gated and persistence-limited.
6. **Automatic or explicit activation?** Both are documented on Build (model-chosen
   based on `description`; `/name`; Custom Mode for the whole session). Bot: by name, with
   the description used for applicability.
7. **What is possible through instructions alone?** Proportionate planning, search-first
   discovery, bounded output requests, stopping conditions, completion reporting and
   reuse of established facts. All of these are advisory: the model may ignore them.
8. **What needs hooks or tools?** Enforced output compression (as RTK and context-mode
   do), always-on context injection (`sessionStart`, which Cloud Agents don't run),
   blocking unsafe commands, automatic post-edit design checks, and measurement.
9. **Can usage be measured?** On Build, through the SDK: yes (tokens, duration, tool events,
   billed cost). Interactively only coarsely (`/usage`, dashboard). On Bot: aggregate
   only. The underlying model is not shown.
10. **What can't be implemented reliably?** Guaranteed skill activation; changing
    model reasoning or inference settings; per-run token accounting on Bot; making
    the same artifact work identically across TUI, Agents Window and Bot; and a
    hook-based design that also works in Cloud Agents at session start.

## 6. Open items that need runtime verification (no Grok requests spent yet)

1. Does the TUI load project `.claude/skills/` and `.agents/skills/`? (`grok inspect`
   may answer this without a model request.)
2. Does the TUI accept spec-only frontmatter with no warnings? (Expected yes.)
3. How does the Agents Window behave with `metadata` maps containing non-string values?
4. How is a Grok Bot skill created from a provided `SKILL.md`: paste, upload or plugin?
5. Does a Bot-delegated Cloud Agent load the repository's `.cursor/skills/`?
6. The schema of the TUI `--output-format json` result: does it include token usage?
