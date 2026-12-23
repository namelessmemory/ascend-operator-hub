#!/usr/bin/env python3
# -*- coding: utf-8 -*-
'''Validate V11 910B-series Ascend C++ pure-empirical datasets, archived benchmark CSVs, and README.md sync.'''
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
README_PATH = ROOT / "README.md"
AGENTS_PATH = ROOT / "AGENTS.md"

ALLOWED_DATA_FILES = {
    "verified_redlines.yaml",
    "empirical_skills.yaml",
    "tuning_traces.yaml",
    "measured_hw_limits.yaml",
}

ALLOWED_REDLINE_CLASSES = {"compiler_bug_wa", "precision_wa", "illegal_access_oom", "hang_sync"}
ALLOWED_PERMANENCE = {"version_bug", "hw_isa_law"}
ALLOWED_SKILL_KINDS = {"verified", "anti_pattern"}
ALLOWED_EVIDENCE_GRADES = {"L1", "L2"}
ALLOWED_PROVENANCE = {"first_party", "public_verified"}
VERIFIED_AT_RE = re.compile(r"^\d{4}-\d{2}$")

# V10 Scope Purity Gate: strictly 910B / Atlas-A2 Ascend C++ (ban other chips & Python DSLs in data/*.yaml)
OUT_OF_SCOPE_RE = re.compile(
    r"(?:\b910C\b|Atlas-A3|Ascend-?950|Atlas-A5|\b310P\b|\bTriton\b|\bTileLang\b)",
    re.IGNORECASE,
)

QUANT_UNIT_RE = re.compile(
    r"(?:\d+(?:\.\d+)?\s*(?:µs|μs|us|ms|ns|%|x\b|×|TFLOPS|GiB|GB/s|GB|MB|KiB|KB|cycles?|B/cyc|TB/s|tok/s|MBU|MFU|GHz|FMA/cyc|s\b|B\b))"
    r"|(?:\b(?:NLL|PPL|KL|WA|max_abs|rel_l2|rc)\b[^.;]{0,16}\d)"
    r"|(?:\b(?:507014|507035|65535|65536|65537|103901|161002|16384|4096)\b)",
    re.IGNORECASE,
)
L1_DELTA_RE = re.compile(
    r"(?:->|→|\bvs\b|[+-]\d+(?:\.\d+)?|\d+(?:\.\d+)?\s*[x×]|>=|<=|>|<|\bcycles?\b|\bGB/s\b|\bTFLOPS\b|\btok/s\b|\bB/cyc\b|\bexact\b|\bPASS\b)",
    re.IGNORECASE,
)
TBD_RE = re.compile(r"\b(?:TBD|TODO)\b", re.IGNORECASE)


def _split_inline_list(raw: str) -> list:
    inner = raw.strip()[1:-1].strip()
    if not inner:
        return []
    out, cur = [], []
    in_quote, escaped = None, False
    for ch in inner:
        if escaped:
            cur.append(ch); escaped = False; continue
        if ch == "\\" and in_quote == '"':
            cur.append(ch); escaped = True; continue
        if in_quote:
            cur.append(ch)
            if ch == in_quote:
                in_quote = None
            continue
        if ch in ('"', "'"):
            in_quote = ch; cur.append(ch); continue
        if ch == ",":
            out.append(_parse_scalar("".join(cur).strip())); cur = []; continue
        cur.append(ch)
    tail = "".join(cur).strip()
    if tail:
        out.append(_parse_scalar(tail))
    return out


def _parse_scalar(val: str):
    v = val.strip()
    if not v:
        return ""
    if v.startswith("[") and v.endswith("]"):
        return _split_inline_list(v)
    if v.startswith('"') and v.endswith('"') and len(v) >= 2:
        return json.loads(v)
    if v.startswith("'") and v.endswith("'") and len(v) >= 2:
        return v[1:-1].replace("''", "'")
    return v


