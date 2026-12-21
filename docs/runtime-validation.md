# Runtime validation plan

This is the design for a small future smoke suite, to run only after you approve the request budget. Estimates are proposals, not measurements.

## Evidence levels (doctor)

1. `STATICALLY_VALID`: files, names, references, manifests, checksums pass local checks.
2. `DOCUMENTATION_SUPPORTED`: an official page describes loading from this location.
3. `HOST_DISCOVERED`: a Grok surface listed the skill (for example in `grok inspect` or the `/` menu).
4. `LIVE_VERIFIED`: a task ran and the behaviour was observed.

Levels 3 and 4 exist only through an evidence file, schema `groktitan-evidence/1`:

```json
{"schema":"groktitan-evidence/1","level":"host_discovered","surface":"Terminal UI","host_version":"...","date":"YYYY-MM-DD","method":"what you ran","summary":"what you saw"}
```

Doctor reports it as "claimed by an evidence file, not independently checked". Keep the transcript or screenshot with it.

## Smoke tests

All tests use a throwaway project with a trivial task. Install first with `install.py` into a scratch folder, and record the Grok version. Failure of any test is recorded as a result.

| ID | Surface | Check | Evidence | Fails if | Est. requests |
|---|---|---|---|---|---|
| S1 | Terminal | `.grok/skills/` project install is listed by the host's skill listing / `grok inspect` | listing output | skill absent | 0 |
| S2 | Terminal | `~/.agents/skills` user install is discovered (use a disposable `$HOME`) | listing output | absent or duplicate | 0 |
| S3 | Terminal | manual invocation of `titan-core` on a one-line task | transcript | skill not loaded | 1 |
| S4 | Terminal | automatic invocation on a design request, no skill named | transcript | not loaded | 1 |
| S5 | Terminal | cross-skill helper: `titan-engineering` runs `../titan-verify/scripts/artifacts.py` from the installed copy | script output | path unresolved | 2 |
| S6 | Terminal | native plugin via `--plugin-dir`: commands listed, `/titan-eco` runs | listing + transcript | not listed | 1 |
| S7 | Agents Window | skills visible in `/` and one runs | screenshot | absent | 1 |
| S8 | Cloud Agent | committed `.cursor/skills/` used by a cloud run | run log | not available | 1 |
| S9 | Grok Bot | paste one module (`titan-verify`) as a skill, run it on a sample | transcript | cannot save, or not used | 2 |
| S10 | SDK | one run's `usage` read back (needs API key, billed) | usage object | no usage returned | 1 |

**Proposed budget:** 10 requests nominal (sum of estimates), hard cap 14, stop at the first unexpected billing or permission prompt. S1–S2 cost no model requests. S10 is the only billed API use and is optional.

Do not run any of it in an environment with sensitive projects. The harness for the benchmark milestone is not built; it would need `@cursor/sdk`, an API key, and a dry-run mode printing the requests it would make.

