"""Titan Observatory: local technical measurements, history and public evidence.

Summarises measurements the repository itself can produce. Not user monitoring: no
telemetry, no network, no conversations, no accounts, no model. Snapshots are plain JSON
records kept under benchmarks/results/history/ so versions can be compared and legitimate
measurement-method changes recorded. Unavailable values stay null; they are never zero.
"""
from __future__ import annotations

import html
import json
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
ROOT = BENCH.parent
sys.path.insert(0, str(HERE))
import procs  # noqa: E402

SNAPSHOT_SCHEMA = "groktitan-snapshot/1"
HISTORY = BENCH / "results" / "history"
METHOD = {"context": "estimated tokens = characters/4 (not provider usage); initial = everything the route requires across phases (M05 meaning); first_phase = Core plus the earliest phase (timing, not unloading)",
          "scenarios": "synthetic validator scenarios (evidence category C)",
          "inventory": "files in skills/ (characters, words, characters/4)"}


def _git(root: Path, *args: str) -> str | None:
    return procs.git(root, *args)


def _read(root: Path, rel: str):
    p = root / rel
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def snapshot(rec: dict, root: Path = ROOT, label: str = "current", date: str | None = None, tests: list | None = None) -> dict:
    """Compact, comparable record built from a local_eval record (collect()) and repository files under `root`."""
    inv = rec["inventory"]
    claims = _read(root, "docs/claims-registry.json") or {"claims": []}
    reg = _read(root, "docs/improvement-register.json") or {"entries": []}
    cat = _read(root, "benchmarks/suites/catalog.json") or {"benchmarks": []}
    lock = _read(root, "benchmarks/suites/lock.json") or {"benchmarks": {}}
    by = lambda items, key: dict(sorted(_count(i.get(key) if isinstance(i, dict) else i for i in items).items()))  # noqa: E731
    dirty = _git(root, "status", "--porcelain")
    snap = {
        "schema": SNAPSHOT_SCHEMA, "label": label, "recorded_on": date,
        "source_revision": _git(root, "rev-parse", "HEAD") or "unknown",
        "working_tree": "unknown" if dirty is None else ("clean" if not dirty else "modified"),
        "methods": METHOD,
        "live_model_requests": rec.get("live_model_requests"), "monetary_cost_usd": rec.get("monetary_cost_usd"),
        "skills": {s["skill"]: {"skill_md_chars": s["skill_md_chars"], "skill_md_words": s["skill_md_words"],
                                "skill_md_est_tokens": s["skill_md_est_tokens"], "references": s["references"],
                                "scripts": s["scripts"]} for s in inv["skills"]},
        "reference_count": sum(s["references"] for s in inv["skills"]),
        "capabilities": {"registry_total": inv["registry_capabilities"], "by_status": inv["registry_status_counts"]},
        "context_routes": {r["route"]: {"profile": r["profile"], "initial_est_tokens": r["initial_est_tokens"],
                                        "expanded_est_tokens": r["expanded_est_tokens"], "first_phase_est_tokens": r["first_phase_est_tokens"],
                                        "required_files": len(r["required_files"]), "deferred_files": len(r["deferred_files"])}
                           for r in rec["context_routes"]},
        "scenarios": {"cases": rec["scenarios"]["cases"], "areas": len(rec["scenarios"]["summary"]),
                      "known_gaps": len(rec["scenarios"]["known_gaps"]), "unexpected": len(rec["scenarios"]["unexpected"])},
        "compaction": {c["case"]: {"original_bytes": c["original_bytes"], "compacted_bytes": c["compacted_bytes"],
                                   "material_preserved": f"{c['material_lines_preserved']}/{c['material_lines_expected']}"}
                       for c in rec["compaction"]},
        "benchmarks": {"count": len(cat["benchmarks"]), "by_category": by(cat["benchmarks"], "category"),
                       "by_split": by(cat["benchmarks"], "split"), "locked": len(lock.get("benchmarks", {})),
                       "catalog_errors": len(rec["benchmark_integrity"]["catalog_errors"]),
                       "lock_errors": len(rec["benchmark_integrity"]["lock_errors"]),
                       "versions": {b["id"]: b["version"] for b in cat["benchmarks"]}},
        "claims": {"total": len(claims["claims"]), "by_status": by(claims["claims"], "status")},
        "improvement_register": {"total": len(reg["entries"]), "by_status": by(reg["entries"], "status")},
        "packages": ({k: {"files": v.get("files"), "bytes": v.get("bytes"), "reproducible": v.get("reproducible")}
                      for k, v in rec["packages"].items()} if "packages" in rec else None),
        "engineering_selfcheck": ({"tasks": len(rec["engineering_selfcheck"]),
                                   "starts_failing_and_reference_passes": sum(1 for r in rec["engineering_selfcheck"]
                                                                              if r["start_result"] == "failed" and r["reference_result"] == "passed")}
                                  if "engineering_selfcheck" in rec else None),
        "validators": {k: v.get("exit") for k, v in rec["validators"].items()},
        "efficiency_fixtures": rec["efficiency_checks"],
        "tests": tests if tests is not None else rec.get("tests"),
    }
    return snap


