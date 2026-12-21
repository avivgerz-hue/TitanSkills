# DRAFT: release announcement (not published)

> Draft. Replace `<website address>` only after a deployment exists; otherwise link the repository. Re-check every number on the day.

## TitanSkills 0.12.0-preview.1: a technical preview of nine Agent Skills for Grok Build and Grok Bot

TitanSkills is an independent, MIT-licensed set of nine Agent Skills: a Core router and eight specialists for design, engineering, verification, research, product, context, memory and workflow. It gives the agent you already use structured methods, deterministic local checks and an honest way to report what it verified. It does not change the model.

**What is in the preview**

* Nine skills in the documented `SKILL.md` format, with lean entry files and references loaded on demand.
* Deterministic helpers (Python standard library, no network): task routing, context planning, WCAG contrast, repository maps, artifact validators, evidence freshness.
* A preview-first installer that writes nothing without `--apply`, a read-only doctor, and clean uninstall.
* Five reproducible distributions with SHA-256 checksums. They are **unsigned**.
* A Grok Bot text kit: written briefs a Bot can save as skills.
* A static website generated from the repository's own records, with a routing playground, a contrast lab that runs in your browser and a context lab.

**Try it**

Read the getting-started guide in the repository, preview an install, and run the doctor. Everything is reversible.

**Help wanted:** a first live load in Grok Build, Windows and macOS runs, and blinded benchmark runs with imported evidence. See CONTRIBUTING.md.

Independent community project. Not affiliated with, endorsed by or supported by xAI or SpaceXSI.

Repository: https://github.com/avivgerz-hue/TitanSkills
