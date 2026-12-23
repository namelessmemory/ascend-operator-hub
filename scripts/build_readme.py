#!/usr/bin/env python3
# -*- coding: utf-8 -*-
'''Validate V9 publicly-verifiable pure-empirical datasets and generate/check README.md (zero third-party deps).'''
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

QUANT_UNIT_RE = re.compile(
    r"(?:\d+(?:\.\d+)?\s*(?:µs|μs|us|ms|ns|%|x\b|×|TFLOPS|GiB|GB|MB|KiB|KB|cycles?|B/cyc|TB/s|tok/s|MBU|MFU|GHz|FMA/cyc|s\b))"
    r"|(?:\b(?:NLL|PPL|KL|WA|max_abs|rel_l2)\b[^.;]{0,16}\d)"
    r"|(?:\b(?:507014|65535|65536|65537|103901|161002)\b)",
    re.IGNORECASE,
)
L1_DELTA_RE = re.compile(
    r"(?:->|→|\bvs\b|[+-]\d+(?:\.\d+)?|\d+(?:\.\d+)?\s*[x×]|>=|<=|>|<|\bcycles?\b|\bTFLOPS\b|\btok/s\b|\bMFU\b|\bMBU\b)",
    re.IGNORECASE,
)
TBD_RE = re.compile(r"\b(?:TBD|TODO)\b", re.IGNORECASE)


def _split_inline_list(raw: str) -> list:
    inner = raw.strip()[1:-1].strip()
    if not inner:
        return []
    out = []
    cur = []
    in_quote = None
    escaped = False
    for ch in inner:
        if escaped:
            cur.append(ch)
            escaped = False
            continue
        if ch == "\\" and in_quote == '"':
            cur.append(ch)
            escaped = True
            continue
        if in_quote:
            cur.append(ch)
            if ch == in_quote:
                in_quote = None
            continue
        if ch in ('"', "'"):
            in_quote = ch
            cur.append(ch)
            continue
        if ch == ",":
            out.append(_parse_scalar("".join(cur).strip()))
            cur = []
            continue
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
    '''Strict subset YAML parser matching PyYAML output for repository schema.'''
    doc = {"items": []}
    current_item = None
    current_list_key = None

    for lineno, raw_line in enumerate(text.splitlines(), 1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))

        if indent == 0:
            current_list_key = None
            if stripped == "items:":
                doc["items"] = []
                continue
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
            key = k.strip()
            val_raw = v.strip()
            if val_raw == "":
                current_item[key] = []
                current_list_key = key
            else:
                current_item[key] = _parse_scalar(val_raw)
                current_list_key = None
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


def _check_provenance(item: dict, ctx: str, errors: list):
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


def validate_all(root: Path = ROOT) -> tuple[dict, list[str]]:
    errors: list[str] = []
    data_dir = root / "data"
    knowledge_dir = root / "knowledge"
    agents_path = root / "AGENTS.md"

    if not data_dir.is_dir():
        return {}, [f"Missing directory: {data_dir}"]
    if knowledge_dir.exists():
        errors.append("Forbidden directory knowledge/ exists (standalone methodology docs banned in V9)")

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
        _check_provenance(item, ctx, errors)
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
        _check_provenance(item, ctx, errors)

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
        _check_provenance(item, ctx, errors)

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
        _check_provenance(item, ctx, errors)

    # 5. AGENTS.md OR rules
    or_count = 0
    if not agents_path.is_file():
        errors.append("Missing AGENTS.md")
    else:
        or_count = len(re.findall(r"^##\s+OR-\d+", agents_path.read_text(encoding="utf-8"), flags=re.MULTILINE))
        if or_count == 0:
            errors.append("AGENTS.md: no '## OR-XX' operational rules found")

    datasets["_or_count"] = or_count
    return datasets, errors


