#!/usr/bin/env python3
# -*- coding: utf-8 -*-
'''Validate pure-empirical V7 datasets and generate/check README.md (zero third-party deps).'''
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
KNOWLEDGE_DIR = ROOT / "knowledge"
README_PATH = ROOT / "README.md"

ALLOWED_DATA_FILES = {
    "verified_redlines.yaml",
    "empirical_skills.yaml",
    "tuning_traces.yaml",
    "hardware_baselines.yaml",
}
ALLOWED_KNOWLEDGE_FILES = {
    "meta_skills.md",
}

ALLOWED_REDLINE_CLASSES = {"compiler_bug_wa", "precision_wa", "illegal_access_oom", "hang_sync"}
ALLOWED_PERMANENCE = {"version_bug", "hw_isa_law"}
ALLOWED_SKILL_KINDS = {"verified", "anti_pattern"}
ALLOWED_EVIDENCE_GRADES = {"L1", "L2"}
VERIFIED_AT_RE = re.compile(r"^\d{4}-\d{2}$")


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


def validate_all(root: Path = ROOT) -> tuple[dict, list[str]]:
    errors: list[str] = []
    data_dir = root / "data"
    knowledge_dir = root / "knowledge"

    if not data_dir.is_dir():
        return {}, [f"Missing directory: {data_dir}"]
    if not knowledge_dir.is_dir():
        return {}, [f"Missing directory: {knowledge_dir}"]

    actual_data = {p.name for p in data_dir.iterdir() if p.is_file()}
    extra_data = sorted(actual_data - ALLOWED_DATA_FILES)
    missing_data = sorted(ALLOWED_DATA_FILES - actual_data)
    if extra_data:
        errors.append(f"Forbidden non-empirical files in data/: {extra_data}")
    if missing_data:
        errors.append(f"Missing required files in data/: {missing_data}")

    actual_knowledge = {p.name for p in knowledge_dir.iterdir() if p.is_file()}
    extra_knowledge = sorted(actual_knowledge - ALLOWED_KNOWLEDGE_FILES)
    missing_knowledge = sorted(ALLOWED_KNOWLEDGE_FILES - actual_knowledge)
    if extra_knowledge:
        errors.append(f"Forbidden generic files in knowledge/: {extra_knowledge}")
    if missing_knowledge:
        errors.append(f"Missing required files in knowledge/: {missing_knowledge}")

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
        if item.get("evidence_grade") not in ALLOWED_EVIDENCE_GRADES:
            errors.append(f"{ctx}: evidence_grade MUST be L1 or L2 (L3 banned), got {item.get('evidence_grade')!r}")
        _require_non_empty_list(item, "soc", ctx, errors)
        _require_non_empty_list(item, "cann_versions", ctx, errors)
        _require_non_empty_list(item, "op_class", ctx, errors)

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
        _require_non_empty_list(item, "soc", ctx, errors)
        _require_non_empty_list(item, "cann_versions", ctx, errors)
        _require_non_empty_list(item, "op_class", ctx, errors)
        _require_non_empty_list(item, "steps", ctx, errors)

    # 4. hardware_baselines.yaml
    hb = datasets.get("hardware_baselines.yaml", {}).get("items", [])
    seen_hb = set()
    hb_required = (
        "sku", "arch", "aic_cores", "aiv_cores", "hbm_gb",
        "ub_kb_physical", "ub_kb_safe", "l1_kb", "l0_kb", "l2_mb",
        "icache_kb", "hbm_bw_gbs_ref", "cube_fp16_tflops_ref",
        "vec_fp16_tflops_ref", "launch_empty_us_ref", "dma_align_best",
        "verified_at", "source",
    )
    for i, item in enumerate(hb):
        ctx = f"hardware_baselines[{i}] ({item.get('sku', '?')})"
        sku = item.get("sku", "")
        if not sku or sku in seen_hb:
            errors.append(f"{ctx}: missing or duplicate sku")
        seen_hb.add(sku)
        for f in hb_required:
            _require_non_empty_str(item, f, ctx, errors)
        if not VERIFIED_AT_RE.match(str(item.get("verified_at", ""))):
            errors.append(f"{ctx}: verified_at must be YYYY-MM")
        _require_non_empty_list(item, "soc", ctx, errors)

    # 5. meta_skills.md
    meta_path = knowledge_dir / "meta_skills.md"
    meta_count = 0
    if meta_path.is_file():
        meta_text = meta_path.read_text(encoding="utf-8")
        meta_count = len(re.findall(r"^##\s+MS-\d+", meta_text, flags=re.MULTILINE))
        if meta_count == 0:
            errors.append("knowledge/meta_skills.md: no '## MS-XX' entries found")

    datasets["_meta_count"] = meta_count
    return datasets, errors


