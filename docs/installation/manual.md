# Manual installation

Use this when you do not want the installer. Status words used on every installation page:

- **Documented**: an official page describes the path (cited, inspected 2026-12-16).
- **Locally validated**: this repository's tests ran it on synthetic folders.
- **Experimental**: anything not in the first two.

Which distribution? See [getting started](../getting-started.md#1-pick-what-you-need). Surface-specific pages: [Terminal UI](grok-build-terminal.md), [Agents Window](grok-build-agents-window.md), [Cloud Agents](grok-build-cloud.md), [Grok Bot](grok-bot.md).

1. Build the plain skills package (or use the `skills/` folder of a checkout):
   ```bash
   python3 tools/package.py build skills --out ./titan-skills
   python3 tools/package.py validate ./titan-skills
   ```
2. Copy the **whole** `skills/` contents (all `titan-*` folders and `titan-core`) into one skills directory. Keep siblings together: skills reference `../titan-verify/...` and similar. To copy fewer, see `--skills` in [configuration](../configuration.md).
3. Never rename a folder: `name` in `SKILL.md` must match it.
4. Do not leave copies or backups named `SKILL.md` elsewhere under a skills directory; the Agents Window walks recursively and picks up any `SKILL.md`.
5. Check: `python3 tools/doctor.py check --dest <skills-dir>` (replace `<skills-dir>`). It reads files and changes nothing.

A hand copy has no manifest, so `update` and `uninstall` cannot manage it. To undo it, delete only the folders you copied.

Skills directories (documented): Terminal `./.grok/skills/` and `~/.grok/skills/` (`$GROK_HOME` overrides `~/.grok`); both surfaces `~/.agents/skills/`; Agents Window `.agents/skills/` and `.cursor/skills/`.

## From a release folder

If you have release files (zips, `SHA256SUMS`, `release-manifest.json`), check them first:

```bash
python3 tools/release.py verify ./release-folder
```

Compare the checksum in `SHA256SUMS` with a value from a source **you** trust. The files are unsigned, so the checksum shows integrity, not who published them ([provenance](../provenance.md)). Unzip a `skills` archive and copy its `skills/` folders as in step 2.
