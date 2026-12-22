#!/usr/bin/env python3
"""Build and validate README.md from structured YAML files in data/.

Zero third-party dependencies required (uses PyYAML when installed, and falls
back to a strict stdlib parser for single-line double-quoted values and inline
bracket lists).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

DATA_ORDER = [
    "docs_and_tools.yaml",
    "core_ops_and_dsl.yaml",
    "papers.yaml",
    "deep_dives.yaml",
]
VERIFIED_REDLINES_FILE = "verified_redlines.yaml"
EMPIRICAL_SKILLS_FILE = "empirical_skills.yaml"
HARDWARE_BASELINES_FILE = "hardware_baselines.yaml"
TUNING_TRACES_FILE = "tuning_traces.yaml"

KNOWLEDGE_DOCS = [
    ("hardware_specs.md", "AIC/AIV 1:2 分离架构、910B 片上存储预算（192 KiB UB）、Ascend 950 / A5 架构差异与代际硬隔离矩阵"),
    ("msopprof_diagnosis.md", "`msprobe` / `mssanitizer` / `msprof op` / `msprof-analyze` 工具速查、流水线单元、症状诊断矩阵与 Roofline 指标"),
    ("ascendc_pitfalls.md", "32B/512B 对齐、双缓冲 UB 减半、ND/NZ 布局、`TQue`/同步死锁、FP32 累加与 CUDA→昇腾移植陷阱"),
    ("gemm_and_layout.md", "Cube 流水线分块、`FRACTAL_NZ` 布局、FixPipe 融合、L2 Swizzle 与 Grouped/MoE GEMM 模式"),
    ("attention_mla_fusion.md", "AIC/AIV 非对称流水、Online Softmax 与 skip-scale、1C2V vs 1C1V 权衡、MLA/DSA 稀疏访存与融合"),
    ("moe_comm_and_quant.md", "MoE EP 通算重叠（A2/A3 `MC2` vs A5 `HCOMM`/`UBMEM`/`URMA`）与低比特量化（`W4A16`/`FP8`/`HiF8`/`MXFP4`）"),
    ("meta_skills.md", "实战调优元规则（Meta-Skills MS-01~MS-07）：.o < 32 KiB 门禁、连续 2 轮无增益切架构、每 3 版减法消融与版本绑定禁忌晋升"),
]

REQUIRED_FIELDS = ("title", "url", "tier", "type", "topics", "soc", "tldr", "added_at")
ALLOWED_TIERS = {"S", "A"}
ALLOWED_TYPES = {"doc", "tool", "repo", "paper", "ppt", "video", "blog"}
REQUIRED_SKILL_FIELDS = (
    "id",
    "title",
    "kind",
    "tier",
    "evidence_grade",
    "soc",
    "cann",
    "cann_tested",
    "reverify_on_upgrade",
    "verified_at",
    "op_class",
    "condition",
    "strategy",
    "evidence",
    "source",
    "added_at",
)
REQUIRED_HARDWARE_FIELDS = (
    "sku",
    "soc",
    "arch",
    "aic_cores",
    "aiv_cores",
    "ub_kb_physical",
    "l1_kb",
    "icache_kb",
    "hbm_bw_gbs_ref",
    "cube_fp16_tflops_ref",
    "vec_fp16_tflops_ref",
    "launch_empty_us_ref",
    "dma_align_best",
    "verified_at",
    "source",
)
REQUIRED_TRACE_FIELDS = (
    "id",
    "title",
    "soc",
    "cann",
    "operator",
    "final_result",
    "steps",
    "key_lesson",
    "verified_at",
    "source",
)
ALLOWED_SKILL_KINDS = {"verified", "anti_pattern"}
REQUIRED_REDLINE_FIELDS = (
    "id",
    "title",
    "redline_class",
    "permanence",
    "soc",
    "cann",
    "trigger_condition",
    "prohibited_action",
    "safe_alternative",
    "evidence",
    "detection_cmd",
    "verified_at",
    "source",
)
ALLOWED_REDLINE_CLASSES = {"compiler_bug_wa", "precision_wa", "deadlock_hang", "illegal_access_oom", "isa_incompatible"}
ALLOWED_PERMANENCE = {"version_bug", "hw_isa_law"}
REDLINE_CLASS_ORDER = {"compiler_bug_wa": 0, "isa_incompatible": 1, "deadlock_hang": 2, "illegal_access_oom": 3, "precision_wa": 4}
ALLOWED_EVIDENCE_GRADES = {"L1", "L2", "L3"}
ALLOWED_REVERIFY = {"minor", "major"}
GRADE_ORDER = {"L1": 0, "L2": 1, "L3": 2}
TIER_ORDER = {"S": 0, "A": 1}
KIND_ORDER = {"anti_pattern": 0, "verified": 1}


def _strip_inline_comment(text: str) -> str:
    in_quotes = False
    escaped = False
    for idx, ch in enumerate(text):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_quotes:
            escaped = True
            continue
        if ch == '"':
            in_quotes = not in_quotes
        elif ch == "#" and not in_quotes:
            return text[:idx].rstrip()
    return text.rstrip()


def _parse_scalar(raw: str) -> Any:
    val = raw.strip()
    if val == "[]":
        return []
    if val.startswith("[") and val.endswith("]"):
        return json.loads(val)
    if val.startswith('"') and val.endswith('"'):
        return json.loads(val)
    if val.startswith("'") and val.endswith("'"):
        return val[1:-1]
    return val


def parse_yaml_stdlib(content: str, filename: str) -> dict[str, Any]:
    doc: dict[str, Any] = {"items": []}
    current_item: dict[str, Any] | None = None
    in_items = False

    for lineno, raw_line in enumerate(content.splitlines(), start=1):
        cleaned = _strip_inline_comment(raw_line)
        if not cleaned.strip():
            continue

        stripped = cleaned.lstrip()
        indent = len(cleaned) - len(stripped)

        if indent == 0:
            if not stripped.startswith("items:"):
                in_items = False
                key, sep, rest = stripped.partition(":")
                if not sep:
                    raise ValueError(f"{filename}:{lineno}: invalid top-level line: {raw_line!r}")
                doc[key.strip()] = _parse_scalar(rest)
            else:
                in_items = True
                _, _, rest = stripped.partition(":")
                rest = rest.strip()
                if rest == "[]":
                    doc["items"] = []
                elif rest:
                    raise ValueError(f"{filename}:{lineno}: unsupported items header: {raw_line!r}")
            continue

        if not in_items:
            raise ValueError(f"{filename}:{lineno}: unexpected indentation outside items: {raw_line!r}")

        if stripped.startswith("- "):
            current_item = {}
            doc["items"].append(current_item)
            stripped = stripped[2:].strip()
            if not stripped:
                continue
        elif current_item is None:
            raise ValueError(f"{filename}:{lineno}: item field before list item: {raw_line!r}")

        key, sep, rest = stripped.partition(":")
        if not sep:
            raise ValueError(f"{filename}:{lineno}: expected key: value, got {raw_line!r}")
        current_item[key.strip()] = _parse_scalar(rest)

    return doc


def load_yaml_text(content: str, filename: str) -> dict[str, Any]:
    try:
        import yaml  # type: ignore

        data = yaml.safe_load(content)
        if not isinstance(data, dict):
            raise ValueError(f"{filename}: root YAML node must be a mapping")
        return data
    except ModuleNotFoundError:
        return parse_yaml_stdlib(content, filename)


def validate_doc(doc: dict[str, Any], filename: str) -> None:
    if not isinstance(doc.get("section"), str) or not doc["section"].strip():
        raise ValueError(f"{filename}: missing non-empty 'section'")
    if not isinstance(doc.get("description"), str):
        raise ValueError(f"{filename}: missing 'description'")
    items = doc.get("items")
    if not isinstance(items, list):
        raise ValueError(f"{filename}: 'items' must be a list")

    for idx, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"{filename}: item #{idx} must be a mapping")
        for field in REQUIRED_FIELDS:
            if field not in item:
                raise ValueError(f"{filename}: item #{idx} missing required field '{field}'")
        if item["tier"] not in ALLOWED_TIERS:
            raise ValueError(f"{filename}: item #{idx} has invalid tier {item['tier']!r}")
        if item["type"] not in ALLOWED_TYPES:
            raise ValueError(f"{filename}: item #{idx} has invalid type {item['type']!r}")
        url = item["url"]
        if not isinstance(url, str) or not (url.startswith("https://") or url.startswith("http://")):
            raise ValueError(f"{filename}: item #{idx} has invalid url {url!r}")
        for list_field in ("topics", "soc"):
            if not isinstance(item[list_field], list) or not item[list_field]:
                raise ValueError(f"{filename}: item #{idx} '{list_field}' must be a non-empty list")


def validate_empirical_skills(doc: dict[str, Any], filename: str) -> None:
    if not isinstance(doc.get("section"), str) or not doc["section"].strip():
        raise ValueError(f"{filename}: missing non-empty 'section'")
    if not isinstance(doc.get("description"), str):
        raise ValueError(f"{filename}: missing 'description'")
    items = doc.get("items")
    if not isinstance(items, list):
        raise ValueError(f"{filename}: 'items' must be a list")

    seen_ids: set[str] = set()
    for idx, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"{filename}: item #{idx} must be a mapping")
        for field in REQUIRED_SKILL_FIELDS:
            if field not in item:
                raise ValueError(f"{filename}: item #{idx} missing required field '{field}'")
        skill_id = str(item["id"]).strip()
        if not skill_id:
            raise ValueError(f"{filename}: item #{idx} has empty 'id'")
        if skill_id in seen_ids:
            raise ValueError(f"{filename}: duplicate empirical skill id {skill_id!r}")
        seen_ids.add(skill_id)
        if item["kind"] not in ALLOWED_SKILL_KINDS:
            raise ValueError(f"{filename}: item #{idx} has invalid kind {item['kind']!r}")
        if item["tier"] not in ALLOWED_TIERS:
            raise ValueError(f"{filename}: item #{idx} has invalid tier {item['tier']!r}")
        if item["evidence_grade"] not in ALLOWED_EVIDENCE_GRADES:
            raise ValueError(f"{filename}: item #{idx} has invalid evidence_grade {item['evidence_grade']!r}")
        if item["reverify_on_upgrade"] not in ALLOWED_REVERIFY:
            raise ValueError(f"{filename}: item #{idx} has invalid reverify_on_upgrade {item['reverify_on_upgrade']!r}")
        for list_field in ("soc", "op_class", "cann_tested"):
            if not isinstance(item[list_field], list) or not item[list_field]:
                raise ValueError(f"{filename}: item #{idx} '{list_field}' must be a non-empty list")
        for str_field in ("title", "cann", "verified_at", "condition", "strategy", "evidence", "source", "added_at"):
            if not isinstance(item[str_field], str) or not item[str_field].strip():
                raise ValueError(f"{filename}: item #{idx} '{str_field}' must be a non-empty string")


def validate_verified_redlines(doc: dict[str, Any], filename: str) -> None:
    if not isinstance(doc.get("section"), str) or not doc["section"].strip():
        raise ValueError(f"{filename}: missing non-empty 'section'")
    items = doc.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError(f"{filename}: 'items' must be a non-empty list")
    seen_ids: set[str] = set()
    for idx, item in enumerate(items, start=1):
        for field in REQUIRED_REDLINE_FIELDS:
            if field not in item:
                raise ValueError(f"{filename}: item #{idx} missing required field '{field}'")
        rid = str(item["id"]).strip()
        if not rid or rid in seen_ids:
            raise ValueError(f"{filename}: invalid or duplicate redline id {rid!r}")
        seen_ids.add(rid)
        if item["redline_class"] not in ALLOWED_REDLINE_CLASSES:
            raise ValueError(f"{filename}: item #{idx} has invalid redline_class {item['redline_class']!r}")
        if item["permanence"] not in ALLOWED_PERMANENCE:
            raise ValueError(f"{filename}: item #{idx} has invalid permanence {item['permanence']!r}")
        if item["permanence"] == "version_bug":
            cann_val = str(item["cann"]).strip().lower()
            if "+" in cann_val or cann_val == "generic":
                raise ValueError(f"{filename}: version_bug {rid} must pin an exact CANN version, got {item['cann']!r}")
        if not isinstance(item["soc"], list) or not item["soc"]:
            raise ValueError(f"{filename}: item #{idx} 'soc' must be a non-empty list")


def validate_hardware_baselines(doc: dict[str, Any], filename: str) -> None:
    if not isinstance(doc.get("section"), str) or not doc["section"].strip():
        raise ValueError(f"{filename}: missing non-empty 'section'")
    items = doc.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError(f"{filename}: 'items' must be a non-empty list")
    seen_skus: set[str] = set()
    for idx, item in enumerate(items, start=1):
        for field in REQUIRED_HARDWARE_FIELDS:
            if field not in item:
                raise ValueError(f"{filename}: item #{idx} missing required field '{field}'")
        sku = str(item["sku"]).strip()
        if not sku or sku in seen_skus:
            raise ValueError(f"{filename}: invalid or duplicate sku {sku!r}")
        seen_skus.add(sku)
        if not isinstance(item["soc"], list) or not item["soc"]:
            raise ValueError(f"{filename}: item #{idx} 'soc' must be a non-empty list")


def validate_tuning_traces(doc: dict[str, Any], filename: str) -> None:
    if not isinstance(doc.get("section"), str) or not doc["section"].strip():
        raise ValueError(f"{filename}: missing non-empty 'section'")
    items = doc.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError(f"{filename}: 'items' must be a non-empty list")
    seen_ids: set[str] = set()
    for idx, item in enumerate(items, start=1):
        for field in REQUIRED_TRACE_FIELDS:
            if field not in item:
                raise ValueError(f"{filename}: item #{idx} missing required field '{field}'")
        tid = str(item["id"]).strip()
        if not tid or tid in seen_ids:
            raise ValueError(f"{filename}: invalid or duplicate trace id {tid!r}")
        seen_ids.add(tid)
        for list_field in ("soc", "steps"):
            if not isinstance(item[list_field], list) or not item[list_field]:
                raise ValueError(f"{filename}: item #{idx} '{list_field}' must be a non-empty list")


def _render_skill_table(items: list[dict[str, Any]]) -> list[str]:
    rows = [
        "| ID | 证据 / 权重 | 硬件 / CANN / 复核 | 适用条件 `c` | 策略/禁忌 `s` | 实测正反例证据 `e` |",
        "| :--- | :---: | :--- | :--- | :--- | :--- |",
    ]
    for it in sorted(items, key=lambda x: (GRADE_ORDER[x["evidence_grade"]], TIER_ORDER[x["tier"]], x["id"])):
        badge = f"`{it['evidence_grade']}` / {'**S**' if it['tier'] == 'S' else 'A'}"
        env = ", ".join(f"`{s}`" for s in it["soc"]) + f"<br>CANN `{it['cann']}` · `{it['verified_at']}`"
        rows.append(
            f"| `{it['id']}` | {badge} | {env} | {_esc_md(it['condition'])} | "
            f"**{_esc_md(it['title'])}**：{_esc_md(it['strategy'])} | {_esc_md(it['evidence'])} |"
        )
    return rows


def _render_redline_table(items: list[dict[str, Any]]) -> list[str]:
    rows = [
        "| ID | 类别 / 性质 | 硬件 / CANN | 禁止动作 | 安全替代方案 | 证据与检测 |",
        "| :--- | :---: | :--- | :--- | :--- | :--- |",
    ]
    for it in sorted(items, key=lambda x: (REDLINE_CLASS_ORDER[x["redline_class"]], x["id"])):
        env = ", ".join(f"`{s}`" for s in it["soc"]) + f"<br>CANN `{it['cann']}` · `{it['verified_at']}`"
        perm = "`version_bug`" if it["permanence"] == "version_bug" else "`hw_isa_law`"
        rows.append(
            f"| `{it['id']}` | `{it['redline_class']}`<br>{perm} | {env} | "
            f"**{_esc_md(it['title'])}**：{_esc_md(it['prohibited_action'])} | "
            f"{_esc_md(it['safe_alternative'])} | {_esc_md(it['evidence'])}<br>检测：`{_esc_md(it['detection_cmd'])}` |"
        )
    return rows


def _render_hardware_table(items: list[dict[str, Any]]) -> list[str]:
    rows = [
        "| SKU | AIC / AIV | UB(物理/安全) / L1 | L1 I-Cache | HBM 参考 BW | Cube / Vec 峰值 | 空核底噪 | 复核 |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for it in items:
        rows.append(
            f"| `{it['sku']}` | {it['aic_cores']} / {it['aiv_cores']} | "
            f"{it['ub_kb_physical']}/{it['ub_kb_safe']} KiB / {it['l1_kb']} KiB | "
            f"{_esc_md(it['icache_kb'])} | {_esc_md(it['hbm_bw_gbs_ref'])} | "
            f"{_esc_md(it['cube_fp16_tflops_ref'])} / {_esc_md(it['vec_fp16_tflops_ref'])} | "
            f"{_esc_md(it['launch_empty_us_ref'])} | `{it['verified_at']}` |"
        )
    return rows


def _render_traces(items: list[dict[str, Any]]) -> list[str]:
    rows: list[str] = []
    for it in items:
        soc = ", ".join(f"`{s}`" for s in it["soc"])
        rows.extend([
            f"### `{it['id']}` — {it['title']}",
            f"- **环境与算子**：{soc} ｜ CANN `{it['cann']}` ｜ `{it['operator']}` ｜ 复核 `{it['verified_at']}`",
            f"- **最终结果**：{it['final_result']}",
            "- **演进步骤**：",
        ])
        for step in it["steps"]:
            rows.append(f"  - {step}")
        rows.extend([
            f"- **核心经验**：{it['key_lesson']}（来源：`{it['source']}`）",
            "",
        ])
    return rows


def _esc_md(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ").strip()


def render_readme(
    sections: list[tuple[str, dict[str, Any]]],
    skills_doc: dict[str, Any] | None = None,
    hw_doc: dict[str, Any] | None = None,
    traces_doc: dict[str, Any] | None = None,
    redlines_doc: dict[str, Any] | None = None,
) -> str:
    all_items = [item for _, doc in sections for item in doc["items"]]
    total_items = len(all_items)
    tier_s = sum(1 for item in all_items if item["tier"] == "S")
    tier_a = sum(1 for item in all_items if item["tier"] == "A")

    lines: list[str] = [
        "# Ascend Operator Hub（V4：昇腾 AI 算子调优参考知识库）",
        "",
        "> **纯参考知识库 + 离线微架构与模式手册 + 硬件代际硬隔离**：本仓专为 AI Agent 与算子工程师**查阅参考**而构建，不预设全流程自动调优闭环或防作弊治理指令，也不存放大体积 PDF / PPT 二进制文件。",
        "",
        f"当前共收录 **{total_items}** 条已核验外部链接（**Tier S 核心首选：{tier_s}** ｜ **Tier A 重要参考：{tier_a}**），"
        f"**{len(skills_doc['items']) if skills_doc else 0}** 条实战实证 **Kernel Skill 三元组 `σ=(c,s,e)`**（"
        f"`VERIFIED`={sum(1 for x in (skills_doc['items'] if skills_doc else []) if x['kind']=='verified')} ｜ "
        f"`ANTI_PATTERN`={sum(1 for x in (skills_doc['items'] if skills_doc else []) if x['kind']=='anti_pattern')}），"
        f"**{len(redlines_doc['items']) if redlines_doc else 0}** 条**已证实绝对红线**（零性能建议混入），"
        f"并配套 **{len(KNOWLEDGE_DOCS)}** 篇本地离线技术参考与 Meta-Skill 文档。新增/剔除准则与硬件隔离规范见 [CONTRIBUTING.md](CONTRIBUTING.md)。",
        "",
        "## 本地离线参考知识与检索入口",
        "",
        "- **Agent 检索引导**：[`AGENTS.md`](AGENTS.md)（参考库定位、检索命令与硬件标签说明）",
        "- **离线微架构与算子模式手册（`knowledge/`）**：",
    ]

    for kfile, kdesc in KNOWLEDGE_DOCS:
        lines.append(f"  - [`knowledge/{kfile}`](knowledge/{kfile}) — {kdesc}")

    lines.extend([
        "- **确定性检索 CLI（零第三方依赖）**：",
        "  - 查外部索引：`python scripts/query_hub.py --soc Atlas-A2 --topic mla --include-ref`",
        "  - 查本地离线手册：`python scripts/query_hub.py --scope knowledge --keyword \"skip-scale\"`",
        "  - 联合检索（JSON）：`python scripts/query_hub.py --scope all --soc Atlas-A5 --keyword \"DeepEP\" --json`",
        "  - **改码前必查绝对红线**：`python scripts/query_hub.py --redlines --soc Atlas-A2 --cann 9.1.0 --json`",
        "  - 查性能反模式实例：`python scripts/query_hub.py --skills --kind anti_pattern --json`",
        "  - 查实战正向实证：`python scripts/query_hub.py --skills --keyword \"32 KiB\" --json`",
        "  - 查 L1 硬实证 / 硬件基线 / 演进轨迹：`python scripts/query_hub.py --skills --grade L1 --json` ｜ `--hardware --soc 910B4` ｜ `--traces --soc Atlas-A5`",
        "  - 防过时与完整性门禁：`python scripts/check_freshness.py --offline`（线上加 `--json` 同步检测 HTTP 与 GitHub 活跃度）",
        "",
        "## 收录原则与硬件隔离标签规范",
        "",
        "- **只留高权威算子知识**：聚焦 Attention / MLA / DSA / NSA、GEMM / Grouped GEMM、MoE 通算重叠（`MC2` / `DeepEP-Ascend`）、FP8 / HiF8 / FP4 / W4A16 低比特量化、CANN 开源底座与 DSL（`catlass` / `ops-*` / `hcomm` / `pto-isa` / `pypto` / `AscendNPU-IR` / `triton-ascend` / `tilelang-ascend` / `DeepGEMM-Ascend` / `FlashMLA` / `vllm-ascend` / `sgl-kernel-npu`），以及 `msprof` / `msopprof` / `msSanitizer` / `msProbe` 工具链。",
        "- **严格剥离流程噪音**：不收录全流程 Agent 工作流 Skill、LLM-for-Kernel / RL 自动写核论文、评测基准元论文、个人二手打包案例仓与已被替代的早期基线（如 FA3）。",
        "- **硬件代际与跨平台硬隔离标签（`soc`）**：",
        "  - 昇腾硬件：`910B` / `Atlas-A2`、`910C` / `Atlas-A3`、`Ascend-950` / `Atlas-A5`（`DeepGEMM-Ascend`、`DeepEP-Ascend`、`FlashMLA` main 分支仅面向 `Ascend-950` / CANN 9.2+–9.3+，不可直接套用至 `910B` / `Atlas-A2` / `Atlas-A3`）",
        "  - 非昇腾算法参照：`nvidia-gpu` + `methodology-ref`（仅作算法/架构参照，不可直接编译于昇腾）",
        "  - 通用标签：`cross-platform`（跨硬件理论/标准）、`generic`（与具体 SoC 无关的通用工具）",
        "- **人机共读 + 防失效**：`data/*.yaml` 为外部索引唯一数据源（`README.md` 由 `scripts/build_readme.py` 自动生成并校验重复 URL），易失效外链请补充 `archive_url` 快照。",
        "",
        "## 目录导航",
        "",
    ])

    nav_idx = 1
    if redlines_doc:
        rl_items = redlines_doc["items"]
        vbug = sum(1 for x in rl_items if x["permanence"] == "version_bug")
        hlaw = sum(1 for x in rl_items if x["permanence"] == "hw_isa_law")
        lines.append(f"{nav_idx}. **{redlines_doc['section']}**（`{len(rl_items)}` 条：`hw_isa_law`=`{hlaw}` / `version_bug`=`{vbug}`）— 数据源：[`data/{VERIFIED_REDLINES_FILE}`](data/{VERIFIED_REDLINES_FILE})")
        nav_idx += 1
    if skills_doc:
        s_items = skills_doc["items"]
        s_anti = sum(1 for x in s_items if x["kind"] == "anti_pattern")
        s_ver = sum(1 for x in s_items if x["kind"] == "verified")
        lines.append(f"{nav_idx}. **{skills_doc['section']}**（`{len(s_items)}` 条：`VERIFIED`=`{s_ver}` / `ANTI_PATTERN`=`{s_anti}`）— 数据源：[`data/{EMPIRICAL_SKILLS_FILE}`](data/{EMPIRICAL_SKILLS_FILE})")
        nav_idx += 1

    for fname, doc in sections:
        items = doc["items"]
        sc = sum(1 for x in items if x["tier"] == "S")
        ac = sum(1 for x in items if x["tier"] == "A")
        lines.append(f"{nav_idx}. **{doc['section']}**（`{len(items)}` 条：S=`{sc}` / A=`{ac}`）— 数据源：[`data/{fname}`](data/{fname})")
        nav_idx += 1

    if redlines_doc:
        lines.extend([
            "",
            "---",
            "",
            f"## {redlines_doc['section']}",
            "",
            f"> {redlines_doc['description']}（数据源：[`data/{VERIFIED_REDLINES_FILE}`](data/{VERIFIED_REDLINES_FILE})）",
            "",
        ])
        lines.extend(_render_redline_table(redlines_doc["items"]))
        lines.append("")

    if hw_doc:
        lines.extend([
            "",
            "---",
            "",
            f"## {hw_doc['section']}",
            "",
            f"> {hw_doc['description']}（数据源：[`data/{HARDWARE_BASELINES_FILE}`](data/{HARDWARE_BASELINES_FILE})）",
            "",
        ])
        lines.extend(_render_hardware_table(hw_doc["items"]))
        lines.append("")

    if traces_doc:
        lines.extend([
            "---",
            "",
            f"## {traces_doc['section']}",
            "",
            f"> {traces_doc['description']}（数据源：[`data/{TUNING_TRACES_FILE}`](data/{TUNING_TRACES_FILE})）",
            "",
        ])
        lines.extend(_render_traces(traces_doc["items"]))

    if skills_doc:
        s_items = skills_doc["items"]
        anti_items = [x for x in s_items if x["kind"] == "anti_pattern"]
        verified_items = [x for x in s_items if x["kind"] == "verified"]
        lines.extend([
            "",
            "---",
            "",
            f"## {skills_doc['section']}",
            "",
            f"> {skills_doc['description']}（数据源：[`data/{EMPIRICAL_SKILLS_FILE}`](data/{EMPIRICAL_SKILLS_FILE}) ｜ 元规则：[`knowledge/meta_skills.md`](knowledge/meta_skills.md)）",
            "",
            "### 性能反模式实例（`ANTI_PATTERN` — 特定工况变慢/测不准，非绝对红线）",
            "",
        ])
        lines.extend(_render_skill_table(anti_items))
        lines.extend([
            "",
            "### 正向实证经验（`VERIFIED` — 附带量化收益与机理）",
            "",
        ])
        lines.extend(_render_skill_table(verified_items))
        lines.append("")

    for fname, doc in sections:
        lines.extend([
            "",
            "---",
            "",
            f"## {doc['section']}",
            "",
            f"> {doc['description']}（数据源：[`data/{fname}`](data/{fname})）",
            "",
        ])
        items = sorted(doc["items"], key=lambda x: TIER_ORDER[x["tier"]])
        if not items:
            lines.extend([
                f"暂无条目。可直接编辑 [`data/{fname}`](data/{fname}) 并按文件内模板添加高价值 PPT / 视频 / 博客网址。",
                "",
            ])
            continue

        lines.extend([
            "| 权重 | 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |",
            "| :---: | :--- | :---: | :--- | :--- | :--- |",
        ])
        for item in items:
            tier_cell = "**S**" if item["tier"] == "S" else "A"
            title = _esc_md(item["title"])
            url = item["url"]
            archive = item.get("archive_url") or ""
            link_cell = f"[{title}]({url})"
            if archive:
                link_cell += f"（[快照]({archive})）"
            item_type = f"`{item['type']}`"
            soc = ", ".join(f"`{s}`" for s in item["soc"])
            topics = ", ".join(f"`{t}`" for t in item["topics"])
            tldr = _esc_md(item["tldr"])
            if item.get("cann"):
                tldr = f"[CANN {item['cann']}] {tldr}"
            lines.append(f"| {tier_cell} | {link_cell} | {item_type} | {soc} | {topics} | {tldr} |")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def build_from_dir(repo_root: Path) -> str:
    for kfile, _ in KNOWLEDGE_DOCS:
        kpath = repo_root / "knowledge" / kfile
        if not kpath.is_file():
            raise ValueError(f"Missing local knowledge document: knowledge/{kfile}")

    sections: list[tuple[str, dict[str, Any]]] = []
    seen_urls: dict[str, str] = {}
    for fname in DATA_ORDER:
        path = repo_root / "data" / fname
        content = path.read_text(encoding="utf-8")
        doc = load_yaml_text(content, fname)
        validate_doc(doc, fname)
        for idx, item in enumerate(doc["items"], start=1):
            norm_url = item["url"].rstrip("/")
            if norm_url in seen_urls:
                raise ValueError(f"{fname}: item #{idx} duplicates url {item['url']!r} already in {seen_urls[norm_url]}")
            seen_urls[norm_url] = f"{fname}:#{idx}"
        sections.append((fname, doc))
    skills_path = repo_root / "data" / EMPIRICAL_SKILLS_FILE
    skills_doc: dict[str, Any] | None = None
    if skills_path.exists():
        skills_doc = load_yaml_text(skills_path.read_text(encoding="utf-8"), EMPIRICAL_SKILLS_FILE)
        validate_empirical_skills(skills_doc, EMPIRICAL_SKILLS_FILE)
    hw_path = repo_root / "data" / HARDWARE_BASELINES_FILE
    hw_doc: dict[str, Any] | None = None
    if hw_path.exists():
        hw_doc = load_yaml_text(hw_path.read_text(encoding="utf-8"), HARDWARE_BASELINES_FILE)
        validate_hardware_baselines(hw_doc, HARDWARE_BASELINES_FILE)

    tr_path = repo_root / "data" / TUNING_TRACES_FILE
    tr_doc: dict[str, Any] | None = None
    if tr_path.exists():
        tr_doc = load_yaml_text(tr_path.read_text(encoding="utf-8"), TUNING_TRACES_FILE)
        validate_tuning_traces(tr_doc, TUNING_TRACES_FILE)

    rl_path = repo_root / "data" / VERIFIED_REDLINES_FILE
    redlines_doc: dict[str, Any] | None = None
    if rl_path.exists():
        redlines_doc = load_yaml_text(rl_path.read_text(encoding="utf-8"), VERIFIED_REDLINES_FILE)
        validate_verified_redlines(redlines_doc, VERIFIED_REDLINES_FILE)

    return render_readme(sections, skills_doc, hw_doc, tr_doc, redlines_doc)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build README.md from data/*.yaml")
    parser.add_argument("--check", action="store_true", help="Verify README.md matches generated output without writing.")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    generated = build_from_dir(repo_root)
    readme_path = repo_root / "README.md"

    if args.check:
        current = readme_path.read_text(encoding="utf-8") if readme_path.exists() else ""
        if current != generated:
            print("ERROR: README.md is out of date. Run `python scripts/build_readme.py`.", file=sys.stderr)
            return 1
        print("OK: README.md is up to date, knowledge docs exist, and all data/*.yaml schemas are valid.")
        return 0

    readme_path.write_text(generated, encoding="utf-8")
    print(f"Updated {readme_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
