#!/usr/bin/env python3
"""Deterministic CLI to query Ascend Operator Hub YAML datasets and local knowledge docs.

Zero third-party dependencies (reuses loader and DATA_ORDER from build_readme.py).
Designed for both humans and AI Agents looking up resources by SoC, topic, tier,
type, or keyword.

Features:
- `--scope links|knowledge|all` (default: `links` for backward compatibility).
- Ascend generation alias expansion (`Atlas-A2 <-> 910B`, `Atlas-A3 <-> 910C`,
  `Atlas-A5 <-> Ascend-950`) and `generic` tool inclusion by default.
- `--include-ref` to also include `cross-platform` and `methodology-ref` entries
  when filtering by an Ascend SoC.
- `--strict-soc` to disable alias expansion, `generic`, and reference expansion.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_readme import (
    DATA_ORDER,
    EMPIRICAL_SKILLS_FILE,
    GRADE_ORDER,
    HARDWARE_BASELINES_FILE,
    KIND_ORDER,
    TIER_ORDER,
    REDLINE_CLASS_ORDER,
    TUNING_TRACES_FILE,
    VERIFIED_REDLINES_FILE,
    load_yaml_text,
)  # noqa: E402

SOC_EQUIVALENTS: dict[str, set[str]] = {
    "atlas-a2": {"atlas-a2", "910b", "910b1", "910b2", "910b3", "910b4"},
    "910b": {"atlas-a2", "910b", "910b1", "910b2", "910b3", "910b4"},
    "910b1": {"atlas-a2", "910b", "910b1"},
    "910b2": {"atlas-a2", "910b", "910b2"},
    "910b3": {"atlas-a2", "910b", "910b3"},
    "910b4": {"atlas-a2", "910b", "910b4"},
    "atlas-a3": {"atlas-a3", "910c"},
    "910c": {"atlas-a3", "910c"},
    "atlas-a5": {"atlas-a5", "ascend-950"},
    "ascend-950": {"atlas-a5", "ascend-950"},
}

KNOWLEDGE_SOC_TERMS: dict[str, tuple[str, ...]] = {
    "atlas-a2": ("atlas-a2", "atlas a2", "910b", "a2/a3", "a2"),
    "910b": ("atlas-a2", "atlas a2", "910b", "a2/a3", "a2"),
    "atlas-a3": ("atlas-a3", "atlas a3", "910c", "cloudmatrix384", "a2/a3", "a3"),
    "910c": ("atlas-a3", "atlas a3", "910c", "cloudmatrix384", "a2/a3", "a3"),
    "atlas-a5": ("atlas-a5", "atlas a5", "ascend-950", "ascend 950", "950dt", "950pr", "950", "a5"),
    "ascend-950": ("atlas-a5", "atlas a5", "ascend-950", "ascend 950", "950dt", "950pr", "950", "a5"),
}


def load_verified_redlines(repo_root: Path) -> list[dict[str, Any]]:
    path = repo_root / "data" / VERIFIED_REDLINES_FILE
    if not path.exists():
        return []
    doc = load_yaml_text(path.read_text(encoding="utf-8"), VERIFIED_REDLINES_FILE)
    return list(doc.get("items", []))


def filter_redlines(
    records: list[dict[str, Any]],
    *,
    soc: str | None = None,
    strict_soc: bool = False,
    cann: str | None = None,
    redline_class: str | None = None,
    permanence: str | None = None,
    keyword: str | None = None,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    soc_q = soc.lower() if soc else None
    rc_q = redline_class.lower() if redline_class else None
    perm_q = permanence.lower() if permanence else None
    kw_q = keyword.lower() if keyword else None
    if soc_q:
        allowed_socs = {soc_q} if (strict_soc or soc_q not in SOC_EQUIVALENTS) else (SOC_EQUIVALENTS[soc_q] | {"generic"})
    else:
        allowed_socs = set()
    for item in records:
        if soc_q and not any(s.lower() in allowed_socs for s in item.get("soc", [])):
            continue
        if cann and not cann_matches(str(item.get("cann", "")), cann):
            continue
        if rc_q and str(item.get("redline_class", "")).lower() != rc_q:
            continue
        if perm_q and str(item.get("permanence", "")).lower() != perm_q:
            continue
        if kw_q and kw_q not in json.dumps(item, ensure_ascii=False).lower():
            continue
        out.append(item)
    out.sort(key=lambda x: (REDLINE_CLASS_ORDER.get(str(x.get("redline_class", "")), 9), x.get("id", "")))
    return out


def _print_redlines(matches: list[dict[str, Any]]) -> None:
    if not matches:
        print("No matching verified redlines found.")
        return
    print(f"Found {len(matches)} verified absolute redline(s):\n")
    for it in matches:
        soc = ", ".join(it.get("soc", []))
        print(f"[REDLINE] [{it['redline_class']}] [{it['permanence']}] {it['id']} — {it['title']}")
        print(f"    Env:    {soc} | CANN {it['cann']} | verified: {it['verified_at']}")
        print(f"    Forbid: {it['prohibited_action']}")
        print(f"    Safe:   {it['safe_alternative']}")
        print(f"    Detect: {it['detection_cmd']}\n")


def load_hardware_baselines(repo_root: Path) -> list[dict[str, Any]]:
    path = repo_root / "data" / HARDWARE_BASELINES_FILE
    if not path.exists():
        return []
    doc = load_yaml_text(path.read_text(encoding="utf-8"), HARDWARE_BASELINES_FILE)
    return list(doc.get("items", []))


def load_tuning_traces(repo_root: Path) -> list[dict[str, Any]]:
    path = repo_root / "data" / TUNING_TRACES_FILE
    if not path.exists():
        return []
    doc = load_yaml_text(path.read_text(encoding="utf-8"), TUNING_TRACES_FILE)
    return list(doc.get("items", []))


def filter_generic_records(
    records: list[dict[str, Any]],
    *,
    soc: str | None = None,
    strict_soc: bool = False,
    keyword: str | None = None,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    soc_q = soc.lower() if soc else None
    kw_q = keyword.lower() if keyword else None
    if soc_q:
        allowed_socs = {soc_q} if (strict_soc or soc_q not in SOC_EQUIVALENTS) else (SOC_EQUIVALENTS[soc_q] | {"generic"})
    else:
        allowed_socs = set()
    for item in records:
        if soc_q and not any(s.lower() in allowed_socs for s in item.get("soc", [])):
            continue
        if kw_q and kw_q not in json.dumps(item, ensure_ascii=False).lower():
            continue
        out.append(item)
    return out


def load_empirical_skills(repo_root: Path) -> list[dict[str, Any]]:
    path = repo_root / "data" / EMPIRICAL_SKILLS_FILE
    if not path.exists():
        return []
    doc = load_yaml_text(path.read_text(encoding="utf-8"), EMPIRICAL_SKILLS_FILE)
    section = doc.get("section", EMPIRICAL_SKILLS_FILE)
    records: list[dict[str, Any]] = []
    for item in doc.get("items", []):
        rec = dict(item)
        rec["section"] = section
        rec["source_file"] = f"data/{EMPIRICAL_SKILLS_FILE}"
        records.append(rec)
    return records


def _parse_ver_tuple(ver: str) -> tuple[int, int] | None:
    m = re.match(r"^(\d+)(?:\.(\d+))?", ver.strip())
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2) or 0))


def cann_matches(item_cann: str, query_cann: str) -> bool:
    ic = item_cann.strip().lower()
    qc = query_cann.strip().lower()
    if ic == "generic" or qc == "generic":
        return True
    if qc in ic or ic in qc:
        return True
    q_ver = _parse_ver_tuple(qc)
    if q_ver is not None:
        for m in re.finditer(r"(\d+)(?:\.(\d+))?\+", ic):
            base_ver = (int(m.group(1)), int(m.group(2) or 0))
            if q_ver >= base_ver:
                return True
    return False


def filter_skills(
    records: list[dict[str, Any]],
    *,
    soc: str | None = None,
    strict_soc: bool = False,
    cann: str | None = None,
    op_class: str | None = None,
    kind: str | None = None,
    grade: str | None = None,
    tier: str | None = None,
    keyword: str | None = None,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    soc_q = soc.lower() if soc else None
    op_q = op_class.lower() if op_class else None
    kind_q = kind.lower() if kind else None
    grade_q = grade.upper() if grade else None
    tier_q = tier.upper() if tier else None
    kw_q = keyword.lower() if keyword else None

    if soc_q:
        if strict_soc or soc_q not in SOC_EQUIVALENTS:
            allowed_socs = {soc_q}
        else:
            allowed_socs = SOC_EQUIVALENTS[soc_q] | {"generic"}
    else:
        allowed_socs = set()

    for item in records:
        if soc_q and not any(s.lower() in allowed_socs for s in item.get("soc", [])):
            continue
        if cann and not cann_matches(str(item.get("cann", "")), cann):
            continue
        if op_q:
            classes = [c.lower() for c in item.get("op_class", [])]
            if "all" not in classes and op_q not in classes:
                continue
        if kind_q and str(item.get("kind", "")).lower() != kind_q:
            continue
        if grade_q and str(item.get("evidence_grade", "")).upper() != grade_q:
            continue
        if tier_q and str(item.get("tier", "")).upper() != tier_q:
            continue
        if kw_q:
            haystack = " ".join([
                str(item.get("id", "")),
                str(item.get("title", "")),
                str(item.get("condition", "")),
                str(item.get("strategy", "")),
                str(item.get("evidence", "")),
                str(item.get("cann", "")),
                str(item.get("source", "")),
                " ".join(str(x) for x in item.get("op_class", [])),
                " ".join(str(x) for x in item.get("soc", [])),
            ]).lower()
            if kw_q not in haystack:
                continue
        out.append(item)

    out.sort(key=lambda x: (KIND_ORDER.get(str(x.get("kind", "verified")), 9), GRADE_ORDER.get(str(x.get("evidence_grade", "L3")), 9), TIER_ORDER.get(str(x.get("tier", "A")), 9), x.get("id", "")))
    return out


def _print_skills(matches: list[dict[str, Any]]) -> None:
    if not matches:
        print("No matching empirical skills found.")
        return
    print(f"Found {len(matches)} empirical skill triple(s):\n")
    for item in matches:
        soc = ", ".join(item.get("soc", []))
        ops = ", ".join(item.get("op_class", []))
        print(f"[{item['tier']}] [{item['kind'].upper()}] {item['id']} — {item['title']}")
        print(f"    Env:  {soc} | CANN {item['cann']} | op_class: {ops} | src: {item['source']}")
        print(f"    (c)   {item['condition']}")
        print(f"    (s)   {item['strategy']}")
        print(f"    (e)   {item['evidence']}\n")


def load_all_items(repo_root: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for fname in DATA_ORDER:
        path = repo_root / "data" / fname
        doc = load_yaml_text(path.read_text(encoding="utf-8"), fname)
        section = doc.get("section", fname)
        for item in doc.get("items", []):
            rec = dict(item)
            rec["section"] = section
            rec["source_file"] = f"data/{fname}"
            records.append(rec)
    return records


def _compact_snippet(lines: list[str], max_chars: int = 320) -> str:
    cleaned: list[str] = []
    for line in lines:
        s = line.strip()
        if not s or s == "---" or s.startswith("```"):
            continue
        cleaned.append(re.sub(r"\s+", " ", s))
    text = " ".join(cleaned)
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3].rstrip() + "..."


def load_knowledge_sections(repo_root: Path) -> list[dict[str, Any]]:
    knowledge_dir = repo_root / "knowledge"
    if not knowledge_dir.is_dir():
        return []

    sections: list[dict[str, Any]] = []
    for path in sorted(knowledge_dir.glob("*.md")):
        raw_lines = path.read_text(encoding="utf-8").splitlines()
        doc_title = path.stem
        for line in raw_lines:
            if line.startswith("# "):
                doc_title = line[2:].strip()
                break

        current_heading = doc_title
        start_line = 1
        buf: list[str] = []

        def _flush(end_line: int) -> None:
            body_text = "\n".join(buf).strip()
            if not body_text:
                return
            snippet = _compact_snippet(buf)
            if not snippet:
                return
            sections.append({
                "file": f"knowledge/{path.name}",
                "doc_title": doc_title,
                "heading": current_heading,
                "start_line": start_line,
                "end_line": end_line,
                "snippet": snippet,
                "text": body_text,
            })

        for idx, line in enumerate(raw_lines, start=1):
            if line.startswith("## "):
                _flush(idx - 1)
                current_heading = line[3:].strip()
                start_line = idx
                buf = []
            else:
                buf.append(line)
        _flush(len(raw_lines))

    return sections


def filter_items(
    records: list[dict[str, Any]],
    *,
    soc: str | None = None,
    strict_soc: bool = False,
    include_ref: bool = False,
    topic: str | None = None,
    tier: str | None = None,
    item_type: str | None = None,
    keyword: str | None = None,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    soc_q = soc.lower() if soc else None
    topic_q = topic.lower() if topic else None
    tier_q = tier.upper() if tier else None
    type_q = item_type.lower() if item_type else None
    kw_q = keyword.lower() if keyword else None

    if soc_q:
        if strict_soc or soc_q not in SOC_EQUIVALENTS:
            allowed_socs = {soc_q}
        else:
            allowed_socs = SOC_EQUIVALENTS[soc_q] | {"generic"}
            if include_ref:
                allowed_socs |= {"cross-platform", "methodology-ref"}
    else:
        allowed_socs = set()

    for item in records:
        if soc_q and not any(s.lower() in allowed_socs for s in item.get("soc", [])):
            continue
        if topic_q:
            topics = [t.lower() for t in item.get("topics", [])]
            if len(topic_q) >= 4:
                if not any(t == topic_q or topic_q in t for t in topics):
                    continue
            else:
                if topic_q not in topics:
                    continue
        if tier_q and str(item.get("tier", "")).upper() != tier_q:
            continue
        if type_q and str(item.get("type", "")).lower() != type_q:
            continue
        if kw_q:
            haystack = " ".join([
                str(item.get("title", "")),
                str(item.get("tldr", "")),
                str(item.get("url", "")),
                " ".join(str(x) for x in item.get("topics", [])),
                " ".join(str(x) for x in item.get("soc", [])),
            ]).lower()
            if kw_q not in haystack:
                continue
        out.append(item)

    out.sort(key=lambda x: (TIER_ORDER.get(str(x.get("tier", "A")), 9), x.get("source_file", ""), x.get("title", "")))
    return out


def _term_matches(haystack: str, term: str) -> bool:
    if len(term) <= 2 and term.isalnum():
        return re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", haystack) is not None
    return term in haystack


def filter_knowledge(
    sections: list[dict[str, Any]],
    *,
    soc: str | None = None,
    strict_soc: bool = False,
    topic: str | None = None,
    keyword: str | None = None,
) -> list[dict[str, Any]]:
    soc_q = soc.lower() if soc else None
    topic_q = topic.lower() if topic else None
    kw_q = keyword.lower() if keyword else None

    if soc_q:
        if strict_soc or soc_q not in KNOWLEDGE_SOC_TERMS:
            soc_terms: tuple[str, ...] = (soc_q,)
        else:
            soc_terms = KNOWLEDGE_SOC_TERMS[soc_q]
    else:
        soc_terms = ()

    out: list[dict[str, Any]] = []
    for sec in sections:
        haystack = " ".join([
            sec["file"],
            sec["doc_title"],
            sec["heading"],
            sec["text"],
        ]).lower()
        if soc_terms and not any(_term_matches(haystack, term) for term in soc_terms):
            continue
        if topic_q and not _term_matches(haystack, topic_q):
            continue
        if kw_q and kw_q not in haystack:
            continue
        out.append({
            "file": sec["file"],
            "doc_title": sec["doc_title"],
            "heading": sec["heading"],
            "start_line": sec["start_line"],
            "end_line": sec["end_line"],
            "snippet": sec["snippet"],
        })
    return out


def _print_resources(matches: list[dict[str, Any]]) -> None:
    if not matches:
        print("No matching external resources found.")
        return
    print(f"Found {len(matches)} matching resource(s):\n")
    for item in matches:
        soc = ", ".join(item.get("soc", []))
        topics = ", ".join(item.get("topics", []))
        cann = f" | CANN {item['cann']}" if item.get("cann") else ""
        print(f"[{item['tier']}] ({item['type']}) {item['title']}")
        print(f"    URL:    {item['url']}")
        if item.get("archive_url"):
            print(f"    Alt:    {item['archive_url']}")
        print(f"    SoC:    {soc}{cann}")
        print(f"    Topics: {topics}  [{item['source_file']}]")
        print(f"    TL;DR:  {item['tldr']}\n")


def _print_knowledge(matches: list[dict[str, Any]]) -> None:
    if not matches:
        print("No matching local knowledge sections found.")
        return
    print(f"Found {len(matches)} matching knowledge section(s):\n")
    for sec in matches:
        print(f"[KNOWLEDGE] {sec['file']}:{sec['start_line']}-{sec['end_line']} — {sec['heading']}")
        print(f"    Doc:     {sec['doc_title']}")
        print(f"    Snippet: {sec['snippet']}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Query Ascend Operator Hub structured YAML datasets and local knowledge docs.")
    parser.add_argument(
        "--scope",
        choices=["links", "knowledge", "redlines", "skills", "hardware", "traces", "all"],
        default="links",
        help="Search scope: 'links' (default), 'knowledge', 'skills', 'hardware', 'traces', or 'all'.",
    )
    parser.add_argument("--hardware", action="store_true", help="Shorthand for --scope hardware.")
    parser.add_argument("--traces", action="store_true", help="Shorthand for --scope traces.")
    parser.add_argument("--grade", choices=["L1", "L2", "L3", "l1", "l2", "l3"], help="Skills mode: filter by evidence grade (L1/L2/L3).")
    parser.add_argument(
        "--skills",
        action="store_true",
        help="Shorthand for --scope skills (query sigma=(c,s,e) empirical Kernel Skill triples).",
    )
    parser.add_argument("--redlines", action="store_true", help="Shorthand for --scope redlines (query verified absolute redlines).")
    parser.add_argument("--redline-class", dest="redline_class", help="Redlines mode: filter by redline_class (compiler_bug_wa, precision_wa, deadlock_hang, illegal_access_oom, isa_incompatible).")
    parser.add_argument("--permanence", choices=["version_bug", "hw_isa_law"], help="Redlines mode: filter by permanence.")
    parser.add_argument("--kind", choices=["verified", "anti_pattern", "VERIFIED", "ANTI_PATTERN"], help="Skills mode: filter by rule kind (verified or anti_pattern).")
    parser.add_argument("--cann", help="Skills mode: filter by CANN version (e.g. 9.1.0, supports exact, '+' major ranges, and generic).")
    parser.add_argument("--op-class", dest="op_class", help="Skills mode: filter by operator class (matches op_class or 'all').")
    parser.add_argument(
        "--soc",
        help="Filter by SoC/scope tag (expands Atlas-A2<->910B, Atlas-A3<->910C, Atlas-A5<->Ascend-950 and includes 'generic' tools for Ascend SoCs).",
    )
    parser.add_argument(
        "--strict-soc",
        action="store_true",
        help="Disable alias expansion, 'generic', and '--include-ref' expansion; require exact SoC tag match.",
    )
    parser.add_argument(
        "--include-ref",
        action="store_true",
        help="When filtering by an Ascend SoC (without --strict-soc), also include 'cross-platform' and 'methodology-ref' entries.",
    )
    parser.add_argument(
        "--topic",
        help="Filter by topic tag (exact match; substring match when length >= 4 for links; text match for knowledge).",
    )
    parser.add_argument("--tier", choices=["S", "A", "s", "a"], help="Filter external links by tier weight (S or A).")
    parser.add_argument("--type", dest="item_type", help="Filter external links by resource type (doc, tool, repo, paper, ppt, video, blog).")
    parser.add_argument("--keyword", "-k", help="Case-insensitive substring search.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output for Agent consumption.")
    args = parser.parse_args()

    repo_root = SCRIPTS_DIR.parent
    if args.redlines:
        effective_scope = "redlines"
    elif args.skills:
        effective_scope = "skills"
    elif args.hardware:
        effective_scope = "hardware"
    elif args.traces:
        effective_scope = "traces"
    else:
        effective_scope = args.scope

    if effective_scope == "redlines":
        rl_matches = filter_redlines(
            load_verified_redlines(repo_root),
            soc=args.soc,
            strict_soc=args.strict_soc,
            cann=args.cann,
            redline_class=args.redline_class,
            permanence=args.permanence,
            keyword=args.keyword,
        )
        if args.json:
            print(json.dumps(rl_matches, ensure_ascii=False, indent=2))
            return 0
        _print_redlines(rl_matches)
        return 0

    if effective_scope == "skills":
        s_matches = filter_skills(
            load_empirical_skills(repo_root),
            soc=args.soc,
            strict_soc=args.strict_soc,
            cann=args.cann,
            op_class=args.op_class,
            kind=args.kind,
            grade=args.grade,
            tier=args.tier,
            keyword=args.keyword,
        )
        if args.json:
            print(json.dumps(s_matches, ensure_ascii=False, indent=2))
            return 0
        _print_skills(s_matches)
        return 0

    if effective_scope == "hardware":
        h_matches = filter_generic_records(load_hardware_baselines(repo_root), soc=args.soc, strict_soc=args.strict_soc, keyword=args.keyword)
        if args.json:
            print(json.dumps(h_matches, ensure_ascii=False, indent=2))
            return 0
        for h in h_matches:
            print(f"[{h['sku']}] AIC={h['aic_cores']} AIV={h['aiv_cores']} UB={h['ub_kb_physical']}/{h['ub_kb_safe']}KiB L1={h['l1_kb']}KiB I-Cache={h['icache_kb']} HBM={h['hbm_bw_gbs_ref']} Launch={h['launch_empty_us_ref']}")
        return 0

    if effective_scope == "traces":
        t_matches = filter_generic_records(load_tuning_traces(repo_root), soc=args.soc, strict_soc=args.strict_soc, keyword=args.keyword)
        if args.json:
            print(json.dumps(t_matches, ensure_ascii=False, indent=2))
            return 0
        for t in t_matches:
            print(f"[{t['id']}] {t['title']} ({t['verified_at']}) -> {t['final_result']}")
        return 0

    if effective_scope == "links":
        matches = filter_items(
            load_all_items(repo_root),
            soc=args.soc,
            strict_soc=args.strict_soc,
            include_ref=args.include_ref,
            topic=args.topic,
            tier=args.tier,
            item_type=args.item_type,
            keyword=args.keyword,
        )
        if args.json:
            print(json.dumps(matches, ensure_ascii=False, indent=2))
            return 0
        _print_resources(matches)
        return 0

    if effective_scope == "knowledge":
        k_matches = filter_knowledge(
            load_knowledge_sections(repo_root),
            soc=args.soc,
            strict_soc=args.strict_soc,
            topic=args.topic,
            keyword=args.keyword,
        )
        if args.json:
            print(json.dumps(k_matches, ensure_ascii=False, indent=2))
            return 0
        _print_knowledge(k_matches)
        return 0

    k_matches = filter_knowledge(
        load_knowledge_sections(repo_root),
        soc=args.soc,
        strict_soc=args.strict_soc,
        topic=args.topic,
        keyword=args.keyword,
    )
    r_matches = filter_items(
        load_all_items(repo_root),
        soc=args.soc,
        strict_soc=args.strict_soc,
        include_ref=args.include_ref,
        topic=args.topic,
        tier=args.tier,
        item_type=args.item_type,
        keyword=args.keyword,
    )
    s_matches = filter_skills(
        load_empirical_skills(repo_root),
        soc=args.soc,
        strict_soc=args.strict_soc,
        cann=args.cann,
        op_class=args.op_class,
        kind=args.kind,
        tier=args.tier,
        keyword=args.keyword,
    )
    rl_matches = filter_redlines(
        load_verified_redlines(repo_root),
        soc=args.soc,
        strict_soc=args.strict_soc,
        cann=args.cann,
        redline_class=args.redline_class,
        permanence=args.permanence,
        keyword=args.keyword,
    )
    h_matches = filter_generic_records(load_hardware_baselines(repo_root), soc=args.soc, strict_soc=args.strict_soc, keyword=args.keyword)
    t_matches = filter_generic_records(load_tuning_traces(repo_root), soc=args.soc, strict_soc=args.strict_soc, keyword=args.keyword)
    if args.json:
        print(json.dumps({"redlines": rl_matches, "knowledge": k_matches, "skills": s_matches, "hardware": h_matches, "traces": t_matches, "resources": r_matches}, ensure_ascii=False, indent=2))
        return 0
    _print_redlines(rl_matches)
    _print_knowledge(k_matches)
    _print_skills(s_matches)
    _print_resources(r_matches)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