def parse_yaml_stdlib(text: str) -> dict:
    doc = {"items": []}
    current_item, current_list_key = None, None
    for lineno, raw_line in enumerate(text.splitlines(), 1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        if indent == 0:
            current_list_key = None
            if stripped == "items:":
                doc["items"] = []; continue
            if ":" not in stripped:
                raise ValueError(f"YAML line {lineno}: expected key: value, got {raw_line!r}")
            k, v = stripped.split(":", 1)
            doc[k.strip()] = _parse_scalar(v)
            continue
        if indent == 2 and stripped.startswith("- "):
            current_list_key = None
            rest = stripped[2:].strip()
            if ":" not in rest:
                raise ValueError(f"YAML line {lineno}: expected '- key: val', got {raw_line!r}")
            k, v = rest.split(":", 1)
            current_item = {k.strip(): _parse_scalar(v)}
            doc["items"].append(current_item)
            continue
        if indent == 4 and current_item is not None:
            if stripped.startswith("- "):
                raise ValueError(f"YAML line {lineno}: unexpected list entry without parent key")
            if ":" not in stripped:
                raise ValueError(f"YAML line {lineno}: expected key: value, got {raw_line!r}")
            k, v = stripped.split(":", 1)
            key, val_raw = k.strip(), v.strip()
            if val_raw == "":
                current_item[key] = []; current_list_key = key
            else:
                current_item[key] = _parse_scalar(val_raw); current_list_key = None
            continue
        if indent == 6 and current_item is not None and current_list_key is not None:
            if not stripped.startswith("- "):
                raise ValueError(f"YAML line {lineno}: expected nested list item '- ...'")
            current_item[current_list_key].append(_parse_scalar(stripped[2:].strip()))
            continue
        raise ValueError(f"YAML line {lineno}: unsupported indentation/syntax: {raw_line!r}")
    return doc


def load_yaml(path: Path) -> dict:
    return parse_yaml_stdlib(path.read_text(encoding="utf-8"))


def _require_non_empty_str(obj: dict, field: str, ctx: str, errors: list):
    val = obj.get(field)
    if not isinstance(val, str) or not val.strip():
        errors.append(f"{ctx}: missing/empty string field '{field}'")


def _require_non_empty_list(obj: dict, field: str, ctx: str, errors: list):
    val = obj.get(field)
    if not isinstance(val, list) or not val or not all(isinstance(x, str) and x.strip() for x in val):
        errors.append(f"{ctx}: missing/empty string-list field '{field}'")


def _check_provenance(item: dict, ctx: str, errors: list, root: Path):
    prov = item.get("provenance")
    if prov not in ALLOWED_PROVENANCE:
        errors.append(f"{ctx}: invalid provenance {prov!r} (expected first_party or public_verified)")
        return
    src = str(item.get("source", "")).strip()
    if prov == "public_verified":
        if not src.startswith("https://"):
            errors.append(f"{ctx}: public_verified source must be an https:// URL, got {src!r}")
            return
        parsed = urlparse(src)
        segs = [s for s in parsed.path.split("/") if s]
        if parsed.netloc.lower() == "github.com" and len(segs) < 3:
            errors.append(f"{ctx}: bare GitHub repo root URL forbidden for public_verified: {src!r}")
    elif prov == "first_party":
        if not src.startswith("benchmarks/"):
            errors.append(f"{ctx}: first_party source must point under benchmarks/, got {src!r}")
            return
        fp = (root / src).resolve()
        if not fp.is_file() or fp.stat().st_size == 0:
            errors.append(f"{ctx}: first_party benchmark artifact missing/empty: {src!r}")


def _check_scope_purity(item: dict, ctx: str, errors: list):
    blob = json.dumps(item, ensure_ascii=False)
    m = OUT_OF_SCOPE_RE.search(blob)
    if m:
        errors.append(f"{ctx}: out-of-scope token {m.group(0)!r} forbidden in V10 (910B Ascend C++ only)")


import csv as _csv


def _validate_csv_integrity(root: Path, errors: list[str]) -> list[str]:
    bench_dir = root / "benchmarks" / "910b4_microbench"
    if not bench_dir.is_dir():
        return []
    files = sorted(str(p.relative_to(root)).replace("\\", "/") for p in bench_dir.rglob("*") if p.is_file())
    for p in sorted(bench_dir.rglob("*.csv")):
        rel = str(p.relative_to(root)).replace("\\", "/")
        try:
            with p.open(encoding="utf-8", newline="") as f:
                rows = list(_csv.DictReader(f))
        except Exception as exc:
            errors.append(f"CSV parse failed for {rel}: {exc}")
            continue
        for i, r in enumerate(rows):
            aiv = str(r.get("aiv_time_us", "")).strip()
            hot = str(r.get("hot_us", "")).strip()
            if aiv and hot:
                try:
                    if float(aiv) > float(hot) + 0.05:
                        errors.append(f"CSV integrity violation in {rel} row {i}: aiv_time_us={aiv} > hot_us={hot}")
                except ValueError:
                    pass
            if r.get("task_type") == "AI_VECTOR_CORE":
                bd = str(r.get("block_dim", "")).strip()
                bn = str(r.get("block_num", "")).strip()
                if bd and bn and bd != bn:
                    errors.append(f"CSV integrity violation in {rel} row {i}: block_dim={bd} != block_num={bn}")
    return files


def validate_all(root: Path = ROOT) -> tuple[dict, list[str]]:
    errors: list[str] = []
    data_dir = root / "data"
    knowledge_dir = root / "knowledge"
    agents_path = root / "AGENTS.md"

    if not data_dir.is_dir():
        return {}, [f"Missing directory: {data_dir}"]
    if knowledge_dir.exists():
        errors.append("Forbidden directory knowledge/ exists (standalone methodology docs banned in V10)")

    actual_data = {p.name for p in data_dir.iterdir() if p.is_file()}
    extra_data = sorted(actual_data - ALLOWED_DATA_FILES)
    missing_data = sorted(ALLOWED_DATA_FILES - actual_data)
    if extra_data:
        errors.append(f"Forbidden non-empirical files in data/: {extra_data}")
    if missing_data:
        errors.append(f"Missing required files in data/: {missing_data}")

    datasets = {}
    for fname in sorted(ALLOWED_DATA_FILES):
        p = data_dir / fname
        if p.is_file():
            try:
                datasets[fname] = load_yaml(p)
            except Exception as exc:
                errors.append(f"{fname}: YAML parse failed: {exc}")

    # 1. verified_redlines.yaml
    rl = datasets.get("verified_redlines.yaml", {}).get("items", [])
    seen_rl = set()
    for i, item in enumerate(rl):
        ctx = f"verified_redlines[{i}] ({item.get('id', '?')})"
        rid = item.get("id", "")
        if not rid or rid in seen_rl:
            errors.append(f"{ctx}: missing or duplicate id")
        seen_rl.add(rid)
        for f in ("title", "symptom", "trigger_condition", "forbidden_action", "safe_alternative", "repro_evidence", "verified_at", "source"):
            _require_non_empty_str(item, f, ctx, errors)
        if not VERIFIED_AT_RE.match(str(item.get("verified_at", ""))):
            errors.append(f"{ctx}: verified_at must be YYYY-MM")
        if item.get("redline_class") not in ALLOWED_REDLINE_CLASSES:
            errors.append(f"{ctx}: invalid redline_class {item.get('redline_class')!r}")
        perm = item.get("permanence")
        if perm not in ALLOWED_PERMANENCE:
            errors.append(f"{ctx}: invalid permanence {perm!r}")
        _require_non_empty_list(item, "soc", ctx, errors)
        _require_non_empty_list(item, "cann_affected", ctx, errors)
        _check_provenance(item, ctx, errors, root)
        _check_scope_purity(item, ctx, errors)
        if perm == "version_bug":
            for cv in item.get("cann_affected", []):
                if str(cv).strip().lower() in {"all", "*", "any"}:
                    errors.append(f"{ctx}: version_bug redline MUST pin exact CANN version, got {cv!r}")

    # 2. empirical_skills.yaml
    es = datasets.get("empirical_skills.yaml", {}).get("items", [])
    seen_es = set()
    for i, item in enumerate(es):
        ctx = f"empirical_skills[{i}] ({item.get('id', '?')})"
        sid = item.get("id", "")
        if not sid or sid in seen_es:
            errors.append(f"{ctx}: missing or duplicate id")
        seen_es.add(sid)
        for f in ("title", "condition", "strategy", "evidence", "verified_at", "source"):
            _require_non_empty_str(item, f, ctx, errors)
        if not VERIFIED_AT_RE.match(str(item.get("verified_at", ""))):
            errors.append(f"{ctx}: verified_at must be YYYY-MM")
        if item.get("kind") not in ALLOWED_SKILL_KINDS:
            errors.append(f"{ctx}: invalid kind {item.get('kind')!r}")
        grade = item.get("evidence_grade")
        if grade not in ALLOWED_EVIDENCE_GRADES:
            errors.append(f"{ctx}: evidence_grade MUST be L1 or L2 (L3 banned), got {grade!r}")
        ev = str(item.get("evidence", ""))
        if not QUANT_UNIT_RE.search(ev):
            errors.append(f"{ctx}: evidence lacks quantitative metric/unit (qualitative-only rejected): {ev!r}")
        if grade == "L1" and not L1_DELTA_RE.search(ev):
            errors.append(f"{ctx}: L1 evidence lacks comparison/delta/threshold marker: {ev!r}")
        _require_non_empty_list(item, "soc", ctx, errors)
        _require_non_empty_list(item, "cann_versions", ctx, errors)
        _require_non_empty_list(item, "op_class", ctx, errors)
        _check_provenance(item, ctx, errors, root)
        _check_scope_purity(item, ctx, errors)

    # 3. tuning_traces.yaml
    tt = datasets.get("tuning_traces.yaml", {}).get("items", [])
    seen_tt = set()
    for i, item in enumerate(tt):
        ctx = f"tuning_traces[{i}] ({item.get('id', '?')})"
        tid = item.get("id", "")
        if not tid or tid in seen_tt:
            errors.append(f"{ctx}: missing or duplicate id")
        seen_tt.add(tid)
        for f in ("title", "baseline", "final_result", "verified_at", "source"):
            _require_non_empty_str(item, f, ctx, errors)
        if not VERIFIED_AT_RE.match(str(item.get("verified_at", ""))):
            errors.append(f"{ctx}: verified_at must be YYYY-MM")
        if not QUANT_UNIT_RE.search(str(item.get("final_result", ""))):
            errors.append(f"{ctx}: final_result lacks quantitative metric/unit")
        _require_non_empty_list(item, "soc", ctx, errors)
        _require_non_empty_list(item, "cann_versions", ctx, errors)
        _require_non_empty_list(item, "op_class", ctx, errors)
        _require_non_empty_list(item, "steps", ctx, errors)
        _check_provenance(item, ctx, errors, root)
        _check_scope_purity(item, ctx, errors)

    # 4. measured_hw_limits.yaml
    hl = datasets.get("measured_hw_limits.yaml", {}).get("items", [])
    seen_hl = set()
    for i, item in enumerate(hl):
        ctx = f"measured_hw_limits[{i}] ({item.get('id', '?')})"
        hid = item.get("id", "")
        if not hid or hid in seen_hl:
            errors.append(f"{ctx}: missing or duplicate id")
        seen_hl.add(hid)
        for f in ("title", "metric_class", "measured_value", "measurement_context", "verified_at", "source"):
            _require_non_empty_str(item, f, ctx, errors)
        if not VERIFIED_AT_RE.match(str(item.get("verified_at", ""))):
            errors.append(f"{ctx}: verified_at must be YYYY-MM")
        blob = json.dumps(item, ensure_ascii=False)
        if TBD_RE.search(blob):
            errors.append(f"{ctx}: TBD/TODO placeholder forbidden in measured_hw_limits.yaml")
        if not QUANT_UNIT_RE.search(str(item.get("measured_value", ""))):
            errors.append(f"{ctx}: measured_value lacks quantitative metric/unit")
        _require_non_empty_list(item, "soc", ctx, errors)
        _check_provenance(item, ctx, errors, root)
        _check_scope_purity(item, ctx, errors)

    # 5. AGENTS.md OR rules
    or_count = 0
    if not agents_path.is_file():
        errors.append("Missing AGENTS.md")
    else:
        or_count = len(re.findall(r"^##\s+OR-\d+", agents_path.read_text(encoding="utf-8"), flags=re.MULTILINE))
        if or_count == 0:
            errors.append("AGENTS.md: no '## OR-XX' operational rules found")

    datasets["_or_count"] = or_count
    datasets["_bench_files"] = _validate_csv_integrity(root, errors)
    suite_dir = root / "benchmarks" / "suite"
    datasets["_suite_files"] = sorted(
        str(p.relative_to(root)).replace("\\", "/")
        for p in suite_dir.rglob("*") if p.is_file()
    ) if suite_dir.is_dir() else []
    return datasets, errors


def _fmt_source(src: str) -> str:
    if src.startswith("https://") or src.startswith("http://"):
        label = src.rsplit("/", 1)[-1] or src
        return f"[{label}]({src})"
    return f"[{src}]({src})"


def _prov_counts(items: list[dict]) -> tuple[int, int]:
    fp = sum(1 for x in items if x.get("provenance") == "first_party")
    pv = sum(1 for x in items if x.get("provenance") == "public_verified")
    return fp, pv


def _unique_repos(items: list[dict]) -> list[str]:
    repos = set()
    for x in items:
        src = str(x.get("source", ""))
        if src.startswith("https://github.com/"):
            segs = [s for s in urlparse(src).path.split("/") if s]
            if len(segs) >= 2:
                repos.add(f"{segs[0]}/{segs[1]}")
    return sorted(repos)


def render_readme(datasets: dict) -> str:
    redlines = datasets["verified_redlines.yaml"]["items"]
    skills = datasets["empirical_skills.yaml"]["items"]
    verified_skills = [x for x in skills if x["kind"] == "verified"]
    anti_patterns = [x for x in skills if x["kind"] == "anti_pattern"]
    traces = datasets["tuning_traces.yaml"]["items"]
    limits = datasets["measured_hw_limits.yaml"]["items"]
    or_count = datasets.get("_or_count", 0)
    bench_files = datasets.get("_bench_files", [])
    suite_files = datasets.get("_suite_files", [])

    all_items = redlines + skills + traces + limits
    fp_total, pv_total = _prov_counts(all_items)
    repos = _unique_repos(all_items)

    lines = [
        "# Ascend Operator Empirical Hub（V11 · 910B 系列 Ascend C++ 可复现纯实测版）",
        "",
        "[![Validate V11 910B Pure-Empirical Data & README Sync](https://github.com/namelessmemory/ascend-operator-hub/actions/workflows/build-docs.yml/badge.svg)](https://github.com/namelessmemory/ascend-operator-hub/actions/workflows/build-docs.yml)",
        "",
        f"> **诚实环境与口径声明**：V11 严格收敛至 **910B / Atlas-A2（`DAV_2201`）Ascend C++ 底层微架构**（彻底剔除 V9 中的 `910C/Atlas-A3`、`Ascend-950/Atlas-A5`、`310P`、`Triton` 与 `TileLang` 条目）。共 **{len(all_items)}** 条实测记录：其中本机云端 **Ascend 910B4（`20 AIC / 40 AIV`, `NpuArch=2201`, `32 GiB HBM`, `96 MiB L2`, `192 KiB UB`, `512 KiB L1`, `1.5 GHz`）+ `CANN 9.2.1`** 一手实测 `first_party` = **{fp_total}** 条（附 **{len(bench_files)}** 份原始 CSV/探针文件），公开可复核 `public_verified` = **{pv_total}** 条（来自 {', '.join(f'`{r}`' for r in repos)}）。**绝不把 `910B4 / CANN 9.2.1` 冒充为 `910B3 / CANN 9.1.0`。**",
        "",
        "## 目录",
        "- [数据总览](#数据总览)",
        "- [910B4（CANN 9.2.1）MB-01~MB-18 关键实测速查](#910b4cann-921mb-01mb-18-关键实测速查)",
        "- [Agent 快速检索](#agent-快速检索)",
        "- [已证实 910B 红线](#已证实-910b-红线)",
        "- [实测正例经验（L1）](#实测正例经验l1)",
        "- [已证伪反例与踩坑（L1）](#已证伪反例与踩坑l1)",
        "- [真机实测轨迹](#真机实测轨迹)",
        "- [真机实测硬件边界](#真机实测硬件边界)",
        "- [归档原始微基准 CSV](#归档原始微基准-csv)",
        "",
        "## 数据总览",
        "",
        "| 数据集 | 文件 | 条数 | `first_party` / `public_verified` | 门禁强度 |",
        "| --- | --- | ---: | :---: | --- |",
    ]
    for label, fname, arr, gate in [
        ("已证实 910B 红线", "verified_redlines.yaml", redlines, "`version_bug` 精确锁版本 + 证据路径校验"),
        ("实测正例经验（`verified`）", "empirical_skills.yaml", verified_skills, "全 `L1` + 量化正则 + 910B 纯净度门禁"),
        ("已证伪反例（`anti_pattern`）", "empirical_skills.yaml", anti_patterns, "全 `L1` + 量化正则 + 910B 纯净度门禁"),
        ("真机实测轨迹", "tuning_traces.yaml", traces, "`final_result` 量化正则 + 原始数据溯源"),
        ("真机实测硬件边界", "measured_hw_limits.yaml", limits, "零 `TBD`/`TODO` + 量化单位强校验"),
    ]:
        fp, pv = _prov_counts(arr)
        lines.append(f"| {label} | [data/{fname}](data/{fname}) | {len(arr)} | {fp} / {pv} | {gate} |")

    lines.extend([
        f"| 原始微基准归档 | [benchmarks/910b4_microbench/](benchmarks/910b4_microbench/) | {len(bench_files)} 文件 | 100% 一手 910B4 原始 CSV | 磁盘存在且非空强校验 |",
        f"| 可复现源码与脚本 | [benchmarks/suite/](benchmarks/suite/) | {len(suite_files)} 文件 | `mb01..mb18.cpp` + `run_suite.py` | 一键复跑 910B3/910B4 |",
        f"| 证据锚定操作规则 | [AGENTS.md](AGENTS.md) | {or_count} | 绑定库内实测 ID | 无独立 `knowledge/` 目录 |",
        "",
        "## 910B4（CANN 9.2.1）MB-01~MB-18 关键实测速查",
        "",
        "| 编号 | 测试主题 | 实测关键数值（ verbatim CSV ） | 原始文件 |",
        "| --- | --- | --- | --- |",
        "| `MB-01` | 空核/32B 启动与 `MIX_AIV_1_0` | `empty_aiv bd=40`: `9.02/2.32 µs`；`copy32_mix_aic bd=4`: `0.52 µs`；`bisheng` 直启 `MIX_AIV_1_0` 报 **`ret 107044`** | [MB-01](benchmarks/910b4_microbench/MB-01/mix_aiv_timing.csv) |",
        "| `MB-02` | 设备端 ELF 跨页 `switch` & 5 `.o` | `small_fn=904 B (x2k=0)` vs `big_switch_4k=3,836 B (x2k=2)`；5 `.o` 轮转 `hot=1.22 µs` | [MB-02](benchmarks/910b4_microbench/MB-02/device_elf_and_switch.csv) |",
        "| `MB-03` | TilingData 40 核广播争抢 | `dcp_full bd=40 aiv_mte2`: `<=4KB: 0.106-0.133 µs` -> `12KB: 0.4875 µs`（`3.77x`）；`scalar_16B` 恒 `2.50 µs` | [MB-03](benchmarks/910b4_microbench/MB-03/results.csv) |",
        "| `MB-04` | `header[0]/8` vs Host 预计算 | `bd=40 64KB`: `3.82->2.55 µs`（`-33.0%`）；`1MB`: `4.12->2.86 µs`（`-30.6%`） | [MB-04](benchmarks/910b4_microbench/MB-04/results.csv) |",
        "| `MB-05` | 1D Roofline + 独立冷启表 | 无 PMU `16MB`: 冷 `bd=20 32.94 µs` vs 热 `bd=40 11.08 µs (3,028.38 GB/s)`；`1MB` 冷 `bd=8 7.06 µs`（快 `2.35x`） | [cold](benchmarks/910b4_microbench/MB-05/cold_first.csv) |",
        "| `MB-06` | 2D `DataCopyPad` 非对齐悬崖 | `4MB st=0`：MTE3 `bl=4B` **`1,195.134 µs`（`375.83x`）** -> `32B` `3.36 µs`；MTE2 `32B` `81.351 µs`（`25.58x`）-> `512B` `3.22 µs` | [MB-06](benchmarks/910b4_microbench/MB-06/results.csv) |",
        "| `MB-07` | UB 流水深度与分槽事件 | `64MB bd=40`：`d=2 (80K/96K)` **`139.263-139.363 µs`（`963-964 GB/s`）** vs `d=6` `141.793 µs`（`+1.8%`） | [MB-07](benchmarks/910b4_microbench/MB-07/results.csv) |",
        "| `MB-08` | AIV vs AIC vs MIX | `DAV_2201` 无 `L1->GM DataCopy`；AIC 只读 `64MB`: `19.021 µs` vs AIV 读写 `145.282 µs` | [MB-08](benchmarks/910b4_microbench/MB-08/results.csv) |",
        "| `MB-09` | 8 Shape 片上重排（64/64 零错位） | `f16_r3001_416B`: `gathermask_u16 39.53 GB/s` / `copy_or 38.25 GB/s` >> `raw_ptr==getset 0.26 GB/s`；`u8` `Or` 快 `2.01x` | [MB-09](benchmarks/910b4_microbench/MB-09/results.csv) |",
        "| `MB-10` | UB Bank 冲突奇偶步长 | `TransDataTo5HD` 偶数倍 `aiv_vec=1.805-1.808 µs` vs 奇数倍 `1.224 µs`（**`+48%`**）；`Gather<u32>` 精确 `2.00x` 快于 `u16` | [MB-10](benchmarks/910b4_microbench/MB-10/results.csv) |",
        "| `MB-11` | 多输入指针读取（`n=2..128`） | `loops=16 n=64`: `hoist 12.67 µs` < `gm 19.83` < `ub 23.25`；`n=128` 陡增至 `194.18-213.73 µs`（`15.3x`） | [MB-11](benchmarks/910b4_microbench/MB-11/results.csv) |",
        "| `MB-12` | 行/列组/2D 切分 | `rows=3072 bd=40`: `row 3.13` < `2d_10x4 5.48` << `col 38.83 µs`；`n=128,r=64` `2d_10x4 2.82 µs` | [2D](benchmarks/910b4_microbench/MB-12/split_2d.csv) |",
        "| `MB-13` | 同步原语精确延迟表 | `PIPE_MTE2=2.112 ns`, `S_MTE3=2.239 ns`, `MTE2_V=2.708 ns`, `PIPE_V=3.873 ns`, `PIPE_ALL=4.107 ns`, `V_S=4.545 ns` | [MB-13](benchmarks/910b4_microbench/MB-13/results.csv) |",
        "| `MB-14` | 栈局部数组溢出阈值 | `aiv_scalar`: `0B=1.532`, `256B=3.681` -> **`512B=19.006 µs`（`5.17x` 跳变）** | [MB-14](benchmarks/910b4_microbench/MB-14/results.csv) |",
        "| `MB-15` | 版本探针 & `#pragma unroll(16)` | `noinline`/`+16B` 均通过；`unroll16` `1,372 B`（`+28.5%`）较 `nounroll` `vec -7.4%`、`scal -18.8%` | [unroll](benchmarks/910b4_microbench/MB-15/unroll_abba.csv) |",
        "| `MB-16` | `SetAtomicAdd` vs Workspace | `k=40 4KB FP32`: 单核 `atomic_all 3.34 µs`（`exact=640.0`）vs 两阶段 `2.73+4.17=6.90 µs`（**快 `2.07x`**） | [MB-16](benchmarks/910b4_microbench/MB-16/results.csv) |",
        "| `MB-17` | Vector 归约与 `WholeReduceMax`/`BlockReduce` | `L=4096 BlockReduceSum vec=0.169` vs `WholeReduceSum 0.341 µs`（`2.02x`）；**`reps=256` 静默返回 `4096.00`** | [extra](benchmarks/910b4_microbench/MB-17/extra_reduce.csv) |",
        "| `MB-18` | 40 核 False Sharing 边界 | `p=4B 413.84 µs (10.13x)` -> `32B 168.6 µs (4.13x)` -> `128B 51.7 µs (1.27x)` -> **`256B 40.8 µs (1.00x)`** | [MB-18](benchmarks/910b4_microbench/MB-18/results.csv) |",
        "",
        "> **一键复跑（`Ascend 910B3 + CANN 9.1.0` 或 `910B4 + CANN 9.2.1`）**：源码与零依赖脚本已全部归档至 [`benchmarks/suite/`](benchmarks/suite/)，在目标机执行 `source /usr/local/Ascend/cann/set_env.sh && python3 benchmarks/suite/run_suite.py --out-dir benchmarks/910b3_microbench` 即可生成同口径对照数据。",
        "",
        "## Agent 快速检索",
        "",
        "详见 [AGENTS.md](AGENTS.md) 与 [CONTRIBUTING.md](CONTRIBUTING.md)。零依赖 CLI：",
        "",
        "```bash",
        "python scripts/query_hub.py --redlines --soc 910B4 --cann 9.2.1 --json",
        "python scripts/query_hub.py --limits --soc 910B4 --json",
        "python scripts/query_hub.py --skills --provenance first_party --json",
        "python scripts/query_hub.py --skills --kind anti_pattern --json",
        "python scripts/query_hub.py --skills --op-class ub --json",
        "python scripts/query_hub.py --traces --soc 910B --json",
        "python scripts/query_hub.py --rules --json",
        "```",
        "",
        "## 已证实 910B 红线",
        "",
        "| ID | 来源 | 类别 / 性质 | SoC / CANN | 禁忌与安全替代 | 实测复现与来源 |",
        "| --- | :---: | --- | --- | --- | --- |",
    ])
    for x in redlines:
        lines.append(
            f"| `{x['id']}` | `{x['provenance']}` | `{x['redline_class']}` / `{x['permanence']}` | {', '.join(x['soc'])} · `{', '.join(x['cann_affected'])}` "
            f"| **禁**：{x['forbidden_action']}<br>**替**：{x['safe_alternative']} "
            f"| {x['repro_evidence']}（{_fmt_source(x['source'])}，{x['verified_at']}） |"
        )

    lines.extend([
        "",
        "## 实测正例经验（L1）",
        "",
        "| ID | 来源 | SoC / CANN | 条件 $c$ 与策略 $s$ | 实测证据 $e$ 与链接 |",
        "| --- | :---: | --- | --- | --- |",
    ])
    for x in verified_skills:
        lines.append(
            f"| `{x['id']}` | `{x['provenance']}` | {', '.join(x['soc'])} · `{', '.join(x['cann_versions'])}` "
            f"| **c**：{x['condition']}<br>**s**：{x['strategy']} "
            f"| {x['evidence']}（{_fmt_source(x['source'])}，{x['verified_at']}） |"
        )

    lines.extend([
        "",
        "## 已证伪反例与踩坑（L1）",
        "",
        "| ID | 来源 | SoC / CANN | 证伪对象 / 条件 $c$ 与避坑策略 $s$ | 实测反例证据 $e$ 与链接 |",
        "| --- | :---: | --- | --- | --- |",
    ])
    for x in anti_patterns:
        lines.append(
            f"| `{x['id']}` | `{x['provenance']}` | {', '.join(x['soc'])} · `{', '.join(x['cann_versions'])}` "
            f"| **{x['title']}**<br>**c**：{x['condition']}<br>**s**：{x['strategy']} "
            f"| {x['evidence']}（{_fmt_source(x['source'])}，{x['verified_at']}） |"
        )

    lines.extend(["", "## 真机实测轨迹", ""])
    for t in traces:
        lines.extend([
            f"### `{t['id']}` — {t['title']}",
            f"- **环境**：{', '.join(t['soc'])} · CANN `{', '.join(t['cann_versions'])}` · `{t['provenance']}` · 核验：`{t['verified_at']}` · 来源：{_fmt_source(t['source'])}",
            f"- **基线**：{t['baseline']}",
            f"- **最终结果**：{t['final_result']}",
        ])
        for st in t["steps"]:
            lines.append(f"  - {st}")
        lines.append("")

    lines.extend([
        "## 真机实测硬件边界",
        "",
        "| ID | 来源 | SoC | 维度 | 实测值 | 测量上下文与来源 |",
        "| --- | :---: | --- | --- | --- | --- |",
    ])
    for h in limits:
        lines.append(
            f"| `{h['id']}` | `{h['provenance']}` | {', '.join(h['soc'])} | `{h['metric_class']}` | {h['measured_value']} "
            f"| {h['measurement_context']}（{_fmt_source(h['source'])}，{h['verified_at']}） |"
        )

    lines.extend([
        "",
        "## 归档原始微基准 CSV",
        "",
        f"共归档 **{len(bench_files)}** 份云端 Ascend 910B4（`CANN 9.2.1`）一手原始文件，位于 `benchmarks/910b4_microbench/`（含 `ENV_PROBE.txt` 及 `MB-01` ~ `MB-18` 全量 CSV）。",
        "",
        "---",
        "",
        "> 本文件由 `python scripts/build_readme.py` 自动生成。更新数据后请运行 `python scripts/build_readme.py && python scripts/build_readme.py --self-test && python scripts/check_freshness.py --offline --json`。",
        "",
    ])
    return "\n".join(lines)


def run_self_test() -> int:
    cases = []
    with tempfile.TemporaryDirectory(prefix="hub_v11_selftest_") as tmp:
        root = Path(tmp)
        (root / "data").mkdir()
        (root / "benchmarks" / "910b4_microbench" / "MB-01").mkdir(parents=True)
        (root / "benchmarks" / "910b4_microbench" / "MB-01" / "results.csv").write_text("hot_us\n2.32\n", encoding="utf-8")
        (root / "AGENTS.md").write_text("# test\n\n## OR-01 Test rule\nBody\n", encoding="utf-8")

        def write_base():
            (root / "data" / "verified_redlines.yaml").write_text(
                'section: "t"\ndescription: "t"\nitems:\n'
                '  - id: "R1"\n    title: "t"\n    redline_class: "precision_wa"\n    permanence: "hw_isa_law"\n'
                '    provenance: "public_verified"\n    soc: ["910B"]\n    cann_affected: ["9.0.0+"]\n'
                '    symptom: "s"\n    trigger_condition: "c"\n    forbidden_action: "f"\n    safe_alternative: "a"\n'
                '    repro_evidence: "e"\n    verified_at: "2026-12"\n'
                '    source: "https://github.com/org/repo/blob/main/a.md"\n',
                encoding="utf-8",
            )
            (root / "data" / "empirical_skills.yaml").write_text(
                'section: "t"\ndescription: "t"\nitems:\n'
                '  - id: "S1"\n    title: "t"\n    kind: "verified"\n    evidence_grade: "L1"\n'
                '    provenance: "first_party"\n    soc: ["910B4"]\n    cann_versions: ["9.2.1"]\n    op_class: ["dma"]\n'
                '    condition: "c"\n    strategy: "s"\n    evidence: "100 -> 50 µs (2.0x)"\n'
                '    verified_at: "2026-12"\n    source: "benchmarks/910b4_microbench/MB-01/results.csv"\n',
                encoding="utf-8",
            )
            (root / "data" / "tuning_traces.yaml").write_text(
                'section: "t"\ndescription: "t"\nitems:\n'
                '  - id: "T1"\n    title: "t"\n    provenance: "public_verified"\n    soc: ["910B3"]\n'
                '    cann_versions: ["9.0.0"]\n    op_class: ["dma"]\n    baseline: "100 µs"\n'
                '    final_result: "50 µs (2.0x)"\n    steps:\n      - "step1"\n    verified_at: "2026-12"\n'
                '    source: "https://github.com/org/repo/blob/main/a.md"\n',
                encoding="utf-8",
            )
            (root / "data" / "measured_hw_limits.yaml").write_text(
                'section: "t"\ndescription: "t"\nitems:\n'
                '  - id: "H1"\n    title: "t"\n    provenance: "first_party"\n    soc: ["910B4"]\n'
                '    metric_class: "launch_floor"\n    measured_value: "2.32 µs"\n    measurement_context: "test"\n'
                '    verified_at: "2026-12"\n    source: "benchmarks/910b4_microbench/MB-01/results.csv"\n',
                encoding="utf-8",
            )

        write_base()
        _, errs = validate_all(root)
        assert not errs, f"Baseline self-test unexpectedly failed: {errs}"

        write_base()
        p = root / "data" / "empirical_skills.yaml"
        p.write_text(p.read_text(encoding="utf-8").replace("100 -> 50 µs (2.0x)", "显著提速效果立竿见影"), encoding="utf-8")
        _, errs = validate_all(root)
        assert any("qualitative-only rejected" in e for e in errs), errs
        cases.append("qualitative-only rejected")

        write_base()
        p = root / "data" / "verified_redlines.yaml"
        p.write_text(p.read_text(encoding="utf-8").replace("https://github.com/org/repo/blob/main/a.md", "https://github.com/Ascend/agent-skills"), encoding="utf-8")
        _, errs = validate_all(root)
        assert any("bare GitHub repo root URL forbidden" in e for e in errs), errs
        cases.append("bare GitHub repo root URL rejected")

        write_base()
        p = root / "data" / "measured_hw_limits.yaml"
        p.write_text(p.read_text(encoding="utf-8").replace('measurement_context: "test"', 'measurement_context: "TBD"'), encoding="utf-8")
        _, errs = validate_all(root)
        assert any("TBD/TODO placeholder forbidden" in e for e in errs), errs
        cases.append("TBD placeholder rejected")

        write_base()
        p = root / "data" / "verified_redlines.yaml"
        txt = p.read_text(encoding="utf-8").replace('permanence: "hw_isa_law"', 'permanence: "version_bug"').replace('cann_affected: ["9.0.0+"]', 'cann_affected: ["all"]')
        p.write_text(txt, encoding="utf-8")
        _, errs = validate_all(root)
        assert any("MUST pin exact CANN version" in e for e in errs), errs
        cases.append("wildcard version_bug rejected")

        write_base()
        p = root / "data" / "empirical_skills.yaml"
        p.write_text(p.read_text(encoding="utf-8").replace("benchmarks/910b4_microbench/MB-01/results.csv", "benchmarks/910b4_microbench/MB-99/missing.csv"), encoding="utf-8")
        _, errs = validate_all(root)
        assert any("first_party benchmark artifact missing/empty" in e for e in errs), errs
        cases.append("missing first_party CSV rejected")

        write_base()
        p = root / "data" / "empirical_skills.yaml"
        p.write_text(p.read_text(encoding="utf-8").replace('soc: ["910B4"]', 'soc: ["910C"]'), encoding="utf-8")
        _, errs = validate_all(root)
        assert any("out-of-scope token" in e for e in errs), errs
        cases.append("non-910B scope violation rejected")

        write_base()
        bad_csv = root / "benchmarks" / "910b4_microbench" / "MB-01" / "results.csv"
        bad_csv.write_text("hot_us,aiv_time_us\n1.50,3.30\n", encoding="utf-8")
        _, errs = validate_all(root)
        assert any("CSV integrity violation" in e for e in errs), errs
        cases.append("corrupt CSV (aiv_time>hot_us) rejected")

    print(f"[OK] Gate self-tests passed ({len(cases)}/7): {', '.join(cases)}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate V11 910B Ascend C++ pure-empirical datasets and build README.md")
    parser.add_argument("--check", action="store_true", help="Verify README.md is up to date without overwriting")
    parser.add_argument("--self-test", action="store_true", help="Run negative unit tests against validation gates")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    datasets, errors = validate_all(ROOT)
    if errors:
        for e in errors:
            print(f"[ERROR] {e}", file=sys.stderr)
        return 1

    rendered = render_readme(datasets)
    if args.check:
        if not README_PATH.is_file():
            print("[ERROR] README.md does not exist", file=sys.stderr)
            return 1
        current = README_PATH.read_text(encoding="utf-8")
        if current != rendered:
            print("[ERROR] README.md is out of sync with data/. Run: python scripts/build_readme.py", file=sys.stderr)
            return 1
        print("[OK] V11 910B pure-empirical schemas, benchmark CSVs, scope purity & README.md sync verified.")
        return 0

    README_PATH.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"[OK] Generated {README_PATH.name} ({len(rendered)} chars).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
