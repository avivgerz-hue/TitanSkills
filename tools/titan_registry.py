#!/usr/bin/env python3
"""Load and validate the Titan Core capability registry.

The registry (skills/titan-core/registry.json) is the single source of truth
for capabilities, task categories, conditional routing rules, quality checks
and declared platform capabilities. This module only reads files inside the
skill directory; it performs no network access and writes nothing.

Usage:
    python3 tools/titan_registry.py              # validate the shipped registry
    python3 tools/titan_registry.py --json       # machine-readable result
    python3 tools/titan_registry.py path/to/registry.json

Exit code: 0 valid, 1 invalid, 2 unreadable input.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REGISTRY = ROOT / "skills" / "titan-core" / "registry.json"

STATUSES = ("implemented", "partial", "planned")
LOADABLE = ("implemented", "partial")
PROFILES = ("eco", "balanced", "apex")
PLATFORM_STATUSES = ("documented", "observed", "unverified", "unknown", "unavailable")
DIMENSIONS = ("correctness", "functional", "reliability", "maintainability", "visual", "accessibility",
              "performance", "evidence", "completeness", "requirements", "security")
TASK_ENUMS = {
    "complexity": ("small", "moderate", "substantial"),
    "risk": ("low", "medium", "high"),
    "uncertainty": ("low", "medium", "high"),
    "quality_bar": ("standard", "premium"),
    "budget": ("normal", "limited"),
}
TASK_BOOLS = ("ui_affected", "needs_external_sources", "multi_session")
ID_RE = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
CAP_FIELDS = {
    "id": str, "name": str, "purpose": str, "status": str, "platforms": list, "requires_host": list,
    "activate_when": list, "skip_when": list, "categories": list, "depends_on": list, "optional": list,
    "load_from_profile": str, "references": list, "planned_references": list, "outputs": list,
    "verification": list, "resources": str, "limitations": list,
}

OPTIONAL_CAP_FIELDS = {
    "skill": str,  # sibling skill folder that holds the capability's files
    # ref -> lowest profile that loads it up front; below that it is offered on demand
    "reference_profiles": dict,
}


ON_DEMAND = "on_demand"  # reference_profiles value: listed, never loaded up front (context level L3)


def loads_up_front(cap: dict, ref: str, profile: str) -> bool:
    """True when the route loads `ref` up front for this profile."""
    minp = ref_min_profile(cap, ref)
    return minp != ON_DEMAND and PROFILES.index(profile) >= PROFILES.index(minp)


def ref_min_profile(cap: dict, ref: str) -> str:
    """Lowest profile at which a reference is loaded up front, or ON_DEMAND."""
    own = cap.get("reference_profiles", {}).get(ref)
    if own == ON_DEMAND:
        return ON_DEMAND
    base = cap.get("load_from_profile", "eco")
    if own in PROFILES and PROFILES.index(own) > PROFILES.index(base):
        return own
    return base
HOME_SKILL = "titan-core"


def capability_dir(cap: dict, skill_dir: Path) -> Path:
    """Directory that a capability's unqualified references are relative to."""
    return skill_root(cap.get("skill") or Path(skill_dir).name, skill_dir)


def skill_root(skill: str, skill_dir: Path) -> Path:
    """Folder of a skill, given the folder of the registry's own skill."""
    return Path(skill_dir) if skill == Path(skill_dir).name else Path(skill_dir).parent / skill


def ref_home(cap: dict, ref: str) -> tuple[str, str]:
    """Split a reference into (skill, path).

    A reference is relative to the capability's skill (``skill`` field, default
    titan-core), or qualified as ``<skill>:<path>`` when the file belongs to
    another skill, e.g. Core's quality governor used by the titan-verify capability.
    """
    if ":" in ref:
        skill, path = ref.split(":", 1)
        return skill, path
    return cap.get("skill") or HOME_SKILL, ref


def ref_path(cap: dict, ref: str, skill_dir: Path) -> Path:
    skill, path = ref_home(cap, ref)
    return skill_root(skill, skill_dir) / path


def display_ref(cap: dict, ref: str) -> str:
    """Reference path as shown to agents: relative to titan-core, or '<skill>/<path>' for another skill."""
    skill, path = ref_home(cap, ref)
    return path if skill == HOME_SKILL else f"{skill}/{path}"


class RegistryError(Exception):
    """Raised when the registry cannot be read or parsed."""


