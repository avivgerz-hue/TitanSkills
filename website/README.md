# website/

Sources of the TitanSkills public website. The pages themselves are generated; nothing here is a hand-written copy of repository data.

| Path | What it is |
|---|---|
| `src/styles.css` | Design system: tokens, layout, components, reduced motion, print |
| `src/app.js` | Progressive enhancement: navigation, copy buttons, tabs, explorers, labs, filters, local search. DOM is built with `textContent` only |
| `src/contrast.js` | Browser port of `skills/titan-design/scripts/contrast.py` used by the contrast lab |
| `src/brand/` | Mark, wordmark, favicon, social preview (SVG source and rendered PNG) |
| `site.json` | `base_url`: empty until a real address exists |
| `tests/contrast_parity.mjs` | Compares `src/contrast.js` with values from `contrast.py` (run by `tests/test_titan_launch.py`) |
| `dist/` | Build output (ignored by git) |

The generator is `tools/titan_site.py` with `tools/site_pages.py` (templates) and `tools/site_md.py` (safe Markdown).

## Build, check, preview

From the repository root:

```bash
python3 tools/titan_site.py build
python3 tools/titan_site.py check
python3 -m http.server 8137 --bind 127.0.0.1 --directory website/dist
```

Or open `website/dist/index.html` directly. The site makes no network requests, so both work offline.

Architecture, data sources, privacy rules and measured sizes: [docs/website.md](../docs/website.md). Deployment (not done): [docs/website-deployment.md](../docs/website-deployment.md). Brand: [docs/brand-guidelines.md](../docs/brand-guidelines.md).
