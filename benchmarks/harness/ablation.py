"""Deterministic configuration generator for future ablation studies (nothing is executed).

An ablation arm is a set of skill folders to install in a fresh environment. Generating the
sets is deterministic and checkable; running them needs authorised live access and is out of
scope for Milestone 07. Component-level switches (for example "design refinement off") would
need a modified copy of a skill: record such a copy as arm `titan-variant` with its checksum.
No configuration here removes the host's own safety, permission or approval rules, which
apply whatever is installed.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import connect_lib  # noqa: E402

CORE = "titan-core"
SPECIALIST_FOR = {"design": "titan-design", "engineering": "titan-engineering", "research": "titan-research",
                  "product": "titan-product", "workflow": "titan-workflow", "memory": "titan-memory",
                  "flux": "titan-flux", "verify": "titan-verify"}


def configurations(specialist: str, skills_root: Path = ROOT / "skills") -> list[dict]:
    if specialist not in SPECIALIST_FOR:
        raise ValueError(f"specialist must be one of {sorted(SPECIALIST_FOR)}")
    available = connect_lib.discover_skill_names(skills_root)
    spec = SPECIALIST_FOR[specialist]
    wanted = {"stock": [], "titan-core-only": [CORE], "titan-specialist-only": [spec],
              "titan-core-specialist": [CORE, spec], "titan": available}
    out = []
    cfg = connect_lib.load_config()
    for arm, names in wanted.items():
        missing = [n for n in names if n not in available]
        files = {n: connect_lib.collect_skill_files(skills_root / n, cfg) for n in names if n in available}
        errors, notes = connect_lib.check_sibling_references(files) if files else ([], [])
        entry = {"arm": arm, "skills": sorted(names), "excluded": sorted(set(available) - set(names)), "missing": missing,
                 "reference_errors": errors, "optional_helpers_unavailable": notes,
                 "notes": ["Fresh environment per arm; no GrokTitan files may be discoverable in the stock arm."
                           if arm == "stock" else "Host safety, permission and approval rules still apply."]}
        if arm == "titan-specialist-only":
            entry["notes"].append("Core's routing and its host-precedence statement are absent: this arm tests the specialist's value, not safety.")
        out.append(entry)
    return out


# ---------------------------------------------------------------- M10: configurations A-H (planned footprints)
import json  # noqa: E402

CONFIGS = ROOT / "benchmarks" / "suites" / "ablation-configs.json"
ROUTES = ROOT / "benchmarks" / "context" / "routes.json"
LOADINGS = ("none", "route", "eager", "phase")
SKILL_SETS = ("none", "core", "relevant-specialists", "core+relevant-specialists", "all")


def load_configs() -> dict:
    return json.loads(CONFIGS.read_text(encoding="utf-8"))


def config_errors(doc: dict | None = None) -> list[str]:
    doc = doc or load_configs()
    errs, seen = [], set()
    for c in doc.get("configurations", []):
        cid = c.get("id", "?")
        if cid in seen:
            errs.append(f"{cid}: duplicate id")
        seen.add(cid)
        if c.get("skills") not in SKILL_SETS:
            errs.append(f"{cid}: skills must be one of {SKILL_SETS}")
        if c.get("loading") not in LOADINGS:
            errs.append(f"{cid}: loading must be one of {LOADINGS}")
        if not c.get("guidance") or not c.get("limitations"):
            errs.append(f"{cid}: guidance and limitations are required")
        for ref in c.get("omit_references", []):
            if not (ROOT / "skills" / ref).is_file():
                errs.append(f"{cid}: omitted reference {ref} does not exist")
        if any(k in c for k in ("disable_host_rules", "skip_permissions", "bypass")):
            errs.append(f"{cid}: a configuration may not remove host safety, permission or approval rules")
    if sorted(seen) != list("ABCDEFGH"):
        errs.append("configurations must be exactly A-H")
    return errs


def _skills_for(cfg: dict, relevant: set[str], all_skills: list[str]) -> list[str]:
    s = cfg["skills"]
    if s == "none":
        return []
    if s == "core":
        return [CORE]
    if s == "relevant-specialists":
        return sorted(relevant)
    if s == "core+relevant-specialists":
        return sorted(relevant | {CORE})
    return list(all_skills)


def footprints(doc: dict | None = None) -> list[dict]:
    """Planned instruction footprint of every configuration on every representative route (est. tokens)."""
    sys.path.insert(0, str(ROOT / "benchmarks" / "harness"))
    import context_plan
    import titan_registry as tr
    doc = doc or load_configs()
    reg = tr.load(tr.DEFAULT_REGISTRY)
    skills_dir = ROOT / "skills"
    all_skills = connect_lib.discover_skill_names(skills_dir)
    l0 = {}
    for s in all_skills:
        meta_text = (skills_dir / s / "SKILL.md").read_text(encoding="utf-8")
        from validate_skills import parse_frontmatter
        meta, _ = parse_frontmatter(meta_text)
        l0[s] = context_plan.measure(f"{meta.get('name', '')}: {meta.get('description', '')}")["est_tokens"]
    rows = []
    for spec in json.loads(ROUTES.read_text(encoding="utf-8"))["routes"]:
        pl = context_plan.plan(spec, reg, skills_dir)
        req = {r["file"]: r["est_tokens"] for r in pl["required"]}
        dfr = {r["file"]: r["est_tokens"] for r in pl["deferred"]}
        relevant = {f.split("/", 1)[0] for f in list(req) + list(dfr)} - {CORE}
        for cfg in doc["configurations"]:
            enabled = _skills_for(cfg, relevant, all_skills)
            omit = set(cfg.get("omit_references", []))
            own = lambda f: f.split("/", 1)[0] in enabled  # noqa: E731
            r_in = {f: t for f, t in req.items() if own(f) and f not in omit}
            d_in = {f: t for f, t in dfr.items() if own(f) and f not in omit}
            if cfg["loading"] == "eager":
                r_in, d_in = {}, {}
                for s in enabled:
                    if s in relevant | {CORE}:
                        for p in [skills_dir / s / "SKILL.md", *sorted((skills_dir / s / "references").glob("*.md"))]:
                            r_in[f"{s}/{p.relative_to(skills_dir / s).as_posix()}"] = context_plan.measure(
                                context_plan.skill_text(p))["est_tokens"]
            l0_tokens = sum(l0[s] for s in enabled)
            row = {"config": cfg["id"], "route": spec["id"], "enabled_skills": enabled, "discovery_est_tokens": l0_tokens,
                   "required_est_tokens": sum(r_in.values()), "conditional_est_tokens": sum(d_in.values()),
                   "initial_est_tokens": l0_tokens + sum(r_in.values()),
                   "expanded_est_tokens": l0_tokens + sum(r_in.values()) + sum(d_in.values()),
                   "first_phase_est_tokens": pl["attribution"]["phases"]["first_phase_initial_est_tokens"]
                   if cfg["loading"] == "phase" else None,
                   "omitted_references": sorted(omit & (set(req) | set(dfr))),
                   "required_files": len(r_in), "deferred_files": len(d_in)}
            rows.append(row)
    return rows
