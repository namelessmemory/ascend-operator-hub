#!/usr/bin/env python3
"""First-principles anti-staleness and schema/link freshness gate.

Zero third-party dependencies. Checks:
  1. Schema & provenance sanity of hardware_baselines.yaml, tuning_traces.yaml,
     and empirical_skills.yaml (evidence_grade, verified_at age, exact CANN pins
     for compiler/bug taboos).
  2. (Online mode) HTTP reachability of curated external URLs and GitHub
     repository archival / pushed_at staleness via `gh api` (when available).
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_readme import (  # noqa: E402
    DATA_ORDER,
    EMPIRICAL_SKILLS_FILE,
    HARDWARE_BASELINES_FILE,
    TUNING_TRACES_FILE,
    VERIFIED_REDLINES_FILE,
    load_yaml_text,
    validate_doc,
    validate_empirical_skills,
    validate_hardware_baselines,
    validate_tuning_traces,
    validate_verified_redlines,
)


def _age_days_ym(ym: str, today: dt.date) -> int:
    m = re.match(r"^(\d{4})-(\d{2})$", ym.strip())
    if not m:
        raise ValueError(f"Invalid YYYY-MM date: {ym!r}")
    ref = dt.date(int(m.group(1)), int(m.group(2)), 1)
    return (today - ref).days


def _check_http(url: str) -> dict[str, Any]:
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            return {"url": url, "status": r.status, "ok": 200 <= r.status < 400}
    except urllib.error.HTTPError as e:
        return {"url": url, "status": e.code, "ok": False}
    except Exception as e:
        return {"url": url, "status": f"ERR:{type(e).__name__}", "ok": False}


def _check_github_repo(slug: str, today: dt.date, max_repo_age_days: int) -> dict[str, Any]:
    proc = subprocess.run(["gh", "api", f"repos/{slug}"], capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return {"repo": slug, "ok": False, "reason": "gh_api_error"}
    info = json.loads(proc.stdout)
    archived = bool(info.get("archived", False))
    pushed = str(info.get("pushed_at", ""))[:10]
    age = (today - dt.date.fromisoformat(pushed)).days if pushed else 9999
    return {
        "repo": slug,
        "pushed_at": pushed,
        "age_days": age,
        "archived": archived,
        "ok": (not archived) and (age <= max_repo_age_days),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate freshness and integrity of Ascend Operator Hub.")
    parser.add_argument("--offline", action="store_true", help="Skip HTTP and GitHub API checks.")
    parser.add_argument("--max-skill-age-days", type=int, default=180, help="Flag empirical skills older than N days.")
    parser.add_argument("--max-repo-age-days", type=int, default=365, help="Flag GitHub repos inactive for > N days.")
    parser.add_argument("--json", action="store_true", help="Emit JSON report.")
    args = parser.parse_args()

    repo_root = SCRIPTS_DIR.parent
    today = dt.date.today()
    errors: list[str] = []
    warnings: list[str] = []

    urls: list[str] = []
    for fname in DATA_ORDER:
        doc = load_yaml_text((repo_root / "data" / fname).read_text(encoding="utf-8"), fname)
        validate_doc(doc, fname)
        for it in doc["items"]:
            urls.append(it["url"])

    hw_doc = load_yaml_text((repo_root / "data" / HARDWARE_BASELINES_FILE).read_text(encoding="utf-8"), HARDWARE_BASELINES_FILE)
    validate_hardware_baselines(hw_doc, HARDWARE_BASELINES_FILE)

    tr_doc = load_yaml_text((repo_root / "data" / TUNING_TRACES_FILE).read_text(encoding="utf-8"), TUNING_TRACES_FILE)
    validate_tuning_traces(tr_doc, TUNING_TRACES_FILE)

    sk_doc = load_yaml_text((repo_root / "data" / EMPIRICAL_SKILLS_FILE).read_text(encoding="utf-8"), EMPIRICAL_SKILLS_FILE)
    validate_empirical_skills(sk_doc, EMPIRICAL_SKILLS_FILE)

    rl_doc = load_yaml_text((repo_root / "data" / VERIFIED_REDLINES_FILE).read_text(encoding="utf-8"), VERIFIED_REDLINES_FILE)
    validate_verified_redlines(rl_doc, VERIFIED_REDLINES_FILE)

    for it in sk_doc["items"]:
        age = _age_days_ym(it["verified_at"], today)
        if age > args.max_skill_age_days:
            warnings.append(f"STALE_SKILL: {it['id']} verified_at={it['verified_at']} ({age}d > {args.max_skill_age_days}d)")
    for it in rl_doc["items"]:
        if it["permanence"] == "version_bug":
            age = _age_days_ym(it["verified_at"], today)
            if age > args.max_skill_age_days:
                warnings.append(f"STALE_VERSION_BUG_REDLINE: {it['id']} cann={it['cann']} verified_at={it['verified_at']} ({age}d)")

    http_results: list[dict[str, Any]] = []
    repo_results: list[dict[str, Any]] = []

    if not args.offline:
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
            http_results = list(ex.map(_check_http, urls))
        for res in http_results:
            if not res["ok"]:
                errors.append(f"DEAD_URL: {res['status']} {res['url']}")

        if shutil.which("gh"):
            slugs = sorted({
                m.group(1)
                for u in urls
                for m in [re.match(r"https://github\.com/([^/]+/[^/]+?)(?:/|$)", u)]
                if m
            })
            for slug in slugs:
                res = _check_github_repo(slug, today, args.max_repo_age_days)
                repo_results.append(res)
                if not res["ok"]:
                    errors.append(f"STALE_OR_ARCHIVED_REPO: {slug} {res}")

    report = {
        "offline": args.offline,
        "checked_date": today.isoformat(),
        "url_count": len(urls),
        "redline_count": len(rl_doc["items"]),
        "skill_count": len(sk_doc["items"]),
        "hardware_sku_count": len(hw_doc["items"]),
        "trace_count": len(tr_doc["items"]),
        "http_checked": len(http_results),
        "github_repos_checked": len(repo_results),
        "errors": errors,
        "warnings": warnings,
        "ok": len(errors) == 0,
    }

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Freshness check ({'offline' if args.offline else 'online'}): ok={report['ok']}")
        print(f"  Datasets: redlines={report['redline_count']}, urls={report['url_count']}, skills={report['skill_count']}, hardware_skus={report['hardware_sku_count']}, traces={report['trace_count']}")
        if http_results:
            ok_http = sum(1 for x in http_results if x["ok"])
            print(f"  HTTP 2xx/3xx: {ok_http}/{len(http_results)}")
        if repo_results:
            ok_gh = sum(1 for x in repo_results if x["ok"])
            print(f"  GitHub active: {ok_gh}/{len(repo_results)}")
        for w in warnings:
            print(f"  WARN: {w}")
        for e in errors:
            print(f"  ERROR: {e}")

    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
