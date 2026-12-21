# Launch checklist

What is done for a public launch of 0.12.1-preview.1 and what still needs a person with authority to act. Spending limit: zero.

## Done locally (Milestone 13)

| Item | Evidence |
|---|---|
| Static website generated from canonical sources | `python3 tools/titan_site.py check`; [website.md](website.md); ADR-050 |
| Site privacy: CSP with `connect-src 'none'`, no trackers, cookies, remote fonts or external requests | Static check and `tests/test_titan_launch.py`; one Playwright run in a local Chromium captured no outside requests |
| Contrast lab parity with `contrast.py` | Page-load self-check and `website/tests/contrast_parity.mjs` in tests |
| Layout at 360, 390, 768, 1024, 1440 px; keyboard and no-JavaScript journeys | Manual Playwright run, recorded in [website.md](website.md) (not automated: IR-36) |
| Brand assets and guidelines | `website/src/brand/`, [brand-guidelines.md](brand-guidelines.md) |
| Release artifacts build, verify and reproduce locally | `python3 tools/release.py rehearse` |
| Site check in CI configuration and in the fresh-clone run | `.github/workflows/ci.yml`, `tools/clean_clone.py` step `website` |
| Launch drafts | [launch/](launch/README.md): announcement, posts, repository metadata, Builders application |

## Needs authorisation (not done)

| Item | Who | Notes |
|---|---|---|
| Push the milestone commit and merge it | Maintainer | Every push needs an explicit instruction |
| Remote CI result | Account owner | Recorded runs did not start (account billing, IR-28); no remote pass is claimed |
| Deploy the website and set `base_url` | Repository owner | Options and steps in [website-deployment.md](website-deployment.md) (IR-35) |
| Publish a release, tag, upload artifacts | Maintainer | Artifacts are unsigned (IR-32); see [release-process.md](release-process.md) |
| Repository description, topics, website field | Repository owner | Draft in [launch/repository-metadata.md](launch/repository-metadata.md) |
| Enable private vulnerability reporting | Repository owner | IR-34 |
| Post the announcement and social posts | Maintainer | Drafts only; re-check every figure on the day |
| Apply to Grok for Builders | Maintainer, signed in | Draft only; the form was not seen ([launch/builders-application.md](launch/builders-application.md)) |

## Still open regardless of launch

Live Grok loading (no host observed), benchmarks against an agent (IR-24), APEX routes over their context targets (IR-03), Windows and macOS (IR-31). A launch changes none of these; the site shows each of them.
