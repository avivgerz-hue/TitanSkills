#!/usr/bin/env python3
"""Deterministic Titan Core routing recommendation.

Input is *structured task metadata*, not free text. The semantic judgment of
"what kind of task is this" is made by the host agent (or a human); this tool
turns that judgment into a transparent, reproducible recommendation using the
registry: profile, capabilities to load, unavailable capabilities with their
fallback, required/recommended checks with platform availability, refinement
budget and the best completion status reachable on the platform.

Free-text fields (`description`, `id`) are accepted for record keeping and are
ignored by the routing logic, so text inside a task cannot change the route.

Usage:
    python3 tools/route.py task.json            # one task object or a list
    echo '{"category": "bugfix"}' | python3 tools/route.py -
    python3 tools/route.py task.json --registry other/registry.json

Exit code: 0 success, 1 invalid task, 2 unreadable input or registry.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import titan_registry as tr  # noqa: E402

LEVEL = {p: i for i, p in enumerate(tr.PROFILES)}
TASK_FIELDS = {"id", "description", "category", "platform", "profile", "include", "exclude",
               "host_capabilities", *tr.TASK_ENUMS, *tr.TASK_BOOLS}
REFINEMENT_PASSES = {"eco": 0, "balanced": 1, "apex": 2}
PLANNING = {"eco": "none (act directly)", "balanced": "short ordered plan when there are several steps",
            "apex": "written plan with acceptance criteria before editing"}
RECORD = {"eco": "not needed", "balanced": "compact record in the final report",
          "apex": "compact record in the final report"}


STRATEGIES = ("direct", "discover", "clarify", "debug", "measure-first", "architect", "explore", "staged",
              "incremental")
STAGED_CATEGORIES = ("new-app", "ui-creation", "visual-redesign", "multi-stage")
# Which phase each capability mostly serves. Flux (policy) and Core span every phase.
PHASE_OF = {"product": "discovery", "research": "discovery", "memory": "discovery", "design": "design",
            "engineering": "implementation", "workflow": "implementation", "verify": "verification"}
PHASES = ("discovery", "design", "implementation", "verification", "refinement")


class TaskError(ValueError):
    """Raised for invalid task metadata."""


def _raise(level: str, steps: int = 1) -> str:
    return tr.PROFILES[min(LEVEL[level] + steps, len(tr.PROFILES) - 1)]


def _lower(level: str, floor: str) -> str:
    return tr.PROFILES[max(LEVEL[level] - 1, LEVEL[floor])]


def validate_task(task: dict, reg: dict) -> None:
    if not isinstance(task, dict):
        raise TaskError("task must be a JSON object")
    unknown = set(task) - TASK_FIELDS
    if unknown:
        raise TaskError(f"unknown task fields: {sorted(unknown)}")
    for k in ("id", "description", "category", "platform", "profile"):
        if k in task and not isinstance(task[k], str):
            raise TaskError(f"{k} must be a string")
    if task.get("category") not in reg["categories"]:
        raise TaskError(f"category must be one of {sorted(reg['categories'])}")
    for k, allowed in tr.TASK_ENUMS.items():
        if k in task and task[k] not in allowed:
            raise TaskError(f"{k} must be one of {allowed}")
    for k in tr.TASK_BOOLS:
        if k in task and not isinstance(task[k], bool):
            raise TaskError(f"{k} must be true or false")
    if "profile" in task and task["profile"] not in tr.PROFILES:
        raise TaskError(f"profile must be one of {tr.PROFILES}")
    caps = tr.capability_map(reg)
    for k in ("include", "exclude"):
        val = task.get(k, [])
        if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
            raise TaskError(f"{k} must be a list of capability ids")
        bad = [x for x in val if x not in caps]
        if bad:
            raise TaskError(f"{k}: unknown capabilities {bad}")
    if "core" in task.get("exclude", []):
        raise TaskError("core cannot be excluded")
    if "platform" in task and task["platform"] not in reg["platforms"]:
        raise TaskError(f"platform must be one of {sorted(reg['platforms'])}")
    hc = task.get("host_capabilities", {})
    if not isinstance(hc, dict):
        raise TaskError("host_capabilities must be an object of capability -> available|unavailable")
    for k, v in hc.items():
        if k not in reg["host_capabilities"]:
            raise TaskError(f"host_capabilities: unknown capability '{k}'")
        if v not in ("available", "unavailable"):
            raise TaskError(f"host_capabilities['{k}'] must be 'available' or 'unavailable'")


def select_profile(task: dict, reg: dict) -> tuple[str, list[str], list[str]]:
    """Return (profile, rationale, notes)."""
    why: list[str] = []
    notes: list[str] = []
    cat = reg["categories"][task["category"]]
    if task["category"] == "question":
        p = "eco"
        why.append("question: answer directly")
    elif "complexity" in task:
        p = {"small": "eco", "moderate": "balanced", "substantial": "apex"}[task["complexity"]]
        why.append(f"complexity {task['complexity']} -> {p}")
    else:
        p = cat["base_profile"]
        why.append(f"no complexity given; category default {p}")
    floor = "eco"
    if task.get("risk") == "high":
        floor = "balanced"
        new = max(_raise(p), floor, key=LEVEL.get)
        why.append(f"high risk raises {p} -> {new} (floor balanced)")
        p = new
    if task.get("uncertainty") == "high" and p == "eco":
        p = "balanced"
        why.append("high uncertainty raises eco -> balanced")
    if task.get("quality_bar") == "premium" and p != "apex":
        why.append(f"premium quality bar raises {p} -> apex")
        p = "apex"
    if task.get("budget") == "limited":
        new = _lower(p, floor)
        if new != p:
            why.append(f"limited budget lowers {p} -> {new} (not below {floor})")
        p = new
    if "profile" in task:
        user = task["profile"]
        if user != p:
            why.append(f"user override: {p} -> {user}")
        if LEVEL[user] < LEVEL[floor]:
            notes.append(f"Risk suggests at least {floor}; required checks are retained under {user}.")
        p = user
    return p, why, notes


def _condition_applies(cond: dict, task: dict) -> bool:
    cat = task["category"]
    if "only_categories" in cond and cat not in cond["only_categories"]:
        return False
    if cat in cond.get("except_categories", []):
        return False
    return all(task.get(k) == v for k, v in cond["when"].items())


def host_status(cap_name: str, task: dict, platform: dict) -> str:
    """available | unavailable | verify_first"""
    override = task.get("host_capabilities", {}).get(cap_name)
    if override:
        return override
    declared = platform["capabilities"].get(cap_name, "unknown")
    if declared in ("documented", "observed"):
        return "available"
    if declared == "unavailable":
        return "unavailable"
    return "verify_first"


def recommend_strategy(task: dict, category: str, profile: str) -> dict:
    """Deterministic strategy suggestion from structured metadata. It does not read or understand the request.

    The host agent still judges whether the metadata is right; this makes the choice transparent and repeatable."""
    complexity = task.get("complexity", "moderate")
    risk = task.get("risk", "low")
    uncertainty = task.get("uncertainty", "low")
    why: list[str] = []
    extra: list[str] = []
    if category == "question":
        primary = "direct"
        why.append("question: answer from evidence, no workflow")
    elif category in ("bugfix",):
        primary = "debug"
        why.append("bugfix: reproduce, one hypothesis at a time")
    elif category == "performance":
        primary = "measure-first"
        why.append("performance: measure before changing")
    elif category == "architecture":
        primary = "architect"
        why.append("architecture: record alternatives and reversibility before building")
    elif category == "research":
        primary = "discover"
        why.append("research: sources first, then synthesis")
    elif category == "refactor":
        primary = "incremental"
        why.append("refactor: small verified steps that preserve behaviour")
    elif category in STAGED_CATEGORIES or complexity == "substantial":
        primary = "staged"
        why.append("substantial or multi-part deliverable: working vertical slice first, then dependent parts")
    else:
        primary = "direct"
        why.append(f"{category} at {complexity} complexity: act directly with a proportionate check")
    if primary == "direct" and complexity == "small" and uncertainty == "low":
        why.append("small and well understood: no planning artifact")
    if uncertainty == "high" and primary != "discover":
        extra.append("discover")
        why.append("high uncertainty: gather project evidence before choosing; ask the user only about essential ambiguity")
    elif uncertainty == "medium" and category not in ("question", "small-fix"):
        why.append("medium uncertainty: state assumptions you proceed on")
    ui = category in ("ui-creation", "visual-redesign") or task.get("ui_affected") is True
    if ui and category in ("ui-creation", "visual-redesign", "new-app") \
            and (task.get("quality_bar") == "premium" or complexity == "substantial"):
        extra.append("explore")
        why.append("premium or substantial interface: weigh visual directions in the brief before building")
    if category == "visual-redesign":
        extra.append("incremental")
        why.append("redesign keeps existing behaviour and brand: change in verified steps and preserve what works")
    if risk == "high" or (category in ("bugfix", "refactor", "performance") and complexity != "small"):
        extra.append("incremental")
    if risk == "high":
        why.append("high risk: smaller steps and independent verification before completion")
    extra = list(dict.fromkeys(e for e in extra if e and e != primary))
    plan = "none"
    if profile != "eco" and (primary in ("staged", "architect") or complexity == "substantial"):
        plan = "task-plan" if profile == "apex" and complexity == "substantial" else "short ordered plan"
    elif profile != "eco" and complexity == "moderate" and primary in ("incremental", "debug", "measure-first"):
        plan = "short ordered plan"
    return {"primary": primary, "also": extra, "planning_artifact": plan,
            "independent_verification": bool(risk == "high" or (profile == "apex" and primary == "staged")),
            "why": why,
            "note": "Recommendation from structured metadata, not understanding of the request. Do not write a "
                    "visible plan unless the planning_artifact says so or the user asks."}


def phase_plan(result: dict, reg: dict) -> dict:
    """Group the route's capabilities and references by task phase (planning only).

    This is a behavioural and planning aid: it does not remove anything from the host's context."""
    caps = tr.capability_map(reg)
    by_skill = {c.get("skill", "titan-core"): c["id"] for c in caps.values()}
    selected = result["capabilities"]["primary"] + result["capabilities"]["supporting"]
    staged = result["strategy"]["primary"] == "staged" or result["strategy"]["also"] == ["explore"]
    refs = {}
    for shown in result["load"] + result["on_demand"]:
        refs.setdefault(by_skill.get(shown.split("/")[0], "core"), []).append(shown)
    phases = []
    if not staged:
        phases.append({"phase": "work", "capabilities": ["core"] + selected,
                       "references_now": result["load"], "deferred_references": result["on_demand"]})
        applicable = {"work"}
    else:
        order = [p for p in PHASES if p != "refinement"]
        applicable = set()
        for ph in order:
            members = [c for c in selected if PHASE_OF.get(c) == ph]
            if not members:
                continue
            applicable.add(ph)
            phases.append({"phase": ph, "capabilities": members,
                           "references_now": [r for c in members for r in refs.get(c, []) if r in result["load"]],
                           "deferred_references": [r for c in members for r in refs.get(c, []) if r in result["on_demand"]]})
        if "flux" in selected:
            phases.append({"phase": "all", "capabilities": ["flux"], "references_now": refs.get("flux", []),
                           "deferred_references": []})
        phases.append({"phase": "refinement", "capabilities": [],
                       "references_now": [], "deferred_references": [],
                       "note": "Load only the capability whose check found a concrete deficiency."})
    retained = ["brief and journeys (product)", "design direction and tokens (design)", "architecture and decisions "
                "(engineering)", "acceptance contract and evidence (verify)", "source records (research)"]
    return {"phases": phases,
            "retained_artifacts": retained if staged else [],
            "note": "Planning aid. The host may keep earlier phases in context; nothing here unloads tokens. "
                    "Pass established artifacts forward instead of re-deriving them (see docs/capability-handoffs.md)."}


