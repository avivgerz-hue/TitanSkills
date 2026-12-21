# The TitanSkills website

The public website is a static site generated from this repository by `tools/titan_site.py` (standard library only). It is not deployed anywhere yet: see [website-deployment.md](website-deployment.md) and [launch-checklist.md](launch-checklist.md). Design rules are in [brand-guidelines.md](brand-guidelines.md).

## Commands

```bash
python3 tools/titan_site.py build
python3 tools/titan_site.py build --out ./groktitan-site
python3 tools/titan_site.py check
python3 tools/titan_site.py check --json
```

`build` writes to `website/dist/` (ignored by git). It refuses a non-empty folder it did not create, so it cannot overwrite your files. `check` builds into a temporary folder and validates it; tests and `tools/clean_clone.py` run it. The tool never opens a socket. Open `website/dist/index.html` directly, or preview over HTTP with the standard library, bound to the loopback address:

```bash
python3 -m http.server 8137 --bind 127.0.0.1 --directory website/dist
```

Then open `http://127.0.0.1:8137/`. Stop it with Ctrl+C.

## Where every figure comes from

Nothing on the site is typed twice. The generator refuses to build when `docs/website-data.json` differs from what `tools/website_data.py` would write.

| Page | Content | Source (computed at build time) |
|---|---|---|
| Home | Version, independence statement, profiles, capability index, route monitor, at-a-glance counts, request anatomy, installer replay | `docs/website-data.json`, `distribution/guide.json`, `tools/context_plan.py` over `benchmarks/context/routes.json`; the anatomy runs `tools/route.py` and `tools/context_plan.py` on four sample tasks; the replay and the "files in a full install" count are captured as below |
| How to use | One-minute path, prerequisites, environments, installer session, 15 example requests, profiles, local demos, update and removal | `docs/getting-started.md`, `docs/examples.md` (tables parsed), `distribution/guide.json`; the session is real output of `tools/install.py` (plan, install, uninstall) and `tools/doctor.py` run in process in a temporary folder at build time, with that folder shown as `~/my-project` |
| Capabilities | Nine skills, modes, helper scripts, architecture, advanced mechanisms | `skills/titan-core/registry.json`, each skill's `scripts/` docstrings |
| Playground: routing | 153 distinct results for 16 categories × 3 complexities × 2 risks × 2 quality bars | `tools/route.py` (`route`, `phase_plan`) and `tools/context_plan.py`, run in process. Precomputed |
| Playground: contrast | WCAG contrast ratio and thresholds | `website/src/contrast.js`, a browser port of `skills/titan-design/scripts/contrast.py`. Runs in the browser |
| Playground: patterns | Pattern and failure-mode selection per tag and risk | `skills/titan-engineering/scripts/patterns.py`. Precomputed |
| Context lab | Per-route estimates, targets, attribution, phases | `tools/context_plan.py`, `benchmarks/context/thresholds.json`, `benchmarks/context/baseline-m08.json` |
| Install | Environment panels, guide commands, command builder, Bot kit | `distribution/guide.json`, fenced `bash` blocks of `docs/installation/*.md` (verbatim), `tools/install.py` scopes, `tools/package.py` |
| Evidence | Claims, categories A–F, compatibility, benchmarks, open questions | `docs/claims-registry.json`, `docs/evaluation-framework.md`, `distribution/compat.json`, `benchmarks/suites/catalog.json`, `docs/improvement-register.json` |
| Releases | Artifacts, sizes, SHA-256, signing status, changelog | `tools/release.py` `build` and `verify` into a temporary folder, `CHANGELOG.md` |
| Docs | 52 pages and local search | Curated Markdown under `docs/`, rendered by `tools/site_md.py` |

The test count on the Evidence page is the number of test methods defined in `tests/` (a static count of source), not a run result.

## Demonstrations: real or precomputed

* **Real in the browser:** the contrast lab. On every load it recomputes 12 reference pairs that `contrast.py` computed at build time and says whether they match. `tests/test_titan_launch.py` runs the same port with node on further pairs through `benchmarks/harness/procs.py` (skipped when node is missing).
* **Captured at build time:** the installer and doctor session on the home and How to use pages. The build fails if any of those commands exits non-zero. The doctor line names the Python that built the site.
* **Precomputed:** routing and pattern selection. The browser only looks results up; tests compare samples of the stored grid with `tools/route.py` and `patterns.py`.
* The routing lab has no specialist modes, so its footprint can differ from the context lab's routes, which include modes. Both pages say so.

## Privacy and security

* A Content Security Policy in every page: `default-src 'self'; script-src 'self'; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'`, with images limited to the site and `data:`.
* No inline scripts, inline styles or event-handler attributes. Data for the demos is embedded as `application/json` blocks.
* No analytics, cookies, local storage, third-party scripts, remote fonts or forms. Fonts are local-first system stacks (Inter, JetBrains Mono when installed; system fonts otherwise); nothing is bundled or downloaded.
* The scripts build the page with `createElement` and `textContent` only. `check` rejects `innerHTML`, `eval`, network APIs, external scripts, remote CSS, links outside the repository, `mailto:` links and private-looking text (home folders, tokens, keys, email addresses).
* Markdown is rendered with every character escaped; `javascript:` and `data:` links are dropped.

## Accessibility and layout checks done

Automated, on every `check`: one `h1` and one `main` per page, `lang`, title and description, no skipped heading levels, unique ids, accessible names for buttons and inputs, `alt` on images, working internal links and anchors.

Done once for this milestone with Playwright in a local Chromium (not automated in CI): no horizontal overflow at 360, 390, 768, 1024 and 1440 pixels on 13 pages (the home and How to use pages rechecked at 390 and 1440 after the redesign, with reduced motion and without JavaScript: nothing hidden); no console errors and no requests outside the local server; keyboard journeys (skip link first, tab arrows, Home and End, Escape closes the mobile menu); the pages read without JavaScript. Colour pairs of the palette are in [brand-guidelines.md](brand-guidelines.md). This is not a WCAG conformance claim: no audit with assistive technology was done.

## Size

Measured on the build of this milestone (bytes, raw / gzip -9; figures change with the content):

| File | Raw | Gzip |
|---|---|---|
| `index.html` | 58,698 | 12,804 |
| `usage.html` | 32,230 | 8,194 |
| `playground.html` (includes the routing grid) | 221,970 | 18,211 |
| `evidence.html` | 77,403 | 12,840 |
| `assets/styles.css` | 74,100 | 14,534 |
| `assets/app.js` | 30,073 | 9,075 |
| `assets/search-index.js` (docs pages only) | 215,655 | 70,634 |
| Whole site (64 pages, 79 files) | 1,955,785 | n/a |

These are file sizes, not load times; no page speed was measured on a network.

## Adding or changing content

* Change the canonical source, not the page: the registry, guide, claims, register, catalog, compatibility data or Markdown. Then run `python3 tools/website_data.py --write` if any of its sources changed, and `python3 tools/titan_site.py check`.
* To publish a documentation page on the site, add it to `DOC_GROUPS` in `tools/site_pages.py`.
* Keep `website/site.json` `base_url` empty until a real address exists. With it set, the build adds canonical links and a sitemap; without it, it invents none.
