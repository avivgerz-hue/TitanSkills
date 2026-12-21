# Security policy

## Principles

TitanSkills influences AI agents that can edit files and run commands, so its content is
treated as security-relevant.

- TitanSkills never instructs an agent to ignore its host's system instructions,
  permissions, sandbox or approval requirements. The validator checks for this.
- Content from files, web pages and tools is treated as untrusted data.
- No telemetry, hidden network requests or credential access. Tools use the Python
  standard library and run only when invoked.
- Destructive, irreversible or external actions require the user's approval.
- Scripts never execute content they read. `repo_inventory.py` stays inside the
  root you give it, never follows symlinks and never opens secret-looking files;
  `artifacts.py` rejects records containing credentials, transcripts or hidden
  reasoning and never runs the commands they cite.
- Benchmark acceptance suites run candidate code by design. The harness's minimal
  environment is **not a sandbox** and its hash check is not tamper-proof against
  code it runs: run untrusted candidates only in a disposable, isolated environment
  (see [docs/engineering-benchmarks.md](docs/engineering-benchmarks.md#harness-security)).
- Titan Memory is opt-in, local, plain JSON and user-reviewable. It never stores
  secrets, personal data, transcripts or hidden reasoning, and never runs a command
  stored in an entry. `memory.py` flags secret-like text as an error (a heuristic,
  not a guarantee) and is read-only.
- Titan Workflow contracts are data, not programs: no stored commands are run, and
  sending, publishing, purchasing, scheduling, deleting or overwriting needs the
  user's approval at that step.
- `compact_output.py` never runs commands and never drops errors, warnings,
  security messages or stack traces.

Details: [docs/security-architecture.md](docs/security-architecture.md).

## Installer and packages (M06)

- The installer writes only documented skill folders, makes no network calls, runs no
  downloaded code, and never edits shell startup files, PATH or Grok configuration.
- It removes or overwrites only files recorded in its manifest with a matching checksum;
  anything else is reported as a conflict. Overwrites keep a `.groktitan-bak` copy.
- It refuses symlinks, path traversal, `/` and the home folder as destinations.
- Package checksums detect accidental change. They do **not** protect against a
  malicious package: read what you install, and prefer building from a checkout you trust.
- Nothing ships hooks, MCP servers, subagents or scripts that run on their own.

## Evaluation tooling (M07)

- Evaluation commands are offline: no network, credentials, telemetry or model calls. Only the test runner starts a subprocess.
- Imported results and agent outputs are data. They are validated, never executed; traversal, symlinks and oversized files are rejected.
- The benchmark integrity lock detects edits, not a determined attacker. Acceptance tests are Python run with your permissions, so run untrusted agent output only in a disposable, isolated place. See `docs/benchmark-security.md`.
- CI has read-only permissions and no secrets.

## Advanced helpers (M08)

- `repo_map.py`, `patterns.py`, `static_check.py` and `plan_artifacts.py` read local files only. They never execute project code, make network requests or read credentials. They skip symlinks and sensitive file names, cap file counts and sizes, and refuse the filesystem root and the home directory.
- Records (plans, hand-offs, strategy changes) are validated for secrets and size; a hand-off is a bounded summary, never a transcript. A strategy-change record that proposes working around a permission or limit is rejected.
- Static results are heuristics: "no findings" or "no dependents found" is not proof.

## Unification tools (M09)

- `freshness.py` hashes files inside a project root you name (no symlinks, nothing outside the root, 2 MiB cap) and never runs them; `consistency.py` and `ref_graph.py` only read JSON and Markdown. None makes network calls or reads credentials.
- A fingerprint match is not proof a result still holds, and agreeing records are not proof the work is correct.

## Security audit (M11)

An internal review (not an independent audit) is in [docs/security-audit.md](docs/security-audit.md). Highlights:

- The acceptance runner now runs only the task's own fixture or reference by default. Any other work directory is candidate code of unknown origin and is refused unless you pass `--candidate-code-acknowledged`; the result is labelled `isolation: unverified`. **TitanSkills provides no sandbox**: run candidates only in an environment you isolate yourself.
- The installer re-checks a file's checksum immediately before replacing or removing it, never follows a link when writing its temporary files, validates manifest field types, and refuses a second concurrent operation (`.groktitan-lock`).
- The result importer scans every artifact for secret-like text (more categories than before), reports content it could not scan, and never prints a matched value. The scan is a heuristic, not data-loss prevention.
- Package checksums and the benchmark lock detect edits. Neither authenticates a publisher or resists someone who can edit both. There is no signing.
- `python3 tools/clean_clone.py` verifies committed source in a fresh local clone. Remote CI has not produced a result for this repository (see the audit).

## Website (M13)

- The site is static. Every page carries a Content Security Policy that allows only the site's own scripts, styles and images and blocks all connections (`connect-src 'none'`), forms and plugins. There is no analytics, cookie, local storage, remote font or third-party script.
- Scripts build the page with `createElement` and `textContent`; Markdown is rendered with all HTML escaped and `javascript:` and `data:` links dropped. `python3 tools/titan_site.py check` rejects network APIs, `eval`, `innerHTML`, external resources, links outside the repository and private-looking text (home folders, tokens, keys, email addresses).
- `titan_site.py` opens no socket and writes only into an output folder it created. The CSP is a meta tag, so it depends on the visitor's browser and cannot protect against a host that alters the files.

## Supported versions

Technical preview: only the latest commit on the default branch is supported.

## Reporting a vulnerability

Please **do not** open a public issue for vulnerabilities, including prompt-injection
weaknesses in skill text.

**Current state (honest):** GitHub's private vulnerability reporting ("Report a vulnerability" under
the repository's Security tab) is the intended channel, but it is a repository setting that this
project may have enabled. Check the Security tab: if the button is there, use it. If it
is not, open a minimal public issue that says only "I have a security report; please enable a private
channel", with no details, and wait for the maintainers. There is no security email address, security
team or response-time commitment.

Include the affected file, the agent and surface (for example Grok Build TUI), steps to
reproduce, and the impact. Use synthetic values: never include real credentials, private
repositories, transcripts or personal data in a report. Maintainers have not committed to a
response time. There is no security team, bounty or support address beyond the channels above.

What counts as a security concern here: a way for TitanSkills content or tools to write outside
their documented scope, execute content they should only read, expose secrets, mislead about
verification, or weaken a host's permissions. What does not: the documented limitations (no
sandbox, heuristic secret scan, checksums without signatures).

> Maintainer note: private vulnerability reporting is a remote repository setting. No code or tool in
> this project changes remote settings, so it is pending the repository owner. To enable it, use the
> repository's Settings, "Code security" area and follow GitHub's current documentation for private
> vulnerability reporting (the exact menu wording changes; check it rather than trusting this note).
> Until it is enabled, this file is accurate only as written above.