def route(task: dict, reg: dict) -> dict:
    validate_task(task, reg)
    caps = tr.capability_map(reg)
    cat_name = task["category"]
    cat = reg["categories"][cat_name]
    platform_id = task.get("platform", "generic")
    platform = reg["platforms"][platform_id]
    profile, why, notes = select_profile(task, reg)

    primary = list(cat["primary"])
    supporting = list(cat["supporting"])
    required = list(cat["required"])
    recommended = list(cat["recommended"])
    applied = []
    for cond in reg["conditions"]:
        if _condition_applies(cond, task):
            applied.append(cond["id"])
            for c in cond.get("add_supporting", []):
                if c not in primary and c not in supporting:
                    supporting.append(c)
            required += [c for c in cond.get("add_required", []) if c not in required]
            recommended += [c for c in cond.get("add_recommended", []) if c not in recommended]
    if applied:
        why.append("conditions applied: " + ", ".join(applied))
    for c in task.get("include", []):
        if c not in primary and c not in supporting and c != "core":
            supporting.append(c)
            why.append(f"user include: {c}")
    excluded = list(dict.fromkeys(task.get("exclude", [])))
    for c in excluded:
        primary = [x for x in primary if x != c]
        supporting = [x for x in supporting if x != c]
    if excluded:
        why.append("user exclude: " + ", ".join(excluded))
    if "verify" in excluded:
        notes.append("Excluding verify skips its reference files only; required checks still apply.")

    # dependencies (transitive), never re-adding excluded ones
    changed = True
    while changed:
        changed = False
        for c in list(primary + supporting):
            for dep in caps[c]["depends_on"]:
                if dep in excluded:
                    note = f"{dep} is excluded although {c} depends on it; {c} works with reduced support."
                    if note not in notes:
                        notes.append(note)
                    continue
                if dep not in primary and dep not in supporting:
                    supporting.append(dep)
                    why.append(f"{dep} added as dependency of {c}")
                    changed = True

    selected = ["core"] + [c for c in primary + supporting if c != "core"]
    load, on_demand, unavailable = [], [], []
    for cid in selected:
        cap = caps[cid]
        reason = None
        if cap["status"] not in tr.LOADABLE:
            reason = "not implemented yet; follow the Core baseline in SKILL.md"
        elif platform_id not in cap["platforms"]:
            reason = f"not supported on {platform_id}"
        else:
            missing = [h for h in cap["requires_host"] if host_status(h, task, platform) == "unavailable"]
            if missing:
                reason = f"host lacks {', '.join(missing)}"
        if reason:
            unavailable.append({"id": cid, "reason": reason})
            continue
        # Core's own SKILL.md is already loaded; a sibling skill's SKILL.md is its entry point.
        for r in cap["references"]:
            shown = tr.display_ref(cap, r)
            if shown == "SKILL.md":
                continue
            if cid != "core" and tr.loads_up_front(cap, r, profile):
                load.append(shown)
            else:
                on_demand.append(shown)

    recommended = [c for c in recommended if c not in required]
    def check_entry(name: str, level: str) -> dict:
        spec = reg["checks"][name]
        statuses = [host_status(h, task, platform) for h in spec["requires"]]
        if "unavailable" in statuses:
            avail = "unsupported"
        elif "verify_first" in statuses:
            avail = "verify_first"
        else:
            avail = "available"
        entry = {"id": name, "level": level, "dimension": spec["dimension"], "availability": avail, "how": spec["how"]}
        if avail != "available" and spec.get("fallback"):
            entry["fallback"] = spec["fallback"]
        return entry

    rec_level = "optional" if profile == "eco" else "recommended"
    checks = [check_entry(c, "required") for c in required] + [check_entry(c, rec_level) for c in recommended]
    ceiling = "completed_verified"
    if any(c["level"] == "required" and c["availability"] == "unsupported" for c in checks):
        ceiling = "completed_limited_verification"
        notes.append("A required check cannot run on this platform; report its fallback and limited verification.")

    return {
        "task_id": task.get("id"),
        "category": cat_name,
        "platform": platform_id,
        "profile": profile,
        "planning": PLANNING[profile],
        "capabilities": {
            "primary": [c for c in primary if c not in [u["id"] for u in unavailable]],
            "supporting": [c for c in supporting if c not in [u["id"] for u in unavailable]],
            "unavailable": unavailable,
            "excluded": excluded,
        },
        "load": load,
        "on_demand": on_demand,
        "checks": checks,
        "refinement_passes": REFINEMENT_PASSES[profile],
        "execution_record": RECORD[profile],
        "strategy": recommend_strategy(task, cat_name, profile),
        "completion_ceiling": ceiling,
        "rationale": why,
        "notes": notes,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Recommend a Titan Core route from structured task metadata.")
    parser.add_argument("task", help="path to a JSON task object or list, or '-' for stdin")
    parser.add_argument("--registry", default=str(tr.DEFAULT_REGISTRY))
    parser.add_argument("--phases", action="store_true", help="also group capabilities and references by task phase")
    args = parser.parse_args(argv)
    try:
        reg = tr.load(args.registry)
    except tr.RegistryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    errors = tr.validate(reg, Path(args.registry).parent)
    if errors:
        print("error: registry is invalid; run tools/titan_registry.py", file=sys.stderr)
        return 2
    try:
        raw = sys.stdin.read() if args.task == "-" else Path(args.task).read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: cannot read task: {exc}", file=sys.stderr)
        return 2
    tasks = data if isinstance(data, list) else [data]
    try:
        out = [route(t, reg) for t in tasks]
        if args.phases:
            for r in out:
                r["phase_plan"] = phase_plan(r, reg)
    except TaskError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(out if isinstance(data, list) else out[0], indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
