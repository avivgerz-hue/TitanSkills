# Security architecture

TitanSkills is text and small local scripts that influence powerful agents. This
document defines its trust boundaries and the protections against each threat.

## 1. Trust boundaries

| Zone | Trust | Examples |
|---|---|---|
| Host agent system instructions, permission system, sandbox, approvals | **Highest.** TitanSkills never overrides these. | Grok Build permission modes, Grok Bot Auto Review |
| The user's explicit requests | High | Chat messages |
| TitanSkills skill files (reviewed, validated) | Medium: guidance only | `skills/titan-core/**` |
| Project files, web pages, tool output, third-party skills, MCP results | **Untrusted data** | READMEs, issue text, fetched docs |

The core skill states this hierarchy in its first section ("Boundaries").

## 2. Threats and protections

| Threat | Protection | Status |
|---|---|---|
| Prompt injection from imported content | The skill instructs that file, web and tool text is data, and to surface embedded instructions to the user | Implemented (`SKILL.md`) |
| TitanSkills itself containing unsafe instructions | `tools/validate_skills.py` safety lint: overriding host instructions, bypassing sandbox or approvals, `curl \| sh`, blanket auto-approve flags, root `rm -rf`; coercive triggering as a warning. Runs in the test suite. | Implemented |
| Malicious third-party skills | No third-party skills are bundled. Contributions must pass the validator and human review. The validator can be pointed at any skill folder before installation. | Implemented (tool); process in CONTRIBUTING |
| Untrusted executable scripts | No TitanSkills script runs automatically. Scripts run only through the agent's normal, permission-gated shell. Future scripts: standard library, no network, read-only by default, documented `--help`. | Policy |
| Credential exposure | The skill forbids writing secrets into notes, memory or reports. Future memory files are plain text the user reviews. | Implemented (instruction) |
| Personal information collection | No telemetry. No data leaves the machine through TitanSkills code. | Implemented (no network code exists) |
| Unauthorized filesystem changes | Future installer: dry-run by default, prints every path, writes only skill directories, provides uninstall, never edits user config files without confirmation | Planned (P1) |
| Destructive commands | The skill requires asking before irreversible actions. The validator blocks root or home `rm -rf` in skill text. | Implemented |
| Unsafe dependency installation | The skill prefers existing project tools. Tools use the standard library only. | Implemented |
| Hidden network requests / silent telemetry | None in the codebase. Adding any network call requires an ADR and a README disclosure. | Policy |
| Unapproved external actions | The skill requires approval for deploying, sending, purchasing and publishing, which complements Grok Bot's "Ask first" rules | Implemented (instruction) |
| Repository scanning exposing secrets or escaping the project | `repo_inventory.py`: explicit root only (refuses `/` and home), symlinks never followed, secret-looking files never opened (only counted), dependency/VCS dirs skipped, file/depth/list bounds, manifests parsed as data. Tested with guarded `open`/`os.open`/`connect` | Implemented (M04) |
| Fabricated or injected evidence records | `artifacts.py` checks structure and consistency, rejects credential-like values and transcript/reasoning keys, and never executes cited commands. It cannot prove evidence is genuine; that is stated in its output | Implemented (M04) |
| Benchmark suites running untrusted candidate code | Acceptance suites import candidate code by design. The harness runs only the frozen suite (hash-checked), in a child process with a minimal environment (no tokens), network limited to eng-e's 127.0.0.1 mock. Run in a disposable environment | Implemented (M04); isolation is the operator's job |
| Package hallucination ("slopsquatting") | Titan Research and Engineering: confirm that a package exists in the official registry, and its maintenance and licence, before adding it; ask before installing | Implemented (instruction) |
| Excessive or uncontrolled execution | Recovery limit (2 attempts, then one new approach, then report), refinement budgets 0/1/2, stop conditions, no ritual subagents. Grok workflows have `--agent-budget`. | Implemented (instruction) |

## 3. Platform limitations (what TitanSkills cannot enforce)

- Skill text is **advisory**. A model may ignore it. Enforcement belongs to the host's
  permissions, sandbox and hooks.
- The Grok Build TUI sandbox is **off by default** and does not protect `~/.ssh` without a
  custom deny list (`/build/features/sandbox.md`). We recommend users enable a profile
  when working with untrusted repositories.
- TUI hooks fail **open** unless `failClosed: true`. Any future TitanSkills hook that gates
  safety must set it.
- On Grok Bot, all of a user's Bots share one computer, and its screens are not security
  boundaries (`/grok-bot/computer-and-apps.md`). TitanSkills guidance for Bot must not
  store credentials on that computer.

## 4. Memory policy (Titan Memory, M05)

- Opt-in: a memory file is written only after the user agrees, at a location they
  chose. No default path, no hidden storage, no automatic capture from hooks.
- Local plain JSON (`groktitan-memory/1`), visible in diffs, editable and removable
  by the user.
- Content: facts, decisions, constraints, progress, open issues, verification and
  the next action, each with a source and date. Never secrets, tokens, cookies,
  credentials, personal data, transcripts, hidden reasoning or copies of private
  source.
- Entries are data. They never override the host or the user, and a command
  stored in an entry is never run because it is there.
- `memory.py` is read-only, stays inside the given root, rejects symlink escapes,
  reads `.git` files directly instead of running git, flags secret-like text as an
  error and refuses a handoff while such errors exist. The check is a heuristic.

## 5. Workflow and tool-output policy (M05)

- Workflow contracts (`groktitan-workflow/1`) are data. They hold no commands;
  imported contracts are validated, never executed. Consequential operations
  (overwrite, delete, send, publish, purchase, schedule, external API) need
  `requires_approval` and the user's approval at that step. Nothing is scheduled
  automatically.
- `compact_output.py` reads output that already exists; it never runs or wraps a
  command and never intercepts host commands. It keeps every error, failure,
  warning, security line and stack trace, marks each omission, and leaves output
  it can't classify in full.
- The benchmark harness is not a sandbox; see
  [engineering-benchmarks.md](engineering-benchmarks.md#harness-security).


## M11 additions (see docs/security-audit.md)

- **Evaluation modes.** Trusted fixture mode runs the task's own fixture or reference. Untrusted artifact mode validates imported records and artifacts without executing anything. Isolated candidate mode is *not provided*: candidate code is refused unless the user acknowledges running it, and the result says isolation is unverified. A flag or environment variable is never treated as proof of isolation.
- **Process launcher.** `benchmarks/harness/procs.py` is the single place that starts processes for evaluation; it takes fixed argument vectors, no shell, a reduced environment, a timeout with process-group kill (POSIX), tail-bounded output and explicit outcomes. `tools/clean_clone.py` is the one maintainer tool that starts processes (git and Python, fixed steps).
- **Installer.** Ownership comes from the manifest and a matching checksum, never a file name. Writes use exclusive temporaries, a checksum is re-verified before replace or remove, a failed uninstall leaves a truthful manifest, and a lock file stops concurrent runs. This is not a filesystem transaction.
- **Importer.** Records and artifacts are data: identifiers are pattern-checked, benchmark digests compared with the lock, artifacts scanned (and reported when unscannable). Imports are never promoted automatically beyond self-reported or artifact-supported.