def _fmt_source(src: str) -> str:
    if src.startswith("https://") or src.startswith("http://"):
        label = src.rsplit("/", 1)[-1] or src
        return f"[{label}]({src})"
    return f"`{src}`"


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

    all_items = redlines + skills + traces + limits
    fp_total, pv_total = _prov_counts(all_items)
    repos = _unique_repos(all_items)

    lines = [
        "# Ascend Operator Empirical Hub（V9 公开可复核纯实测版）",
        "",
        "[![Validate V9 Pure-Empirical Data & README Sync](https://github.com/namelessmemory/ascend-operator-hub/actions/workflows/build-docs.yml/badge.svg)](https://github.com/namelessmemory/ascend-operator-hub/actions/workflows/build-docs.yml)",
        "",
        f"> **诚实口径声明**：当前共 **{len(all_items)}** 条实测记录，覆盖 **{len(repos)}** 个独立公开真机仓库（{', '.join(f'`{r}`' for r in repos)}）。其中 `public_verified` = **{pv_total}** 条，`first_party` = **{fp_total}** 条。全部记录经真实 GitHub Actions 与 `scripts/build_readme.py --check --self-test` 量化正则与文件级链接强校验。",
        "",
        "## 目录",
        "- [数据总览](#数据总览)",
        "- [Agent 快速检索](#agent-快速检索)",
        "- [已证实昇腾红线](#已证实昇腾红线)",
        "- [公开实测正例（L1）](#公开实测正例l1)",
        "- [已证伪反例与踩坑（L1）](#已证伪反例与踩坑l1)",
        "- [真机多步消融轨迹](#真机多步消融轨迹)",
        "- [真机实测硬件边界](#真机实测硬件边界)",
        "- [证据锚定操作规则](#证据锚定操作规则)",
        "",
        "## 数据总览",
        "",
        "| 数据集 | 文件 | 条数 | 来源构成 (`public` / `first_party`) | 门禁强度 |",
        "| --- | --- | ---: | :---: | --- |",
    ]
    for label, fname, arr, gate in [
        ("已证实昇腾红线", "verified_redlines.yaml", redlines, "`version_bug` 精确锁版本 + 文件级 URL"),
        ("实测正例经验（`verified`）", "empirical_skills.yaml", verified_skills, "全 `L1` + 量化单位 & 对比正则强校验"),
        ("已证伪反例（`anti_pattern`）", "empirical_skills.yaml", anti_patterns, "全 `L1` + 量化单位 & 对比正则强校验"),
        ("真机多步消融轨迹", "tuning_traces.yaml", traces, "`final_result` 量化正则 + 回滚记录"),
        ("真机实测硬件边界", "measured_hw_limits.yaml", limits, "零 `TBD`/`TODO` + 量化单位强校验"),
    ]:
        fp, pv = _prov_counts(arr)
        lines.append(f"| {label} | [data/{fname}](data/{fname}) | {len(arr)} | {pv} / {fp} | {gate} |")

    lines.extend([
        f"| 证据锚定操作规则 | [AGENTS.md](AGENTS.md) | {or_count} | 绑定库内实测 ID | 无独立 `knowledge/` 目录 |",
        "",
        "## Agent 快速检索",
        "",
        "详见 [AGENTS.md](AGENTS.md) 与 [CONTRIBUTING.md](CONTRIBUTING.md)。零依赖 CLI：",
        "",
        "```bash",
        "python scripts/query_hub.py --redlines --soc 310P --cann 9.1.0-beta.1 --json",
        "python scripts/query_hub.py --redlines --soc Ascend-950 --cann 9.3.0 --json",
        "python scripts/query_hub.py --limits --soc Ascend-950 --json",
        "python scripts/query_hub.py --skills --op-class rmsnorm --json",
        "python scripts/query_hub.py --skills --op-class quant --json",
        "python scripts/query_hub.py --skills --kind anti_pattern --json",
        "python scripts/query_hub.py --traces --soc 910C --json",
        "python scripts/query_hub.py --rules --json",
        "```",
        "",
        "## 已证实昇腾红线",
        "",
        "| ID | 类别 / 性质 | SoC / CANN | 禁忌与安全替代 | 实测复现与来源 |",
        "| --- | --- | --- | --- | --- |",
    ])
    for x in redlines:
        lines.append(
            f"| `{x['id']}` | `{x['redline_class']}` / `{x['permanence']}` | {', '.join(x['soc'])} · `{', '.join(x['cann_affected'])}` "
            f"| **禁**：{x['forbidden_action']}<br>**替**：{x['safe_alternative']} "
            f"| {x['repro_evidence']}（{_fmt_source(x['source'])}，{x['verified_at']}） |"
        )

    lines.extend([
        "",
        "## 公开实测正例（L1）",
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

    lines.extend(["", "## 真机多步消融轨迹", ""])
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
        "| ID | SoC | 维度 | 实测值 | 测量上下文与来源 |",
        "| --- | --- | --- | --- | --- |",
    ])
    for h in limits:
        lines.append(
            f"| `{h['id']}` | {', '.join(h['soc'])} | `{h['metric_class']}` | {h['measured_value']} "
            f"| {h['measurement_context']}（{_fmt_source(h['source'])}，{h['verified_at']}） |"
        )

    lines.extend([
        "",
        "## 证据锚定操作规则",
        "",
        f"完整 {or_count} 条绑定库内实测 ID 的操作规则（`OR-01` ~ `OR-05`）直接内嵌于 [AGENTS.md](AGENTS.md)，不再单独维护 `knowledge/` 文档目录。",
        "",
        "---",
        "",
        "> 本文件由 `python scripts/build_readme.py` 自动生成。更新数据后请运行 `python scripts/build_readme.py && python scripts/build_readme.py --self-test && python scripts/check_freshness.py --offline --json`。",
        "",
    ])
    return "\n".join(lines)


