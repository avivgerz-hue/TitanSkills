# skillcost: audit any folder of Agent Skills

`tools/skillcost.py` is a single-file, standard-library Python 3.11+ command that reports what a folder of
[Agent Skills](https://agentskills.io/specification) costs to load and whether the skills are tidy.
It works on any repository that follows the `SKILL.md` layout, not only TitanSkills. Copy the one file wherever you like.

It is local only: it reads files, opens no network connection, executes nothing it reads, does not follow
symbolic links and writes nothing unless you redirect its output.

## Run it

```bash
python3 tools/skillcost.py skills
```

```bash
python3 tools/skillcost.py skills --top 5 --max-words 1500
```

```bash
python3 tools/skillcost.py skills --markdown
```

```bash
python3 tools/skillcost.py skills --json --fail-on error
```

Point it at the folder that holds your skills. It finds every folder that contains a `SKILL.md`, skipping `.git`,
`node_modules` and virtual-environment folders. When auditing a clone you did not write, run it with
`python -I` so Python does not import code from that folder.

## What it reports

| Column | Meaning |
|---|---|
| `desc` | Estimated tokens in the frontmatter `description`. Hosts list every skill's description, so it is the always-on cost. |
| `body` | Estimated tokens in the `SKILL.md` text after the frontmatter, read when the skill activates. |
| `active` | `desc` + `body`. Skills are ranked by this. |
| `linked` | Estimated tokens in the Markdown or text files the `SKILL.md` links to directly. An agent reads them only if it follows the link, so this is an upper bound for one level of references, not a measured load. |
| `words` | Words in the `SKILL.md` body, checked against `--max-words` (default 2000). |

Findings:

- **Broken relative references.** Markdown links and backticked `references/`, `scripts/` or `assets/` paths that do not exist. URLs, anchors, images and fenced code are ignored. A reference that leaves the skill folder is a warning and is never read.
- **Frontmatter.** Missing or unclosed frontmatter, missing `name` or `description`, a name longer than 64 characters or a description longer than 1024 characters (limits from the published specification), and a name that differs from its folder (a warning).
- **Word budget.** A `SKILL.md` body over `--max-words` is a warning. The default of 2000 words is this project's own policy (see [skill authoring](skill-authoring.md)); the specification does not set it.

## Limits

- Token figures are **estimates**: characters divided by 4. They are not counts from any model's tokenizer and differ by model and by language. Use them to compare skills with each other, not to predict a bill.
- The tool measures size and structure. It does not judge whether a skill is useful, correct or well written, and a large skill is not a bad skill.
- Only one level of links is followed; references of references are not added to `linked`.
- The frontmatter reader supports the common subset (scalars, quoted strings, `|` and `>` blocks). Unusual YAML is read as written and may be reported as a problem a full YAML parser would accept.

## Options

`--top N` shows only the N most expensive skills. `--json` and `--markdown` change the output format.
`--fail-on error|warning` makes the exit code 1 when a finding of that level exists, for use in CI.
Exit code 2 means a usage error or no `SKILL.md` was found.
