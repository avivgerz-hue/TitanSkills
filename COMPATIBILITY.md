# Compatibility

Last reviewed: 2026-12-17. Full research: [docs/research/compatibility-matrix.md](docs/research/compatibility-matrix.md).

"Documented" means the official Grok docs describe the behaviour.

| Surface | TitanSkills status | Basis |
|---|---|---|
| Grok Build: Terminal UI | **Planned primary target.** The skill folder format is documented as supported (`.grok/skills/`, `~/.agents/skills/`). | `/build/features/skills-plugins-marketplaces.md` |
| Grok Build: Agents Window | **Planned primary target.** Documented as supported (`.agents/skills/`, `.cursor/skills/`, `~/.agents/skills/`). | `/build/agents-window/skills.md` |
| Grok Build: Cloud Agents | **Planned.** Documented route: commit to the repository's `.cursor/skills/`. `~/.agents/skills/` is not synced. | same |
| Grok Bot | **Bot kit.** Bot skills are documented as created in conversation or by demonstration; no `SKILL.md` import format is documented. | `/grok-bot/skills-routines-and-automations.md` |
| Other Agent Skills clients | Likely compatible, because frontmatter is spec-only. | agentskills.io specification |

| Feature | Status |
|---|---|
| Titan Core skill (loop, routing, profiles, quality governor, recovery, platform degradation, completion statuses) | Implemented (M02) |
| Deterministic tools (registry validator, router, context audit, record validator) | Implemented and unit-tested; run locally with Python 3.10+ |
| Titan Design skill (`skills/titan-design/`, a separate folder; install alongside Core) | Implemented (M03), experimental |
| Design scripts `contrast.py`, `design.py` | Implemented and unit-tested; Python 3.10+ standard library, no network |
| Layout probe `layout_probe.mjs` (rendered overflow, broken images, names, small targets/text, console errors) | Optional. Needs Node and Playwright. Loads only local files and localhost. Exits 3 "unavailable" without Playwright |
| Screenshot-based visual critique | Not provided by TitanSkills; only possible where the host supplies screenshots. Otherwise reported as unsupported |
| Titan Engineering, Verify, Research and Product skills (`skills/titan-engineering/`, `titan-verify/`, `titan-research/`, `titan-product/`; separate folders installed next to Core) | Implemented (M04). |
| `artifacts.py` (acceptance, evidence, ADR, debugging, research, product-brief validators) and `repo_inventory.py` | Implemented and unit-tested on Python 3.11–3.13; standard library, no network, no writes, no execution |
| Titan Research external lookups | Depend on the host's own web tools and the user's permissions; TitanSkills makes no network calls. Without them, local sources only, reported as such |
| Engineering benchmarks `eng-a` … `eng-h` | Fixtures and frozen acceptance suites built and self-checked |
| Titan Flux, Memory and Workflow skills (`skills/titan-flux/`, `titan-memory/`, `titan-workflow/`) | Implemented (M05). Memory writes only with the user's agreement; on Grok Bot it does not use the Bot's own memory. |
| `compact_output.py`, `memory.py`, `workflow.py`, `tools/context_plan.py` | Implemented and unit-tested on Python 3.11–3.13; standard library, no network, no execution of what they read; only `memory.py` reads `.git` files, directly |
| Context figures | Static estimates (characters / 4) of planned loading; no Grok tokenizer or provider usage data |
| Titan Connect: `tools/package.py`, `install.py`, `doctor.py`; native plugin, portable plugin, marketplace layout, Bot kit | Implemented (M06) and tested on synthetic folders (Python 3.11-3.13, Linux). Per-surface status: [docs/compatibility-matrix.md](docs/compatibility-matrix.md). Marketplace submission is not done |
| Installer | Implemented (M06); static validation only; plan-first, manifest-tracked, no network |
| Hooks | Evaluated in M06, not shipped; not planned before P2. Formats differ between surfaces and Cloud Agents skip `sessionStart` |
| Per-run token measurement | Available through the Grok Build SDK (documented); unavailable on Grok Bot |
| Browser and screenshots (for visual checks) | Documented for Agents Window and Cloud Agents; unknown for the TUI; Bot browser documented, screenshots unknown. Without them, visual checks are reported unsupported, with a fallback. See [docs/platform-capabilities.md](docs/platform-capabilities.md) |
| Operating systems | Python 3.11, 3.12, 3.13. Path rules (no drive letters, backslashes, `..`; case-collision checks in packages) are written for Linux, macOS and Windows. Process-group cleanup of timed-out runs is POSIX only |
| Interaction and layout probes (`interaction_probe.mjs`, `layout_probe.mjs`) | Optional; need Node and Playwright with Chromium, which TitanSkills never installs. Without them the checks report "unavailable" and nothing is claimed |
| Website (`tools/titan_site.py`) | Implemented (M13); builds and checks locally. Published on GitHub Pages |
| Release tooling (`tools/release.py`, version `0.12.0-preview.1`) | Implemented (M12). Builds reproducible zips, checksums and a manifest; artifacts are **unsigned**; nothing is published. |
| Windows and macOS names | Static checks only: names Windows cannot create and names differing only by case are rejected in packages and treated as installer conflicts |
