# Third-party licensing review

Checked on 2026-12-16 by reading the license files at the inspected commits (see
`competitive-analysis.md`). **This is not legal advice.** If anything is ever
reused, re-check the license at the exact commit being copied.

**Current status: TitanSkills contains no third-party code or text.** All files
are original. Ideas, methods and facts learned from other projects are cited, not
copied.

| Project | License found | Notes | Reuse policy for TitanSkills |
|---|---|---|---|
| obra/superpowers | MIT (root `LICENSE`, © 2025 Jesse Vincent) | — | Allowed with copyright and license notice. Currently not reused. |
| mattpocock/skills | MIT (© 2026 Matt Pocock) | — | Allowed with notice. Not reused. |
| anthropics/skills | Apache-2.0 **per skill folder** (`skills/*/LICENSE.txt`); **no root LICENSE**; README "demonstration and educational purposes" disclaimer | Each folder must be checked individually | Allowed per folder with the license text, NOTICE handling and a change statement. Not reused. |
| vercel-labs/agent-skills | README says MIT; several `SKILL.md` declare `license: MIT`; **no root LICENSE file** | Ambiguous for files without a declaration | **Do not copy** until a license file exists or the owner clarifies. |
| pbakaus/impeccable | Apache-2.0; `NOTICE.md` lists MIT-derived references and OFL-1.1 fonts | Mixed licenses inside | Allowed with Apache obligations, and carry the NOTICE. Not reused. |
| nextlevelbuilder/ui-ux-pro-max-skill | MIT (© 2024 Next Level Builder) | Data has its own provenance and font-license files | Check `data-provenance.json` before reusing any data. Not reused. |
| rtk-ai/rtk | Apache-2.0 (CLI source) + **BUSL-1.1** (engine crate in binaries) | BUSL is not open source | **Do not vendor or bundle.** Citing it is fine. |
| mksglu/context-mode | **Elastic License 2.0** (source-available) | Restricts managed-service use and license-key circumvention | **Do not copy code.** Methodology ideas are cited only. |
| agentskills/agentskills | Apache-2.0 | Includes `skills-ref` | Spec facts are used; our validator is an independent implementation. |

## Rules adopted (also in `AGENTS.md` and `CONTRIBUTING.md`)

1. Never paste third-party text or code without first recording it in
   `THIRD_PARTY_NOTICES.md` with its source URL, commit, license and changes.
2. Copyleft, source-available (ELv2, BUSL) and unlicensed material is never copied.
3. Paraphrasing a whole document closely counts as copying. Write from first principles
   and cite.
4. Fonts, images and datasets carry their own licenses. Check each asset.
