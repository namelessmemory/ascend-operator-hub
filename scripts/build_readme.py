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
    "skills.yaml",
    "papers.yaml",
    "ppts_and_talks.yaml",
]

REQUIRED_FIELDS = ("title", "url", "tier", "type", "topics", "soc", "tldr", "added_at")
ALLOWED_TIERS = {"S", "A"}
ALLOWED_TYPES = {"doc", "tool", "repo", "skill", "paper", "ppt", "video", "blog"}
TIER_ORDER = {"S": 0, "A": 1}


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


def _esc_md(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ").strip()


def render_readme(sections: list[tuple[str, dict[str, Any]]]) -> str:
    all_items = [item for _, doc in sections for item in doc["items"]]
    total_items = len(all_items)
    tier_s = sum(1 for item in all_items if item["tier"] == "S")
    tier_a = sum(1 for item in all_items if item["tier"] == "A")

    lines: list[str] = [
        "# Ascend Operator Hub（V3：Agent-Native 昇腾 AI 算子开发全能知识库）",
        "",
        "> **Agent-Native + 高信噪比 + 硬件代际硬隔离**：不存放大体积 PDF / PPT 二进制文件，结合离线本地知识层（`SKILL.md` / `knowledge/` / `scripts/query_hub.py`）与结构化前沿链接库（`data/*.yaml`），支撑 AI Agent 与工程师完成从算子设计、编码、排障到 Profiling 调优的完整闭环。",
        "",
        f"当前共收录 **{total_items}** 条已核验链接（**Tier S 必读核心：{tier_s}** ｜ **Tier A 重要参考：{tier_a}**），覆盖 **{len(sections)}** 个专题。新增/剔除准则与硬件隔离规范见 [CONTRIBUTING.md](CONTRIBUTING.md)。",
        "",
        "## Agent 快速入口（本地离线知识 + 检索 CLI）",
        "",
        "- **Agent 技能总入口**：[`SKILL.md`](SKILL.md)（三条铁律、技术栈决策树、防 Reward Hacking 检查表）",
        "- **仓库引导文件**：[`AGENTS.md`](AGENTS.md)（Agent 启动与维护命令速查）",
        "- **本地离线微架构与排障手册**：",
        "  - [`knowledge/hardware_specs.md`](knowledge/hardware_specs.md) — AIC/AIV 分离架构、910B 片上存储预算与 A2 / A3 / A5 代际硬隔离矩阵",
        "  - [`knowledge/msopprof_diagnosis.md`](knowledge/msopprof_diagnosis.md) — `msprobe` / `mssanitizer` / `msopprof` / `msprof-analyze` 瓶颈归因诊断矩阵",
        "  - [`knowledge/ascendc_pitfalls.md`](knowledge/ascendc_pitfalls.md) — 32B 对齐、双缓冲 UB 减半、ND/NZ 布局、同步死锁与 FP32 累加防坑清单",
        "- **确定性检索 CLI（零第三方依赖）**：`python scripts/query_hub.py --soc Atlas-A2 --topic mla --tier S --json`",
        "",
        "## 收录铁律与硬件隔离标签规范",
        "",
        "- **只留高权重**：优先覆盖 Attention / MLA / NSA、GEMM / Grouped GEMM、MoE 通算重叠（MC2 / DeepEP）、FP8 / FP4 / W4A16 低比特量化、CATLASS / PTO-ISA / AscendNPU-IR / Triton-Ascend / TileLang / SGLang-NPU / FlagGems、`msprof` / `msopprof` / `msSanitizer` / `msProbe`，以及高权威 LLM-for-Kernel 方法论与官方 Agent Skill。",
        "- **硬件代际与跨平台硬隔离标签（`soc`）**：",
        "  - 昇腾硬件：`910B`、`Atlas-A2`、`Atlas-A3`、`Ascend-950`、`Atlas-A5`（严禁将 `Atlas-A5` / `CANN 9.3+` 专属特性照搬至 `910B` / `Atlas-A2`）",
        "  - 非昇腾参照：`nvidia-gpu` + `methodology-ref`（仅算法/架构参照）或 `methodology-only`（仅代理工作流方法论参照）",
        "  - 通用标签：`cross-platform`（跨硬件理论/标准）、`generic`（与具体 SoC 无关的通用工具）",
        "- **坚决做减法**：拒绝传统 HPC 科学计算、底层 Profiler 二次开发接口、已废弃/停更镜像与高度重复早期基准；每条资源必须标明 `tier: S | A`。",
        "- **人机共读 + 防失效**：`data/*.yaml` 为唯一数据源（`README.md` 由 `scripts/build_readme.py` 自动生成并校验重复 URL），易失效外链请补充 `archive_url` 快照。",
        "",
        "## 目录导航",
        "",
    ]

    for idx, (fname, doc) in enumerate(sections, start=1):
        items = doc["items"]
        sc = sum(1 for x in items if x["tier"] == "S")
        ac = sum(1 for x in items if x["tier"] == "A")
        lines.append(f"{idx}. **{doc['section']}**（`{len(items)}` 条：S=`{sc}` / A=`{ac}`）— 数据源：[`data/{fname}`](data/{fname})")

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
    return render_readme(sections)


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
        print("OK: README.md is up to date and all data/*.yaml schemas are valid.")
        return 0

    readme_path.write_text(generated, encoding="utf-8")
    print(f"Updated {readme_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
