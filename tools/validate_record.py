#!/usr/bin/env python3
"""Validate a Titan Core execution record and its acceptance criteria.

An execution record is an optional, local, minimal JSON summary of a task's
outcome (see skills/titan-core/references/completion-report.md). This tool checks
that the claimed status is consistent with the recorded evidence, that no
measurement is invented, and that the record holds no prompts, transcripts or
secrets.

Usage:
    python3 tools/validate_record.py record.json [--registry path] [--json]
Exit code: 0 valid, 1 invalid, 2 unreadable input.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import titan_registry as tr  # noqa: E402

STATUSES = ("completed_verified", "completed_limited_verification", "partial", "blocked", "failed")
RESULTS = ("passed", "failed", "not_run", "unsupported", "blocked", "inconclusive")
UNVERIFIED = ("not_run", "unsupported", "blocked", "inconclusive")  # same vocabulary as titan-verify
LEVELS = ("required", "recommended", "optional")
TOP_FIELDS = {"status", "category", "profile", "platform", "capabilities", "checks", "acceptance",
              "measurements", "limitations", "follow_ups", "summary"}
REQUIRED_TOP = {"status", "checks"}
CHECK_FIELDS = {"id", "level", "result", "evidence", "reason"}
AC_FIELDS = {"id", "description", "met", "verified_by", "evidence"}
MEASURE_FIELDS = {"value", "unit", "source"}
FORBIDDEN_KEY_RE = re.compile(
    r"prompt|transcript|messages|reasoning|chain_of_thought|conversation|password|passwd|secret|"
    r"credential|api_?key|(^|_)token$|bearer|cookie|session_?id|e_?mail", re.I)
SECRET_PATTERNS = [
    re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"),                      # OpenAI/Anthropic-style keys
    re.compile(r"\bxai-[A-Za-z0-9_-]{16,}"),                     # xAI keys
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),                         # AWS access key id
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}"),                  # GitHub tokens
    re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}"),               # Slack tokens
    re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),                     # Google API keys
    re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"),  # JWTs
    re.compile(r"\b(Bearer|Basic)\s+[A-Za-z0-9._~+/=-]{16,}", re.I),  # Authorization header values
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.(com|org|net|io|ai|dev|co|edu|gov|me|app)\b", re.I),
]
SUMMARY_MAX_CHARS = 600


def _walk(obj, path="$"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield f"{path}.{k}", k, v
            yield from _walk(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk(v, f"{path}[{i}]")


def privacy_errors(rec) -> list[str]:
    errs = []
    for path, key, val in _walk(rec):
        if isinstance(key, str) and FORBIDDEN_KEY_RE.search(key):
            errs.append(f"{path}: field '{key}' is not allowed in a record (no prompts, transcripts or secrets)")
        if isinstance(val, str):
            for pat in SECRET_PATTERNS:
                if pat.search(val):
                    errs.append(f"{path}: value looks like a secret or personal data; remove it")
                    break
    return errs


def _text(value) -> str:
    """Return stripped text for a string value; anything else counts as empty."""
    return value.strip() if isinstance(value, str) else ""


def validate(rec, reg: dict | None = None) -> list[str]:
    if not isinstance(rec, dict):
        return ["record must be a JSON object"]
    errs: list[str] = []
    unknown = set(rec) - TOP_FIELDS
    if unknown:
        errs.append(f"unknown fields: {sorted(unknown)}")
    missing = REQUIRED_TOP - set(rec)
    if missing:
        errs.append(f"missing fields: {sorted(missing)}")
    errs += privacy_errors(rec)
    status = rec.get("status")
    if status not in STATUSES:
        errs.append(f"status must be one of {STATUSES}")
    if "profile" in rec and rec["profile"] not in tr.PROFILES:
        errs.append(f"profile must be one of {tr.PROFILES}")
    if reg:
        if "category" in rec and rec["category"] not in reg["categories"]:
            errs.append(f"unknown category '{rec['category']}'")
        caps = tr.capability_map(reg)
        rec_caps = rec.get("capabilities", [])
        if not (isinstance(rec_caps, list) and all(isinstance(c, str) for c in rec_caps)):
            errs.append("capabilities must be a list of capability ids")
            rec_caps = []
        for c in rec_caps:
            if c not in caps:
                errs.append(f"unknown capability '{c}'")
            elif caps[c]["status"] not in tr.LOADABLE:
                errs.append(f"capability '{c}' is {caps[c]['status']} and cannot have been used")
    if isinstance(rec.get("summary"), str) and len(rec["summary"]) > SUMMARY_MAX_CHARS:
        errs.append(f"summary longer than {SUMMARY_MAX_CHARS} characters; keep records minimal")

    checks = rec.get("checks", [])
    if not isinstance(checks, list):
        return errs + ["checks must be a list"]
    ids = set()
    for i, c in enumerate(checks):
        where = f"checks[{i}]"
        if not isinstance(c, dict):
            errs.append(f"{where} must be an object")
            continue
        if set(c) - CHECK_FIELDS:
            errs.append(f"{where}: unknown fields {sorted(set(c) - CHECK_FIELDS)}")
        cid = c.get("id")
        if not isinstance(cid, str) or not cid:
            errs.append(f"{where}: id required")
        elif cid in ids:
            errs.append(f"{where}: duplicate check id '{cid}'")
        else:
            ids.add(cid)
            if reg and cid not in reg["checks"]:
                errs.append(f"{where}: unknown check '{cid}'")
        if c.get("level") not in LEVELS:
            errs.append(f"{where}: level must be one of {LEVELS}")
        if c.get("result") not in RESULTS:
            errs.append(f"{where}: result must be one of {RESULTS}")
        if c.get("result") == "passed" and not _text(c.get("evidence")):
            errs.append(f"{where}: a passed check needs evidence (command and actual result)")
        if c.get("result") in UNVERIFIED + ("failed",) and not (_text(c.get("reason")) or _text(c.get("evidence"))):
            errs.append(f"{where}: a {c.get('result')} check needs a reason")
        if (reg and c.get("result") == "unsupported" and cid in reg.get("checks", {})
                and not reg["checks"][cid]["requires"]):
            errs.append(f"{where}: '{cid}' needs no host tool, so it cannot be unsupported; run it or mark it not_run")

    if reg and rec.get("category") in reg.get("categories", {}):
        by_id_level = {c.get("id"): c.get("level") for c in checks if isinstance(c, dict)}
        for need in reg["categories"][rec["category"]]["required"]:
            if need not in by_id_level:
                errs.append(f"category '{rec['category']}' requires check '{need}', which is missing from the record")
            elif by_id_level[need] != "required":
                errs.append(f"check '{need}' is required for category '{rec['category']}' and cannot be recorded as {by_id_level[need]}")
    required = [c for c in checks if isinstance(c, dict) and c.get("level") == "required"]
    failed_req = [c.get("id") for c in required if c.get("result") == "failed"]
    unrun_req = [c.get("id") for c in required if c.get("result") in UNVERIFIED]
    if status in ("completed_verified", "completed_limited_verification") and failed_req:
        errs.append(f"status {status} is not allowed: required checks failed {failed_req}")
    if status == "completed_verified" and unrun_req:
        errs.append(f"status completed_verified is not allowed: required checks were not verified {unrun_req}; "
                    "use completed_limited_verification")
    if status == "completed_verified" and not required:
        errs.append("status completed_verified needs at least one required check that passed")
    if status == "completed_limited_verification" and not rec.get("limitations"):
        errs.append("completed_limited_verification needs limitations naming what was not verified")
    if status in ("partial", "blocked", "failed") and not (rec.get("limitations") or rec.get("follow_ups")):
        errs.append(f"status {status} needs limitations or follow_ups saying what remains")

    acs = rec.get("acceptance", [])
    if not isinstance(acs, list):
        errs.append("acceptance must be a list")
        acs = []
    errs += validate_acceptance(acs, ids)
    if status == "completed_verified":
        unmet = [a.get("id") for a in acs if isinstance(a, dict) and a.get("met") is not True]
        if unmet:
            errs.append(f"status completed_verified is not allowed: acceptance criteria not met {unmet}")
        by_id = {c.get("id"): c for c in checks if isinstance(c, dict)}
        for a in acs:
            if isinstance(a, dict) and a.get("met") is True:
                if not any(by_id.get(v, {}).get("result") == "passed" for v in a.get("verified_by", [])):
                    errs.append(f"acceptance '{a.get('id')}' is met but no verifying check passed")

    meas = rec.get("measurements", {})
    if not isinstance(meas, dict):
        errs.append("measurements must be an object")
    else:
        for k, v in meas.items():
            if v == "unavailable":
                continue
            if not isinstance(v, dict) or set(v) - MEASURE_FIELDS or "value" not in v or "source" not in v:
                errs.append(f"measurements.{k}: use \"unavailable\" or {{value, unit, source}} from a tool")
            elif not isinstance(v["value"], (int, float)) or isinstance(v["value"], bool):
                errs.append(f"measurements.{k}.value must be a number")
            elif not str(v["source"]).strip():
                errs.append(f"measurements.{k}.source must name the tool that reported it")
    for k in ("limitations", "follow_ups"):
        if k in rec and not (isinstance(rec[k], list) and all(isinstance(x, str) for x in rec[k])):
            errs.append(f"{k} must be a list of strings")
    return errs


def validate_acceptance(acs: list, check_ids: set[str]) -> list[str]:
    """Validate acceptance criteria on their own (also usable before work starts)."""
    errs = []
    seen = set()
    for i, a in enumerate(acs):
        where = f"acceptance[{i}]"
        if not isinstance(a, dict):
            errs.append(f"{where} must be an object")
            continue
        if set(a) - AC_FIELDS:
            errs.append(f"{where}: unknown fields {sorted(set(a) - AC_FIELDS)}")
        aid = a.get("id")
        if not isinstance(aid, str) or not aid:
            errs.append(f"{where}: id required")
        elif aid in seen:
            errs.append(f"{where}: duplicate id '{aid}'")
        seen.add(aid)
        desc = a.get("description")
        if not isinstance(desc, str) or len(desc.split()) < 3:
            errs.append(f"{where}: description must state an observable outcome (3+ words)")
        vb = a.get("verified_by", [])
        if not isinstance(vb, list) or not vb:
            errs.append(f"{where}: verified_by must list at least one check id")
        else:
            for v in vb:
                if v not in check_ids:
                    errs.append(f"{where}: verified_by references unknown check '{v}'")
        if "met" in a and not isinstance(a["met"], bool):
            errs.append(f"{where}: met must be true or false")
    return errs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate a Titan Core execution record.")
    parser.add_argument("record")
    parser.add_argument("--registry", default=str(tr.DEFAULT_REGISTRY))
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        rec = json.loads(Path(args.record).read_text(encoding="utf-8"))
        reg = tr.load(args.registry)
    except json.JSONDecodeError as exc:
        print(f"error: {args.record} is not valid JSON: {exc}", file=sys.stderr)
        return 2
    except (OSError, tr.RegistryError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    errs = validate(rec, reg)
    if args.json:
        print(json.dumps({"valid": not errs, "errors": errs}, indent=2))
    else:
        print("OK" if not errs else "\n".join(f"ERROR {e}" for e in errs))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
