# Manual result import

For a person who ran a benchmark in a real Grok host and wants it recorded. TitanSkills never contacts a host or reads credentials; it only validates files you provide.

Directory layout:

```
my-run/
  manifest.json   # groktitan-experiment/1, evidence_category E or F, synthetic false, provenance imported
  result.json     # groktitan-result/1, same experiment_id and arm
  artifacts/...   # optional, referenced from result.json "artifacts"
```

```bash
python3 tools/titan_eval.py import my-run            # preview only
python3 tools/titan_eval.py import my-run --apply    # copy into benchmarks/results/imported-results/<experiment_id>/
```

The importer rejects synthetic records, local-only categories, mismatched ids or arms, path traversal, symlinks, oversized files and an experiment id that was already imported. Artifacts are copied as data and never executed. The stored result gets a label: "imported: supplied by the evaluator, not independently observed by TitanSkills", plus SHA-256 checksums. Validation shows the record is well formed, not that it is true.

Record unknowns as null (for example `model: null` with a limitation saying the host did not show it). Do not put credentials, personal data or private transcripts in a record.

## M10 hardening

Import now verifies the benchmark id, version and digests against the lock, refuses secret-like content, warns on emails, home paths and transcript-like file names, and rejects measurement values that contradict declared availability. Results are stamped contributor-reported with an evidence tier (`docs/community-evaluation.md`).

## Secret and privacy scan (M11)

Every artifact up to 5 MiB is scanned, whatever its suffix; UTF-16 text is decoded. Categories reported as errors: API-key-shaped strings (`sk-`, `xai-`, `pk-`, `rk-`), cloud and Git host tokens, JSON web tokens, private key blocks, bearer and authorization headers, session cookies, credentials in URLs, secrets on command lines, and assignments to names containing password, secret, token, API key or credential (numeric values such as token counts are ignored). Emails and home-directory paths are warnings. Binary or oversized content is reported as `NOT SCANNED` so a clean result never hides an unscanned file. Matched values are never printed. This is a heuristic: encoded or split secrets pass, so review artifacts yourself before sharing.
