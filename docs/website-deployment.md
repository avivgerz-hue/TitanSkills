# Deploying the website (not done)

The website is published with GitHub Pages from the `gh-pages` branch: https://avivgerz-hue.github.io/TitanSkills/. This page also lists other zero-cost options.

## What you deploy

The output of a build from a committed revision: plain files, no server code.

```bash
python3 tools/titan_site.py check
python3 tools/titan_site.py build --out ./groktitan-site
```

Deploy the folder as it is. Do not edit the generated files; change the sources and build again.

## Before going live

1. Choose an address you control. Put it in `website/site.json` as `base_url` (an `https://` URL), build again and check that canonical links and `sitemap.xml` use it. Until then the site has neither, on purpose.
2. Confirm the host serves the folder without adding scripts, analytics or injected banners; the site's Content Security Policy blocks anything that is not from the site itself, so an injected script would break silently.
3. Serve `404.html` as the not-found page if the host allows it.
4. Prefer a host that can also send the CSP as an HTTP header (the pages already carry it as a meta tag, which cannot set `frame-ancestors`).
5. Work through [launch-checklist.md](launch-checklist.md).

## Zero-cost options

| Option | What it needs | Notes |
|---|---|---|
| GitHub Pages from a branch or folder | Repository settings changed by an owner | Public repositories can use Pages on free plans according to GitHub's documentation; whether this account's settings allow it was not checked. Deploying with a workflow would use Actions minutes, and recorded Actions runs on this repository have not started (account billing, IR-28), so a branch or folder source is the safer choice |
| Any static file host | An account and an upload | Same folder; no build step on the host |
| None (read locally) | Nothing | `website/dist/index.html` opens directly in a browser |

Do not buy a domain, hosting, fonts or assets for this: the project's spending limit is zero.

## After deployment

Record the address, date, revision and host in `docs/release-readiness.md`, and only then describe the site as published. A deployment is not evidence about Grok behaviour and changes no claim's status.