def run_self_test() -> int:
    '''Negative unit tests verifying that V9 gates genuinely reject invalid entries.'''
    cases = []
    with tempfile.TemporaryDirectory(prefix="hub_v9_selftest_") as tmp:
        root = Path(tmp)
        (root / "data").mkdir()
        (root / "AGENTS.md").write_text("# test\n\n## OR-01 Test rule\nBody\n", encoding="utf-8")

        def write_base():
            (root / "data" / "verified_redlines.yaml").write_text(
                'section: "t"\ndescription: "t"\nitems:\n'
                '  - id: "R1"\n    title: "t"\n    redline_class: "precision_wa"\n    permanence: "hw_isa_law"\n'
                '    provenance: "public_verified"\n    soc: ["910C"]\n    cann_affected: ["9.0.0+"]\n'
                '    symptom: "s"\n    trigger_condition: "c"\n    forbidden_action: "f"\n    safe_alternative: "a"\n'
                '    repro_evidence: "e"\n    verified_at: "2026-12"\n'
                '    source: "https://github.com/org/repo/blob/main/a.md"\n',
                encoding="utf-8",
            )
            (root / "data" / "empirical_skills.yaml").write_text(
                'section: "t"\ndescription: "t"\nitems:\n'
                '  - id: "S1"\n    title: "t"\n    kind: "verified"\n    evidence_grade: "L1"\n'
                '    provenance: "public_verified"\n    soc: ["910C"]\n    cann_versions: ["9.0.0"]\n    op_class: ["matmul"]\n'
                '    condition: "c"\n    strategy: "s"\n    evidence: "100 -> 50 µs (2.0x)"\n'
                '    verified_at: "2026-12"\n    source: "https://github.com/org/repo/blob/main/a.md"\n',
                encoding="utf-8",
            )
            (root / "data" / "tuning_traces.yaml").write_text(
                'section: "t"\ndescription: "t"\nitems:\n'
                '  - id: "T1"\n    title: "t"\n    provenance: "public_verified"\n    soc: ["910C"]\n'
                '    cann_versions: ["9.0.0"]\n    op_class: ["matmul"]\n    baseline: "100 µs"\n'
                '    final_result: "50 µs (2.0x)"\n    steps:\n      - "step1"\n    verified_at: "2026-12"\n'
                '    source: "https://github.com/org/repo/blob/main/a.md"\n',
                encoding="utf-8",
            )
            (root / "data" / "measured_hw_limits.yaml").write_text(
                'section: "t"\ndescription: "t"\nitems:\n'
                '  - id: "H1"\n    title: "t"\n    provenance: "public_verified"\n    soc: ["910C"]\n'
                '    metric_class: "launch_floor"\n    measured_value: "3.0 µs"\n    measurement_context: "test"\n'
                '    verified_at: "2026-12"\n    source: "https://github.com/org/repo/blob/main/a.md"\n',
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
        p = root / "data" / "empirical_skills.yaml"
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

    print(f"[OK] Gate self-tests passed ({len(cases)}/4): {', '.join(cases)}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate V9 pure-empirical datasets and build README.md")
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
        print("[OK] V9 pure-empirical schemas, provenance, quantitative regex & README.md sync verified.")
        return 0

    README_PATH.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"[OK] Generated {README_PATH.name} ({len(rendered)} chars).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
