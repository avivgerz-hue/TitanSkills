# Release process (local)

Everything here runs offline on your machine. **Nothing publishes, uploads, tags, signs or pushes.** Those steps are the maintainer's explicit decision, outside these tools.

The version lives only in `distribution/connect.json` (`version`, plus `maturity`). Use Semantic Versioning with a pre-release label: `MAJOR.MINOR.PATCH-preview.N`.

## Steps

1. **Change the version** in `distribution/connect.json`. Then update `CHANGELOG.md` (an entry headed `## [VERSION]`), `docs/release-notes-VERSION.md`, the version mentioned in `README.md` and `docs/release-readiness.md`, and regenerate website data: `python3 tools/website_data.py --write`.
2. **Gates that need no build:**
   ```bash
   python3 tools/release.py check
   ```
   `fail` must be fixed. `not-run` gates are reported honestly and are never counted as passes.
3. **Commit** (the tools refuse to call a dirty tree a release).
4. **Fresh-clone verification of that exact commit:**
   ```bash
   python3 tools/clean_clone.py
   ```
   It clones locally, runs the same commands as the CI workflow (skills, registry, context audit, compatibility matrix, reference graph, claims, register, benchmark integrity, comprehensive evaluation, `release.py check`, `release.py rehearse`) and the tests on each of Python 3.11 to 3.13 that is installed. Missing interpreters are listed as not run. This is a local reproduction, not a remote CI result.
5. **Build the artifacts:**
   ```bash
   python3 tools/release.py build --out ./release
   python3 tools/release.py verify ./release
   ```
   You get one zip per distribution, `SHA256SUMS` and `release-manifest.json`.
6. **Decide publication yourself.** Attach files, tag, sign: each is a separate, explicit action not performed by these tools. State "unsigned" unless a signature was actually made and verified.

## What each tool refuses

`release.py build` will not write into a non-empty folder. `verify` rejects missing, extra and altered files, duplicate or malformed entries, version mismatches, unsafe archive entries and any signing status other than `unsigned`.

## Offline reproduction for contributors

No network, account or paid service is needed: `python3 -m unittest discover -s tests`, `python3 tools/release.py check`, and `python3 tools/clean_clone.py`. Compare your `release.py rehearse` digests with a maintainer's to confirm reproducibility.

## Remote CI

`.github/workflows/ci.yml` is kept as written. It has not produced a result (the jobs do not start), so it is documented as pending, not as passing. TitanSkills does not change billing, create accounts or re-trigger it.
