# Troubleshooting

Start with `python3 tools/doctor.py check --scope <scope> --project <dir>` (or `--dest <skills-dir>`). It never writes or makes network calls, and for each finding it says what was seen, what it means for you, whether it blocks, and what to do. Add `--json` for scripts.

Never fix a problem by weakening a check, deleting a whole configuration folder, or bypassing a host permission. Every action below touches only TitanSkills's own files.

## Symptoms

| Symptom | Likely cause | Diagnose | Safe resolution |
|---|---|---|---|
| Host does not list the skills | Wrong folder for that surface, session not reloaded, or a host quirk | `doctor.py check ...`; compare the folder with the page for your surface | Fix the scope and reinstall; do not assume it works. Record an evidence file if you test it ([runtime validation](../runtime-validation.md)) |
| Skill listed twice | Installed in two places, or a plugin plus plain skills | `doctor.py check --scope X --also OTHER_SKILLS_DIR` | Keep one install; uninstall the other with its own method |
| `python3` not found | Not on PATH | `python3 --version` | Install or expose Python 3.11+ yourself; TitanSkills never installs it. Skills still load without Python |
| Optional browser probe unavailable | No Node or Playwright | The probe exits 3 and says which | Optional; install Playwright yourself if you want it. TitanSkills downloads nothing |
| Package "invalid" or "not a TitanSkills package" | Wrong folder, edited file, or damaged download | `python3 tools/package.py validate DIR` | Rebuild with `package.py build`, or re-download and run `release.py verify` |
| "installed version is newer" | The installed manifest is a later version | `install.py list --scope X` | Use `--allow-downgrade` only if you mean it |
| Modified installed files | You edited a managed file | `doctor.py` (warning: modified) | Keep your edit (updates leave it), or `update --on-conflict overwrite --apply` (saves `.groktitan-bak`) |
| Interrupted installation | A crash or Ctrl-C | `doctor.py` (warning: interrupted) | Re-run the same `install --apply`; it finishes the job |
| Helper script not found | Siblings not installed together | `doctor.py` (broken reference) | Reinstall the whole set or use `--with-uses` |
| A command from a document does not behave | Unknown native command behaviour | See the surface page | Run the profile in plain words instead |
| Bot ignores pasted instructions | Bot has no `SKILL.md` import; kit is text | [Grok Bot](grok-bot.md) | Paste one brief, say "save this as a skill", review it |
| Clean-clone check fails | A file exists only in your working directory, or a real defect | `python3 tools/clean_clone.py` lists ignored local files and the failing step | Commit the missing file, or fix the defect; never loosen the check |

## Conflicts

The installer stops on a conflict and prints, for each file, whether TitanSkills owns it, why it differs, and what each option does. Preview with `plan` first.

| Conflict | Meaning | Options |
|---|---|---|
| managed file was modified locally | TitanSkills installed it; you changed it | `--on-conflict skip` keeps yours; `overwrite` saves `<file>.groktitan-bak` then replaces |
| exists and is not managed by TitanSkills | A file or skill with that name is yours | `skip`; or move it away yourself; `overwrite` backs it up first |
| a file named X exists; names differing only by case | Would collide on macOS and Windows | Rename or remove that file yourself; `overwrite` does not apply |
| exists and is not a regular file | A link or folder is in the way | Remove it yourself |

There is no blanket force option. Files you change are kept by default.

## Recovery

| Situation | What it means | Supported steps |
|---|---|---|
| Interrupted install or update | A journal file `.groktitan-journal.json` remains | Re-run the command with `--apply`; it completes. `doctor` and `verify` flag it meanwhile |
| Failed update | Rolled back automatically on an error; rollback is best effort, not a transaction | `doctor.py check`; review `install.py verify`; if files differ, run `update --apply` again after reading the plan |
| "another TitanSkills operation may be running" | A `.groktitan-lock` file exists | If no install is running (a crash), delete that **one file** and re-run. Nothing was changed |
| "changed since the plan was made" | A managed file changed between preview and apply | Re-run `plan`, review, apply. Your edit was not overwritten |
| Corrupted or wrongly typed manifest | `.groktitan-manifest.json` damaged or hand-edited | Fix or delete **that file**; existing files are then conflicts and none is overwritten without `--on-conflict overwrite` (which keeps a backup) |
| "uninstall stopped at ..." | A removal failed (often permissions) | The manifest lists what remains. Fix the cause and re-run `uninstall --apply` |
| Missing managed files | Deleted by hand | `install.py update --apply` restores them |

Rollback restores what the installer wrote in that run; TitanSkills does not promise a complete restoration after arbitrary failures. When recovery is unclear, read the plan, compare with `verify`, and fix by hand. Never delete a whole skills or config folder as a general remedy.

The installer refuses `/` and your home folder as a destination, never edits shell startup files, PATH, config files or plugin settings, and keeps a `.groktitan-bak` copy whenever it overwrites.