def _count(it) -> dict:
    out: dict = {}
    for x in it:
        out[x] = out.get(x, 0) + 1
    return out


# ------------------------------------------------------------------------- history comparison
def _flat(d, prefix="") -> dict:
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(_flat(v, f"{prefix}{k}."))
        else:
            out[f"{prefix}{k}"] = v
    return out


COMPARED = ("skills", "reference_count", "context_routes", "scenarios", "benchmarks", "claims", "improvement_register",
            "compaction", "capabilities", "packages", "engineering_selfcheck")


def compare_snapshots(a: dict, b: dict) -> dict:
    """Metric by metric from snapshot a to b. A changed measurement METHOD is reported and the values are marked not comparable."""
    method_changed = sorted(k for k in set(a.get("methods", {})) | set(b.get("methods", {})) if a.get("methods", {}).get(k) != b.get("methods", {}).get(k))
    fa, fb = ({k: v for k, v in _flat({c: s.get(c) for c in COMPARED if s.get(c) is not None}).items()} for s in (a, b))
    rows = []
    for k in sorted(set(fa) | set(fb)):
        va, vb = fa.get(k), fb.get(k)
        if va == vb:
            continue
        note = ""
        if va is None:
            note = "added since the earlier snapshot"
        elif vb is None:
            note = "no longer measured"
        elif any(k.startswith(m) for m in method_changed):
            note = "method changed: not directly comparable"
        rows.append({"metric": k, "a": va, "b": vb,
                     "delta": (vb - va) if isinstance(va, (int, float)) and isinstance(vb, (int, float)) and not isinstance(va, bool) else None,
                     "note": note})
    return {"a": a.get("label"), "b": b.get("label"), "a_revision": a.get("source_revision"), "b_revision": b.get("source_revision"),
            "method_changed": method_changed, "changes": rows, "unchanged_metrics": len(set(fa) & set(fb)) - len(rows)}


def history_files(directory: Path = HISTORY) -> list[Path]:
    return sorted(directory.glob("snapshot-*.json")) if directory.is_dir() else []


def load_history(directory: Path = HISTORY) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in history_files(directory)]


def history_errors(snaps: list[dict]) -> list[str]:
    errs, labels = [], set()
    for s in snaps:
        if s.get("schema") != SNAPSHOT_SCHEMA:
            errs.append(f"{s.get('label')}: unknown snapshot schema")
        if s.get("label") in labels:
            errs.append(f"{s.get('label')}: duplicate label")
        labels.add(s.get("label"))
        if s.get("live_model_requests") not in (0, None) or s.get("monetary_cost_usd") not in (0, None):
            errs.append(f"{s.get('label')}: a local snapshot records live requests or spend")
    return errs


