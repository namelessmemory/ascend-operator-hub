#!/usr/bin/env python3
"""Deterministic CLI to query Ascend Operator Hub YAML datasets.

Zero third-party dependencies (reuses loader and DATA_ORDER from build_readme.py).
Designed for both humans and AI Agents looking up resources by SoC, topic, tier,
type, or keyword.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_readme import DATA_ORDER, TIER_ORDER, load_yaml_text  # noqa: E402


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


def filter_items(
    records: list[dict[str, Any]],
    *,
    soc: str | None = None,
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

    for item in records:
        if soc_q and not any(s.lower() == soc_q for s in item.get("soc", [])):
            continue
        if topic_q and not any(t.lower() == topic_q for t in item.get("topics", [])):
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


def main() -> int:
    parser = argparse.ArgumentParser(description="Query Ascend Operator Hub structured YAML datasets.")
    parser.add_argument("--soc", help="Filter by exact SoC/scope tag (e.g. 910B, Atlas-A2, Atlas-A3, Atlas-A5, Ascend-950, nvidia-gpu, methodology-ref, cross-platform).")
    parser.add_argument("--topic", help="Filter by exact topic tag (e.g. mla, moe, triton, tilelang, pto-isa, msprof, quantization).")
    parser.add_argument("--tier", choices=["S", "A", "s", "a"], help="Filter by tier weight (S or A).")
    parser.add_argument("--type", dest="item_type", help="Filter by resource type (doc, tool, repo, skill, paper, ppt, video, blog).")
    parser.add_argument("--keyword", "-k", help="Case-insensitive substring search across title, tldr, URL, topics, and soc.")
    parser.add_argument("--json", action="store_true", help="Emit JSON output for Agent consumption.")
    args = parser.parse_args()

    repo_root = SCRIPTS_DIR.parent
    matches = filter_items(
        load_all_items(repo_root),
        soc=args.soc,
        topic=args.topic,
        tier=args.tier,
        item_type=args.item_type,
        keyword=args.keyword,
    )

    if args.json:
        print(json.dumps(matches, ensure_ascii=False, indent=2))
        return 0

    if not matches:
        print("No matching resources found.")
        return 0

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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