def load(path: Path | str = DEFAULT_REGISTRY) -> dict:
    path = Path(path)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise RegistryError(f"cannot read {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise RegistryError(f"invalid JSON in {path}: {exc}") from exc


def capability_map(reg: dict) -> dict[str, dict]:
    return {c["id"]: c for c in reg.get("capabilities", []) if isinstance(c, dict) and "id" in c}


def find_cycle(graph: dict[str, list[str]]) -> list[str] | None:
    """Return one dependency cycle as a list of ids, or None."""
    WHITE, GREY, BLACK = 0, 1, 2
    colour = {n: WHITE for n in graph}
    stack: list[str] = []

    def visit(node: str) -> list[str] | None:
        colour[node] = GREY
        stack.append(node)
        for nxt in graph.get(node, []):
            if nxt not in colour:
                continue
            if colour[nxt] == GREY:
                return stack[stack.index(nxt):] + [nxt]
            if colour[nxt] == WHITE:
                found = visit(nxt)
                if found:
                    return found
        stack.pop()
        colour[node] = BLACK
        return None

    for n in graph:
        if colour[n] == WHITE:
            found = visit(n)
            if found:
                return found
    return None


def validate(reg: dict, skill_dir: Path | None = None) -> list[str]:
    """Return a list of error strings; empty means valid."""
    errors: list[str] = []
    skill_dir = Path(skill_dir) if skill_dir else DEFAULT_REGISTRY.parent
    for key in ("schema_version", "capabilities", "categories", "conditions", "checks", "host_capabilities", "platforms"):
        if key not in reg:
            errors.append(f"missing top-level key '{key}'")
    if errors:
        return errors

    host_caps = reg["host_capabilities"]
    platforms = reg["platforms"]
    checks = reg["checks"]
    categories = reg["categories"]

    # capabilities
    seen: set[str] = set()
    for i, cap in enumerate(reg["capabilities"]):
        where = f"capabilities[{i}]"
        if not isinstance(cap, dict):
            errors.append(f"{where}: must be an object")
            continue
        for field, typ in CAP_FIELDS.items():
            if field not in cap:
                errors.append(f"{where}: missing field '{field}'")
            elif not isinstance(cap[field], typ):
                errors.append(f"{where}: field '{field}' must be {typ.__name__}")
        for field, typ in OPTIONAL_CAP_FIELDS.items():
            if field in cap and not isinstance(cap[field], typ):
                errors.append(f"{where}: field '{field}' must be {typ.__name__}")
        extra = set(cap) - set(CAP_FIELDS) - set(OPTIONAL_CAP_FIELDS)
        if extra:
            errors.append(f"{where}: unknown fields {sorted(extra)}")
        cid = cap.get("id", "")
        if not isinstance(cid, str) or not ID_RE.match(cid):
            errors.append(f"{where}: invalid id {cid!r}")
            continue
        if cid in seen:
            errors.append(f"duplicate capability id '{cid}'")
        seen.add(cid)
        where = f"capability '{cid}'"
        if cap.get("status") not in STATUSES:
            errors.append(f"{where}: status must be one of {STATUSES}")
        if cap.get("load_from_profile") not in PROFILES:
            errors.append(f"{where}: load_from_profile must be one of {PROFILES}")
        rp = cap.get("reference_profiles", {})
        if isinstance(rp, dict):
            for ref, prof in rp.items():
                if ref not in cap.get("references", []):
                    errors.append(f"{where}: reference_profiles names '{ref}', which is not in references")
                if prof == ON_DEMAND:
                    continue
                if prof not in PROFILES:
                    errors.append(f"{where}: reference_profiles['{ref}'] must be one of {PROFILES + (ON_DEMAND,)}")
                elif cap.get("load_from_profile") in PROFILES and \
                        PROFILES.index(prof) <= PROFILES.index(cap["load_from_profile"]):
                    errors.append(f"{where}: reference_profiles['{ref}'] must be above load_from_profile")
        for p in cap.get("platforms", []):
            if p not in platforms:
                errors.append(f"{where}: unknown platform '{p}'")
        for h in cap.get("requires_host", []):
            if h not in host_caps:
                errors.append(f"{where}: unknown host capability '{h}'")
        for c in cap.get("categories", []):
            if c != "*" and c not in categories:
                errors.append(f"{where}: unknown category '{c}'")
        refs = cap.get("references", [])
        base = skill_dir
        if isinstance(cap.get("skill"), str):
            if not ID_RE.match(cap["skill"]):
                errors.append(f"{where}: invalid skill folder name {cap['skill']!r}")
            else:
                base = capability_dir(cap, skill_dir)
                if cap.get("status") in LOADABLE and not (base / "SKILL.md").is_file():
                    errors.append(f"{where}: skill folder '{cap['skill']}' has no SKILL.md")
        if cap.get("status") in LOADABLE:
            if not refs:
                errors.append(f"{where}: {cap['status']} capability must list references")
            for r in refs:
                if not isinstance(r, str):
                    errors.append(f"{where}: references must be strings")
                    continue
                skill, path = ref_home(cap, r)
                if not ID_RE.match(skill) or not path or path.startswith("/") or ".." in Path(path).parts:
                    errors.append(f"{where}: invalid reference '{r}' (use a relative path or '<skill>:<path>')")
                elif not ref_path(cap, r, skill_dir).exists():
                    errors.append(f"{where}: reference '{r}' does not exist")
        elif refs:
            errors.append(f"{where}: planned capability must not list loadable references (use planned_references)")
        for r in cap.get("planned_references", []):
            if (base / r).exists() and cap.get("status") == "planned":
                errors.append(f"{where}: planned reference '{r}' exists; update status")

    ids = seen
    graph: dict[str, list[str]] = {}
    for cap in reg["capabilities"]:
        if not isinstance(cap, dict) or cap.get("id") not in ids:
            continue
        cid = cap["id"]
        for dep in cap.get("depends_on", []) + cap.get("optional", []):
            if dep not in ids:
                errors.append(f"capability '{cid}': unknown dependency '{dep}'")
            if dep == cid:
                errors.append(f"capability '{cid}': depends on itself")
        graph[cid] = [d for d in cap.get("depends_on", []) if d in ids]
    cycle = find_cycle(graph)
    if cycle:
        errors.append("circular dependency: " + " -> ".join(cycle))

    # categories
    for name, cat in categories.items():
        where = f"category '{name}'"
        if not ID_RE.match(name):
            errors.append(f"{where}: invalid name")
        for key in ("primary", "supporting", "required", "recommended"):
            if not isinstance(cat.get(key), list):
                errors.append(f"{where}: '{key}' must be a list")
        for cid in cat.get("primary", []) + cat.get("supporting", []):
            if cid not in ids:
                errors.append(f"{where}: unknown capability '{cid}'")
        overlap = set(cat.get("primary", [])) & set(cat.get("supporting", []))
        if overlap:
            errors.append(f"{where}: capability in both primary and supporting: {sorted(overlap)}")
        for chk in cat.get("required", []) + cat.get("recommended", []):
            if chk not in checks:
                errors.append(f"{where}: unknown check '{chk}'")
        if set(cat.get("required", [])) & set(cat.get("recommended", [])):
            errors.append(f"{where}: check listed as both required and recommended")
        if cat.get("base_profile") not in PROFILES:
            errors.append(f"{where}: base_profile must be one of {PROFILES}")

    # conditions
    allowed_when = set(TASK_ENUMS) | set(TASK_BOOLS)
    cond_ids: set[str] = set()
    for i, cond in enumerate(reg["conditions"]):
        where = f"condition '{cond.get('id', i)}'"
        if cond.get("id") in cond_ids:
            errors.append(f"{where}: duplicate id")
        cond_ids.add(cond.get("id"))
        when = cond.get("when")
        if not isinstance(when, dict) or not when:
            errors.append(f"{where}: 'when' must be a non-empty object")
            when = {}
        for k, v in when.items():
            if k not in allowed_when:
                errors.append(f"{where}: unknown task field '{k}'")
            elif k in TASK_BOOLS and not isinstance(v, bool):
                errors.append(f"{where}: '{k}' must be boolean")
            elif k in TASK_ENUMS and v not in TASK_ENUMS[k]:
                errors.append(f"{where}: invalid value {v!r} for '{k}'")
        for cid in cond.get("add_supporting", []):
            if cid not in ids:
                errors.append(f"{where}: unknown capability '{cid}'")
        for chk in cond.get("add_required", []) + cond.get("add_recommended", []):
            if chk not in checks:
                errors.append(f"{where}: unknown check '{chk}'")
        for c in cond.get("only_categories", []) + cond.get("except_categories", []):
            if c not in categories:
                errors.append(f"{where}: unknown category '{c}'")
        unknown_keys = set(cond) - {"id", "when", "add_supporting", "add_required", "add_recommended",
                                    "only_categories", "except_categories"}
        if unknown_keys:
            errors.append(f"{where}: unknown keys {sorted(unknown_keys)}")

    # checks
    for name, chk in checks.items():
        if chk.get("dimension") not in DIMENSIONS:
            errors.append(f"check '{name}': unknown dimension {chk.get('dimension')!r}")
        for h in chk.get("requires", []):
            if h not in host_caps:
                errors.append(f"check '{name}': unknown host capability '{h}'")
        if chk.get("requires") and not chk.get("fallback"):
            errors.append(f"check '{name}': a check that needs host tools must define a fallback")
        if not chk.get("how"):
            errors.append(f"check '{name}': missing 'how'")

    # platforms
    for pid, plat in platforms.items():
        caps = plat.get("capabilities", {})
        missing = set(host_caps) - set(caps)
        if missing:
            errors.append(f"platform '{pid}': missing capabilities {sorted(missing)}")
        for k, v in caps.items():
            if k not in host_caps:
                errors.append(f"platform '{pid}': unknown capability '{k}'")
            if v not in PLATFORM_STATUSES:
                errors.append(f"platform '{pid}': invalid status {v!r} for '{k}'")
        if not plat.get("source"):
            errors.append(f"platform '{pid}': missing source")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate the Titan Core capability registry.")
    parser.add_argument("path", nargs="?", default=str(DEFAULT_REGISTRY))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    path = Path(args.path)
    try:
        reg = load(path)
    except RegistryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    errors = validate(reg, path.parent)
    if args.json:
        print(json.dumps({"registry": str(path), "ok": not errors, "errors": errors}, indent=2))
    else:
        caps = capability_map(reg)
        summary = ", ".join(f"{c}={caps[c]['status']}" for c in caps)
        print(("OK   " if not errors else "FAIL ") + f"{path}  ({summary})")
        for e in errors:
            print(f"  error: {e}")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
