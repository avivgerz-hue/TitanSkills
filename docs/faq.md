# FAQ

Answers use what this repository actually shows.

**Is TitanSkills a new AI model?** No. It is Markdown instructions (Agent Skills) and small local Python tools. The model is whatever Grok runs.

**Does it change Grok's underlying model or reasoning?** No. Profiles (ECO, BALANCED, APEX) are policies for how the agent works. They do not select a model, a reasoning effort or a provider setting.

**Is it an official Grok or xAI product?** No. It is an independent community project, not affiliated with, endorsed by or supported by xAI or SpaceXSI.

**Does it require an API key or a paid subscription?** TitanSkills itself needs neither and never asks for credentials. Using Grok Build or Grok Bot is governed by xAI's own terms and plans.

**Does it bypass usage limits or give access to features I don't have?** No, and it must not. It never touches accounts, limits or entitlements.

**Can it reduce my actual usage?** Not shown. Context numbers are estimates of how much text a route asks a host to load (characters / 4). Provider usage may differ, and fewer tokens does not automatically mean fewer requests or lower cost. ECO does not promise savings.

**Does it work with Grok Bot?** Partly, and differently. Bot has no documented `SKILL.md` import, so TitanSkills supplies a text kit you paste. No deterministic scripts, no automatic persistence promise, and no automatic transfer to Cloud Agents ([Grok Bot](installation/grok-bot.md)).

**Does it install automatically?** No. The installer previews by default and writes only with `--apply`. It never edits Grok's configuration.

**Can I use only Titan Design?** Yes: `--skills titan-design`. Each specialist skill works alone ([getting started](getting-started.md)).

**Does it collect telemetry or make network requests?** No. The tools use the Python standard library and make no network calls. The test suite checks this for the tools. Optional browser probes open only local pages.

**Does it execute untrusted code safely?** No sandbox exists. The framework does not run candidate code unless you pass `--candidate-code-acknowledged`, and that flag is an acknowledgement, not isolation. A reduced environment, a timeout and an output bound are not security boundaries. Prefer non-executing checks for anything you did not write ([security audit](security-audit.md)).

**Is it independently security audited?** No. [docs/security-audit.md](security-audit.md) is an internal review by the project's own development process. Secret detection is heuristic and the installer is not a filesystem transaction.

**Are the downloads signed?** No. Release files are unsigned and carry checksums only. A checksum shows the bytes match a value you trust; it does not show who made them ([provenance](provenance.md)).

**Does it support Windows and macOS?** The installer prints commands for your platform: `python` on Windows, `python3` elsewhere.

**Is there a CI badge?** No. The GitHub Actions workflow exists, but no remote run has produced a result (the jobs did not start). Local equivalents (`python3 tools/clean_clone.py`) are not a remote CI result.

**Where do I report a problem?** A bug or install problem: open an issue (templates in `.github/ISSUE_TEMPLATE/`). A security problem: follow [SECURITY.md](../SECURITY.md); do not post it publicly.