# ------------------------------------------------------------------------- timing (not asserted in tests)
TIMED = {"context_plan": ["tools/context_plan.py", "benchmarks/context/routes.json"],
         "validate_skills": ["tools/validate_skills.py", "--strict-spec"],
         "ref_graph": ["tools/ref_graph.py"],
         "repo_map": ["skills/titan-engineering/scripts/repo_map.py", "."],
         "scenarios": ["tools/titan_eval.py", "scenarios"],
         "static_check": ["skills/titan-design/scripts/static_check.py", "benchmarks/fixtures"]}


def timing(runs: int = 5, root: Path = ROOT) -> dict:
    """Wall-clock time of local tools including interpreter start-up. First run reported separately (cold)."""
    import platform
    out = {}
    for name, argv in TIMED.items():
        times, failed = [], 0
        for _ in range(runs):
            t0 = time.perf_counter()
            o = procs.timed_tool(argv, root)
            times.append(round(time.perf_counter() - t0, 3))
            failed += 0 if o.ok else 1
        warm = times[1:]
        out[name] = {"runs": runs, "runs_not_ok": failed, "cold_first_s": times[0], "warm_median_s": round(statistics.median(warm), 3) if warm else None,
                     "min_s": min(times), "max_s": max(times)}
    return {"schema": "groktitan-tool-timing/1", "unit": "seconds, wall clock including interpreter start-up",
            "environment": {"python": platform.python_version(), "system": platform.system(), "machine": platform.machine()},
            "note": "Local script speed only. It is not model speed and must not be extrapolated to live runs. Not asserted in automated tests.",
            "tools": out}


# ------------------------------------------------------------------------- reports
def _kv(title: str, rows: list[tuple]) -> list[str]:
    lines = [f"### {title}", "", "| Item | Value |", "|---|---|"]
    lines += [f"| {k} | {'unavailable' if v is None else v} |" for k, v in rows]
    return lines + [""]


def render_markdown(snap: dict, history: list[dict], gap_summary: dict | None = None, live_note: bool = True) -> str:
    L = [f"# Titan Observatory: {snap['label']}", "",
         "Local technical measurements only. This is not user monitoring and it contains no model-performance result.", "",
         "## Current version", "",
         f"- Source revision: `{snap['source_revision']}` (working tree: {snap['working_tree']})",
         f"- Live model requests: {snap['live_model_requests']}; money spent: ${snap['monetary_cost_usd']}", ""]
    L += ["## Validated software capabilities", "",
          f"- Skills: {len(snap['skills'])}; registry capabilities: {snap['capabilities']['registry_total']} ({snap['capabilities']['by_status']})",
          f"- Reference files: {snap['reference_count']}",
          f"- Validators (exit codes): {snap['validators']}", ""]
    L += ["## Context route footprints", "", f"_{METHOD['context']}_", "",
          "| Route | Profile | Initial | Expanded | First phase | Required files | Conditional files |", "|---|---|---|---|---|---|---|"]
    for r, v in snap["context_routes"].items():
        L.append(f"| {r} | {v['profile']} | {v['initial_est_tokens']} | {v['expanded_est_tokens']} | {v['first_phase_est_tokens']} | {v['required_files']} | {v['deferred_files']} |")
    L += ["", "## Benchmark fixture status", "",
          f"- Benchmarks: {snap['benchmarks']['count']} ({snap['benchmarks']['by_category']}); splits {snap['benchmarks']['by_split']}",
          f"- Locked: {snap['benchmarks']['locked']}; catalog errors {snap['benchmarks']['catalog_errors']}; lock errors {snap['benchmarks']['lock_errors']}",
          f"- Engineering self-check: {snap['engineering_selfcheck'] or 'unavailable (slow checks skipped)'}", "",
          "## Known gaps", "",
          f"- Scenario cases: {snap['scenarios']['cases']} in {snap['scenarios']['areas']} areas; documented gaps {snap['scenarios']['known_gaps']}; unexpected outcomes {snap['scenarios']['unexpected']}"]
    if gap_summary:
        L.append(f"- Gap review: {gap_summary}")
    L += ["", "## Local measurements", ""]
    L += ["| Compaction case | Original bytes | Compacted bytes | Material lines kept |", "|---|---|---|---|"]
    for c, v in snap["compaction"].items():
        L.append(f"| {c} | {v['original_bytes']} | {v['compacted_bytes']} | {v['material_preserved']} |")
    L += ["", "## Compatibility status", "",
          "Host compatibility is documented or static only; no cell is live-verified (see COMPATIBILITY.md).", "",
          "## Unverified claims", "",
          f"- Claims registry: {snap['claims']['total']} claims, by status {snap['claims']['by_status']}"]
    if live_note:
        L += ["- Live runtime and live comparative evidence (categories E and F): pending. No agent has been run against any benchmark.", ""]
    L += ["## Measurement history", "", "| Label | Revision | Recorded |", "|---|---|---|"]
    for h in history:
        L.append(f"| {h['label']} | `{h['source_revision'][:10]}` | {h.get('recorded_on') or 'unknown'} |")
    return "\n".join(L) + "\n"


