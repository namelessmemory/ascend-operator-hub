#!/usr/bin/env python3
# -*- coding: utf-8 -*-
'''Zero-dependency CLI query tool for V9 publicly-verifiable pure-empirical ascend-operator-hub.'''
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_readme import ROOT, load_yaml

DATA_DIR = ROOT / "data"
AGENTS_PATH = ROOT / "AGENTS.md"

SOC_FAMILIES = {
    "310p": "atlas-300i-duo",
    "310p3": "atlas-300i-duo",
    "atlas-300i-duo": "atlas-300i-duo",
    "910b": "atlas-a2",
    "910b1": "atlas-a2",
    "910b2": "atlas-a2",
    "910b3": "atlas-a2",
    "910b4": "atlas-a2",
    "atlas-a2": "atlas-a2",
    "910c": "atlas-a3",
    "atlas-a3": "atlas-a3",
    "ascend-950": "atlas-a5",
    "950": "atlas-a5",
    "atlas-a5": "atlas-a5",
}


def _parse_ver_tuple(ver: str) -> tuple[int, ...]:
    nums = re.findall(r"\d+", ver.split("+")[0])
    if not nums:
        return ()
    return tuple(int(x) for x in nums[:3])


def _soc_matches(item_socs: list[str], target: str | None, strict: bool) -> bool:
    if not target:
        return True
    t = target.strip().lower()
    lowered = [s.strip().lower() for s in item_socs]
    if t in lowered:
        return True
    if strict:
        return False
    t_fam = SOC_FAMILIES.get(t)
    if not t_fam:
        return False
    return any(SOC_FAMILIES.get(s) == t_fam for s in lowered)


def _cann_matches(specs: list[str], target: str | None, exact_only: bool = False) -> bool:
    if not target:
        return True
    t = target.strip().lower()
    if exact_only:
        return any(s.strip().lower() == t for s in specs)
    t_tuple = _parse_ver_tuple(t)
    for raw in specs:
        s = raw.strip().lower()
        if s in {"all", "*"}:
            return True
        if s == t:
            return True
        if s.endswith("+"):
            base_tuple = _parse_ver_tuple(s)
            if base_tuple and t_tuple:
                n = max(len(base_tuple), len(t_tuple))
                bt = base_tuple + (0,) * (n - len(base_tuple))
                tt = t_tuple + (0,) * (n - len(t_tuple))
                if tt >= bt:
                    return True
    return False


def _keyword_matches(obj: dict, keyword: str | None) -> bool:
    if not keyword:
        return True
    return keyword.strip().lower() in json.dumps(obj, ensure_ascii=False).lower()


def _load_or_rules() -> list[dict]:
    if not AGENTS_PATH.is_file():
        return []
    text = AGENTS_PATH.read_text(encoding="utf-8")
    parts = re.split(r"(?m)^##\s+(OR-\d+)\s+(.+)$", text)
    items = []
    for idx in range(1, len(parts), 3):
        rid = parts[idx].strip()
        title = parts[idx + 1].strip()
        body = re.split(r"(?m)^##\s+", parts[idx + 2])[0].strip()
        items.append({"id": rid, "title": title, "content": body})
    return items