def _fmt_source(src: str) -> str:
    if src.startswith("https://") or src.startswith("http://"):
        label = src.rsplit("/", 1)[-1] or src
        return f"[{label}]({src})"
    return f"`{src}`"


def render_readme(datasets: dict) -> str:
    redlines = datasets["verified_redlines.yaml"]["items"]
    skills = datasets["empirical_skills.yaml"]["items"]
    verified_skills = [x for x in skills if x["kind"] == "verified"]
    anti_patterns = [x for x in skills if x["kind"] == "anti_pattern"]
    traces = datasets["tuning_traces.yaml"]["items"]
    baselines = datasets["hardware_baselines.yaml"]["items"]
    meta_count = datasets.get("_meta_count", 0)

    lines = [
        "# Ascend Operator Empirical Hub（V7 纯实测昇腾算子调优知识库）",
        "",
        "> **100% 纯实测原则**：本库只收录真机实测或开源/线上日志证实的数据——不含通用教材、不含纯链接目录、不含无量化证据的 `L3` 猜测。所有条目受 `scripts/build_readme.py --check` 与 `scripts/check_freshness.py --offline` 硬门禁守护。",
        "",
        "## 目录",
        "- [数据总览](#数据总览)",
        "- [Agent 快速检索](#agent-快速检索)",
        "- [已证实绝对红线](#已证实绝对红线)",
        "- [实测正例经验](#实测正例经验)",
        "- [已证伪反例与踩坑](#已证伪反例与踩坑)",
        "- [真机多步消融轨迹](#真机多步消融轨迹)",
        "- [硬件实测基线与天花板](#硬件实测基线与天花板)",
        "- [调优元纪律（Meta-Skills）](#调优元纪律meta-skills)",
        "",
        "## 数据总览",
        "",
        "| 数据集 | 文件 | 条数 | 准入标准 |",
        "| --- | --- | ---: | --- |",
        f"| 已证实绝对红线 | [data/verified_redlines.yaml](data/verified_redlines.yaml) | {len(redlines)} | 实测 Bug/WA/OOM/超时/截断；`version_bug` 精确锁 CANN 版本 |",
        f"| 实测正例经验（`verified`） | [data/empirical_skills.yaml](data/empirical_skills.yaml) | {len(verified_skills)} | 仅允许 `L1`/`L2` 量化 $\\sigma=(c,s,e)$ |",
        f"| 已证伪反例（`anti_pattern`） | [data/empirical_skills.yaml](data/empirical_skills.yaml) | {len(anti_patterns)} | 仅允许 `L1`/`L2` 量化反例证据 |",
        f"| 真机多步消融轨迹 | [data/tuning_traces.yaml](data/tuning_traces.yaml) | {len(traces)} | 含前后实测数据及回滚分支 |",
        f"| 硬件实测基线 | [data/hardware_baselines.yaml](data/hardware_baselines.yaml) | {len(baselines)} | 按 SKU 核实天花板与底噪 |",
        f"| 调优元纪律 | [knowledge/meta_skills.md](knowledge/meta_skills.md) | {meta_count} | 绑定实测现象的调优闭环纪律 |",
        "",
        "## Agent 快速检索",
        "",
        "详见 [AGENTS.md](AGENTS.md) 与 [CONTRIBUTING.md](CONTRIBUTING.md)。核心零依赖 CLI：",
        "",
        "```bash",
        "# Step 0: 查询当前 SoC + CANN 的已证实绝对红线（version_bug 精确匹配版本）",
        "python scripts/query_hub.py --redlines --soc 910B --cann 9.1.0 --json",
        "",
        "# Step 1: 查询硬件基线与天花板",
        "python scripts/query_hub.py --hardware --soc 910B4 --json",
        "",
        "# Step 2: 查询实测正例、反例与多步消融轨迹",
        "python scripts/query_hub.py --skills --soc 910C --op-class attention --json",
        "python scripts/query_hub.py --skills --kind anti_pattern --json",
        "python scripts/query_hub.py --traces --soc Ascend-950 --json",
        "",
        "# Step 3: 查询调优元纪律",
        "python scripts/query_hub.py --meta --json",
        "```",
        "",
        "## 已证实绝对红线",
        "",
        "| ID | 类别 / 性质 | SoC / CANN | 禁忌与安全替代 | 实测复现与来源 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for x in redlines:
        soc = ", ".join(x["soc"])
        cann = ", ".join(x["cann_affected"])
        lines.append(
            f"| `{x['id']}` | `{x['redline_class']}` / `{x['permanence']}` | {soc} · `{cann}` "
            f"| **禁**：{x['forbidden_action']}<br>**替**：{x['safe_alternative']} "
            f"| {x['repro_evidence']}（{_fmt_source(x['source'])}，{x['verified_at']}） |"
        )

    lines.extend([
        "",
        "## 实测正例经验",
        "",
        "| ID | 等级 | SoC / CANN | 条件 $c$ 与策略 $s$ | 实测证据 $e$ 与来源 |",
        "| --- | :---: | --- | --- | --- |",
    ])
    for x in verified_skills:
        soc = ", ".join(x["soc"])
        cann = ", ".join(x["cann_versions"])
        lines.append(
            f"| `{x['id']}` | `{x['evidence_grade']}` | {soc} · `{cann}` "
            f"| **c**：{x['condition']}<br>**s**：{x['strategy']} "
            f"| {x['evidence']}（{_fmt_source(x['source'])}，{x['verified_at']}） |"
        )

    lines.extend([
        "",
        "## 已证伪反例与踩坑",
        "",
        "| ID | 等级 | SoC / CANN | 证伪对象 / 条件 $c$ 与避坑策略 $s$ | 实测反例证据 $e$ 与来源 |",
        "| --- | :---: | --- | --- | --- |",
    ])
    for x in anti_patterns:
        soc = ", ".join(x["soc"])
        cann = ", ".join(x["cann_versions"])
        lines.append(
            f"| `{x['id']}` | `{x['evidence_grade']}` | {soc} · `{cann}` "
            f"| **{x['title']}**<br>**c**：{x['condition']}<br>**s**：{x['strategy']} "
            f"| {x['evidence']}（{_fmt_source(x['source'])}，{x['verified_at']}） |"
        )

    lines.extend([
        "",
        "## 真机多步消融轨迹",
        "",
    ])
    for t in traces:
        soc = ", ".join(t["soc"])
        cann = ", ".join(t["cann_versions"])
        lines.extend([
            f"### `{t['id']}` — {t['title']}",
            f"- **环境**：{soc} · CANN `{cann}` · 核验：`{t['verified_at']}` · 来源：{_fmt_source(t['source'])}",
            f"- **基线**：{t['baseline']}",
            f"- **最终结果**：{t['final_result']}",
        ])
        for st in t["steps"]:
            lines.append(f"  - {st}")
        lines.append("")

    lines.extend([
        "## 硬件实测基线与天花板",
        "",
        "| SKU | SoC | AIC / AIV | UB (物理/安全) | L1 I-Cache | HBM BW / Cube FP16 | 空核底噪 ref | 来源 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ])
    for b in baselines:
        soc = ", ".join(b["soc"])
        lines.append(
            f"| `{b['sku']}` | {soc} | {b['aic_cores']} / {b['aiv_cores']} "
            f"| {b['ub_kb_physical']} / {b['ub_kb_safe']} KB | {b['icache_kb']} "
            f"| {b['hbm_bw_gbs_ref']} / {b['cube_fp16_tflops_ref']} | {b['launch_empty_us_ref']} "
            f"| {_fmt_source(b['source'])} ({b['verified_at']}) |"
        )

    lines.extend([
        "",
        "## 调优元纪律（Meta-Skills）",
        "",
        f"完整 {meta_count} 条实测调优元纪律见 [knowledge/meta_skills.md](knowledge/meta_skills.md)（`MS-01` ~ `MS-07`：开工红线门禁、`.o < 32 KiB` 与本地门禁前置、2 轮无增益架构跃迁、每 3 版减法消融、配对 A/B 与 OJ 噪声认知、Eager/Graph 双验收、正反例回写闭环）。",
        "",
        "---",
        "",
        "> 本文件由 `python scripts/build_readme.py` 自动生成，请勿手工直接修改。更新数据后运行 `python scripts/build_readme.py && python scripts/check_freshness.py --offline --json`。",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate V7 pure-empirical datasets and build README.md")
    parser.add_argument("--check", action="store_true", help="Verify README.md is up to date without overwriting")
    args = parser.parse_args()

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
        print("[OK] V7 pure-empirical schemas & README.md sync verified.")
        return 0

    README_PATH.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"[OK] Generated {README_PATH.name} ({len(rendered)} chars).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
