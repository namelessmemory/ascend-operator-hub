#!/usr/bin/env python3
# -*- coding: utf-8 -*-
'''Validate V11 910B pure-empirical schemas, staleness, benchmark CSV presence, and provenance URL reachability.'''
import argparse
import datetime
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_readme import ROOT, validate_all


def _months_old(ym: str, now: datetime.date) -> int:
    year, month = (int(x) for x in ym.split("-"))
    return (now.year - year) * 12 + (now.month - month)


def _check_url(url: str, timeout: int = 12) -> tuple[bool, str]:
    headers = {"User-Agent": "ascend-operator-hub-freshness/11.0"}
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if 200 <= resp.status < 400:
                    return True, str(resp.status)
        except urllib.error.HTTPError as exc:
            if method == "HEAD" and exc.code in (403, 405):
                continue
            return False, f"HTTP {exc.code}"
        except Exception as exc:
            if method == "HEAD":
                continue
            return False, str(exc)
    return False, "unreachable"


def main() -> int:
    parser = argparse.ArgumentParser(description="Check V11 910B pure-empirical hub freshness and provenance links")
    parser.add_argument("--offline", action="store_true", help="Skip HTTP provenance URL checks")
    parser.add_argument("--max-age-months", type=int, default=12, help="Staleness warning threshold in months")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    args = parser.parse_args()

    datasets, errors = validate_all(ROOT)
    warnings: list[str] = []
    now = datetime.datetime.now(datetime.timezone.utc).date()

    stats = {}
    urls_to_check: set[str] = set()
    bench_refs: set[str] = set()
    source_repos: set[str] = set()

    if not errors:
        rl = datasets["verified_redlines.yaml"]["items"]
        es = datasets["empirical_skills.yaml"]["items"]
        tt = datasets["tuning_traces.yaml"]["items"]
        hl = datasets["measured_hw_limits.yaml"]["items"]
        all_items = rl + es + tt + hl

        for x in all_items:
            src = str(x["source"])
            if src.startswith("http"):
                urls_to_check.add(src)
                if src.startswith("https://github.com/"):
                    segs = [s for s in urlparse(src).path.split("/") if s]
                    if len(segs) >= 2:
                        source_repos.add(f"{segs[0]}/{segs[1]}")
            elif src.startswith("benchmarks/"):
                bench_refs.add(src)

        stats = {
            "redlines": len(rl),
            "skills_total": len(es),
            "skills_verified": sum(1 for x in es if x["kind"] == "verified"),
            "skills_anti_pattern": sum(1 for x in es if x["kind"] == "anti_pattern"),
            "skills_L1": sum(1 for x in es if x["evidence_grade"] == "L1"),
            "traces": len(tt),
            "measured_hw_limits": len(hl),
            "operational_rules": datasets.get("_or_count", 0),
            "provenance_first_party": sum(1 for x in all_items if x["provenance"] == "first_party"),
            "provenance_public_verified": sum(1 for x in all_items if x["provenance"] == "public_verified"),
            "benchmark_files_archived": len(datasets.get("_bench_files", [])),
            "benchmark_refs_checked": len(bench_refs),
            "unique_source_repos": len(source_repos),
            "source_repos": sorted(source_repos),
        }

        for x in rl:
            if x["permanence"] == "version_bug":
                age = _months_old(x["verified_at"], now)
                if age > args.max_age_months:
                    warnings.append(f"stale version_bug redline {x['id']} ({x['verified_at']}, {age}m old)")
        for x in es:
            age = _months_old(x["verified_at"], now)
            if age > args.max_age_months:
                warnings.append(f"stale skill {x['id']} ({x['verified_at']}, {age}m old)")

        if not args.offline:
            for url in sorted(urls_to_check):
                ok, info = _check_url(url)
                if not ok:
                    warnings.append(f"provenance URL unreachable ({info}): {url}")
        stats["provenance_urls_found"] = len(urls_to_check)
        stats["online_checked"] = not args.offline

    report = {"errors": errors, "warnings": warnings, "stats": stats}
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Stats: {stats}")
        for w in warnings:
            print(f"[WARN] {w}")
        for e in errors:
            print(f"[ERROR] {e}", file=sys.stderr)
        if not errors:
            print("[OK] V11 freshness check passed.")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