def query(args) -> dict:
    shorthands = [
        ("redlines", args.redlines),
        ("skills", args.skills),
        ("traces", args.traces),
        ("limits", args.limits or args.hardware),
        ("rules", args.rules),
    ]
    chosen = [name for name, flag in shorthands if flag]
    if len(chosen) > 1:
        raise ValueError(f"Only one shorthand scope flag may be used at a time: {chosen}")
    scope = chosen[0] if chosen else args.scope
    if scope == "hardware":
        scope = "limits"

    result = {}

    if scope in ("all", "redlines"):
        items = load_yaml(DATA_DIR / "verified_redlines.yaml")["items"]
        matched = []
        for x in items:
            if not _soc_matches(x["soc"], args.soc, args.strict_soc):
                continue
            exact_only = x["permanence"] == "version_bug"
            if not _cann_matches(x["cann_affected"], args.cann, exact_only=exact_only):
                continue
            if args.provenance and x["provenance"] != args.provenance:
                continue
            if args.redline_class and x["redline_class"] != args.redline_class:
                continue
            if args.permanence and x["permanence"] != args.permanence:
                continue
            if not _keyword_matches(x, args.keyword):
                continue
            matched.append(x)
        result["redlines"] = matched

    if scope in ("all", "skills"):
        items = load_yaml(DATA_DIR / "empirical_skills.yaml")["items"]
        matched = []
        for x in items:
            if not _soc_matches(x["soc"], args.soc, args.strict_soc):
                continue
            if not _cann_matches(x["cann_versions"], args.cann, exact_only=False):
                continue
            if args.provenance and x["provenance"] != args.provenance:
                continue
            if args.kind and x["kind"] != args.kind:
                continue
            if args.grade and x["evidence_grade"] != args.grade:
                continue
            if args.op_class and args.op_class.lower() not in [c.lower() for c in x["op_class"]]:
                continue
            if not _keyword_matches(x, args.keyword):
                continue
            matched.append(x)
        result["skills"] = matched

    if scope in ("all", "traces"):
        items = load_yaml(DATA_DIR / "tuning_traces.yaml")["items"]
        matched = []
        for x in items:
            if not _soc_matches(x["soc"], args.soc, args.strict_soc):
                continue
            if not _cann_matches(x["cann_versions"], args.cann, exact_only=False):
                continue
            if args.provenance and x["provenance"] != args.provenance:
                continue
            if args.op_class and args.op_class.lower() not in [c.lower() for c in x["op_class"]]:
                continue
            if not _keyword_matches(x, args.keyword):
                continue
            matched.append(x)
        result["traces"] = matched

    if scope in ("all", "limits"):
        items = load_yaml(DATA_DIR / "measured_hw_limits.yaml")["items"]
        matched = []
        for x in items:
            if not _soc_matches(x["soc"], args.soc, args.strict_soc):
                continue
            if args.provenance and x["provenance"] != args.provenance:
                continue
            if not _keyword_matches(x, args.keyword):
                continue
            matched.append(x)
        result["limits"] = matched

    if scope in ("all", "rules"):
        items = _load_or_rules()
        matched = [x for x in items if _keyword_matches(x, args.keyword)]
        result["rules"] = matched

    return result


def _print_human(res: dict):
    for section, items in res.items():
        print(f"=== {section} ({len(items)}) ===")
        for x in items:
            print(f"- [{x.get('id', '')}] {x.get('title', '')}")
            if section == "redlines":
                print(f"  class={x['redline_class']} permanence={x['permanence']} cann={x['cann_affected']} prov={x['provenance']}")
                print(f"  FORBID: {x['forbidden_action']}")
                print(f"  SAFE:   {x['safe_alternative']}")
            elif section == "skills":
                print(f"  kind={x['kind']} grade={x['evidence_grade']} prov={x['provenance']} op={x['op_class']}")
                print(f"  e: {x['evidence']}")
            elif section == "traces":
                print(f"  final: {x['final_result']}")
            elif section == "limits":
                print(f"  {x['metric_class']}: {x['measured_value']}")
            elif section == "rules":
                print(f"  {x['content'].splitlines()[0] if x['content'] else ''}")


def main() -> int:
    p = argparse.ArgumentParser(description="Query V9 publicly-verifiable pure-empirical Ascend hub")
    p.add_argument("--scope", choices=["all", "redlines", "skills", "traces", "limits", "hardware", "rules"], default="all")
    p.add_argument("--redlines", action="store_true")
    p.add_argument("--skills", action="store_true")
    p.add_argument("--traces", action="store_true")
    p.add_argument("--limits", action="store_true")
    p.add_argument("--hardware", action="store_true", help="Alias for --limits")
    p.add_argument("--rules", action="store_true")
    p.add_argument("--soc", help="Filter by SoC / series (e.g., 310P, 910B, 910C, Ascend-950)")
    p.add_argument("--strict-soc", action="store_true", help="Disable family expansion")
    p.add_argument("--cann", help="Filter by CANN version (exact match for version_bug redlines)")
    p.add_argument("--kind", choices=["verified", "anti_pattern"])
    p.add_argument("--grade", choices=["L1", "L2"])
    p.add_argument("--provenance", choices=["first_party", "public_verified"])
    p.add_argument("--redline-class", choices=["compiler_bug_wa", "precision_wa", "illegal_access_oom", "hang_sync"])
    p.add_argument("--permanence", choices=["version_bug", "hw_isa_law"])
    p.add_argument("--op-class")
    p.add_argument("--keyword")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()

    try:
        res = query(args)
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        _print_human(res)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