def render_html(snap: dict, history: list[dict]) -> str:
    """Standalone offline page: no scripts, no remote assets, labelled evidence categories, unavailable shown as such."""
    def esc(x):
        return html.escape("unavailable" if x is None else str(x))
    rows = "".join(f"<tr><th scope='row'>{esc(r)}</th><td>{esc(v['profile'])}</td><td>{v['initial_est_tokens']}</td><td>{v['expanded_est_tokens']}</td><td>{v['first_phase_est_tokens']}</td></tr>"
                   for r, v in snap["context_routes"].items())
    comp = "".join(f"<tr><th scope='row'>{esc(c)}</th><td>{v['original_bytes']}</td><td>{v['compacted_bytes']}</td><td>{esc(v['material_preserved'])}</td></tr>" for c, v in snap["compaction"].items())
    hist = "".join(f"<tr><th scope='row'>{esc(h['label'])}</th><td><code>{esc(h['source_revision'][:10])}</code></td></tr>" for h in history)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Titan Observatory: {esc(snap['label'])}</title>
<style>body{{font:16px/1.5 system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem;color:#1b1b1b;background:#fff}}
table{{border-collapse:collapse;width:100%;margin:.5rem 0 1.5rem}}th,td{{border:1px solid #767676;padding:.35rem .6rem;text-align:left}}
caption{{text-align:left;font-weight:600;margin-bottom:.25rem}}.note{{border-left:4px solid #5a4a00;background:#fff8d6;padding:.5rem .75rem}}
@media (max-width:40rem){{table{{display:block;overflow-x:auto}}}}</style></head><body><main>
<h1>Titan Observatory: {esc(snap['label'])}</h1>
<p class="note"><strong>Local software measurements only (evidence categories A, B and C).</strong> Live runtime and live comparative evidence (E, F) is pending: no agent has been run against any benchmark, so this page makes no model-performance claim. Source revision <code>{esc(snap['source_revision'][:10])}</code>, working tree {esc(snap['working_tree'])}.</p>
<table><caption>Context routes (estimated tokens = characters/4, not provider usage; first phase is a timing measure, not unloading)</caption>
<thead><tr><th scope="col">Route</th><th scope="col">Profile</th><th scope="col">Initial</th><th scope="col">Expanded</th><th scope="col">First phase</th></tr></thead><tbody>{rows}</tbody></table>
<table><caption>Diagnostic compaction on synthetic fixtures (bytes)</caption>
<thead><tr><th scope="col">Case</th><th scope="col">Original</th><th scope="col">Compacted</th><th scope="col">Material lines kept</th></tr></thead><tbody>{comp}</tbody></table>
<p>Scenarios: {snap['scenarios']['cases']} synthetic cases, {snap['scenarios']['known_gaps']} documented gaps, {snap['scenarios']['unexpected']} unexpected outcomes. Benchmarks: {snap['benchmarks']['count']} (never run against an agent). Claims: {esc(snap['claims']['by_status'])}.</p>
<table><caption>Measurement history</caption><thead><tr><th scope="col">Label</th><th scope="col">Revision</th></tr></thead><tbody>{hist}</tbody></table>
</main></body></html>
"""


# ------------------------------------------------------------------------- public evidence
def public_evidence(root: Path = ROOT) -> dict:
    """Machine-readable facts for a future website, generated from repository files only (no timestamps, no counts invented)."""
    import catalog as catalog_mod
    import gaps as gaps_mod
    import integrity
    import scenarios
    claims = _read(root, "docs/claims-registry.json")
    reg = _read(root, "skills/titan-core/registry.json")
    compat = _read(root, "distribution/compat.json")
    cat = integrity.load_catalog()
    ctx = _read(root, "benchmarks/context/after-m05.json")
    res = scenarios.run_all()
    status_counts = lambda items, key: dict(sorted(_count(i[key] for i in items).items()))  # noqa: E731
    cell_counts: dict = {}
    for row in compat["rows"]:
        for host in ("terminal", "agents_window", "cloud", "bot"):
            s = row[host]["status"]
            cell_counts[s] = cell_counts.get(s, 0) + 1
    roadmap = (root / "ROADMAP.md").read_text(encoding="utf-8") if (root / "ROADMAP.md").is_file() else ""
    return {
        "schema": "groktitan-public-evidence/1",
        "generated_from": "repository files only; regenerate with `python3 tools/titan_eval.py public-evidence --write`",
        "project": {"name": "GrokTitan", "tagline": "Same model. Greater power.", "licence": "MIT",
                    "claims_registry_version": claims.get("version"), "identity": "independent open-source community project"},
        "capabilities": [{"id": c["id"], "name": c["name"], "status": c["status"]} for c in reg["capabilities"]],
        "local_evaluation": {
            "evidence_categories_present": ["A", "B", "C", "D"], "evidence_categories_pending": ["E", "F"],
            "scenario_cases": len(res), "scenario_areas": len({r["area"] for r in res}),
            "scenario_known_gaps": sum(1 for r in res if r["known_gap"]), "scenario_unexpected_outcomes": sum(1 for r in res if not r["ok"]),
            "gap_review": gaps_mod.summary(),
            "benchmarks": {"count": len(cat["benchmarks"]), "by_category": status_counts(cat["benchmarks"], "category"),
                           "by_scope_level": dict(sorted((str(k), v) for k, v in _count(b["scope_level"] for b in cat["benchmarks"]).items())),
                           "by_split": status_counts(cat["benchmarks"], "split"), "agent_runs": 0,
                           "uncovered_topics": catalog_mod.uncovered(cat)},
            "agent_benchmark_results": None,
        },
        "context_routes": {"unit": "estimated tokens (characters/4); not provider usage; no saving is claimed",
                           "routes": {o["id"]: {"initial": o["context"]["initial"]["est_tokens"], "expanded": o["context"]["expanded"]["est_tokens"]} for o in ctx}},
        "compatibility": {"inspected": compat["inspected"], "cell_status_counts": dict(sorted(cell_counts.items())),
                          "live_verified_cells": cell_counts.get("LIVE_VERIFIED", 0)},
        "claims": {"total": len(claims["claims"]), "by_status": status_counts(claims["claims"], "status"),
                   "items": [{"id": c["id"], "claim": c["claim"], "status": c["status"], "evidence_category": c["evidence_category"],
                              "limitations": c["limitations"]} for c in claims["claims"]]},
        "not_collected": {"user_counts": None, "download_counts": None, "ratings": None, "testimonials": None,
                          "model_performance_percentages": None, "provider_token_savings": None},
        "limitations": ["Local checks show the software works as designed, not that a model performs better.",
                                                "Context figures are estimates of instruction size, not tokens billed by any provider."],
        "milestone_reference": "see ROADMAP.md" if roadmap else None,
    }
