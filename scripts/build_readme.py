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
    "skills.yaml",
    "papers.yaml",
    "dsl_and_cases.yaml",
    "ppts_and_talks.yaml",
]

REQUIRED_FIELDS = ("title", "url", "type", "topics", "soc", "tldr", "added_at")
ALLOWED_TYPES = {"doc", "tool", "repo", "skill", "paper", "ppt", "video", "blog"}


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
    total_items = sum(len(doc["items"]) for _, doc in sections)
    lines: list[str] = [
        "# Ascend Operator Hub（昇腾算子知识库）",
        "",
        "> **以结构化网址为核心的昇腾（Ascend NPU）算子知识与调优资源导航**：不直接存放大体积 PDF / PPT 二进制文件，所有文档、论文、PPT 与 Agent Skill 均以轻量化 YAML 索引维护，支持人机共读与自动化死链巡检。",
        "",
        f"当前已收录 **{total_items}** 条已核验链接（覆盖 **{len(sections)}** 个专题分类）。新增或补充链接（包括大会 PPT、视频、博客）请查看 [CONTRIBUTING.md](CONTRIBUTING.md)。",
        "",
        "## 目录导航",
        "",
    ]

    for idx, (fname, doc) in enumerate(sections, start=1):
        count = len(doc["items"])
        lines.append(f"{idx}. **{doc['section']}**（`{count}` 条）— 数据源：[`data/{fname}`](data/{fname})")

    lines.extend([
        "",
        "---",
        "",
        "## 资源结构约定",
        "",
        "- **唯一数据源**：`data/*.yaml`（`README.md` 由 `python scripts/build_readme.py` 自动生成，请勿手工修改本文件表格）。",
        "- **防失效机制**：建议为易失效的 PPT / 博客补充 `archive_url`（如 Wayback Machine 快照）；`templates/workflows/` 下已预置每周自动死链检查与 README 同步校验模板。",
        "- **AI Agent 友好**：每条记录均标注 `type`、`topics`、`soc` 与 `tldr`，Agent 可先读取轻量 YAML 定位所需资料再按需访问外链。",
        "",
    ])

    for fname, doc in sections:
        lines.extend([
            "---",
            "",
            f"## {doc['section']}",
            "",
            f"> {doc['description']}（数据源：[`data/{fname}`](data/{fname})）",
            "",
        ])
        items = doc["items"]
        if not items:
            lines.extend([
                f"暂无条目。可直接编辑 [`data/{fname}`](data/{fname}) 并按文件内模板添加 PPT / 分享视频 / 博客网址。",
                "",
            ])
            continue

        lines.extend([
            "| 资源名称 | 类型 | 适用硬件 | 标签 | 核心摘要（TL;DR） |",
            "| :--- | :---: | :--- | :--- | :--- |",
        ])
        for item in items:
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
            lines.append(f"| {link_cell} | {item_type} | {soc} | {topics} | {tldr} |")
        lines.append("")

    return "\n".join(lines)


def build_from_dir(repo_root: Path) -> str:
    sections: list[tuple[str, dict[str, Any]]] = []
    for fname in DATA_ORDER:
        path = repo_root / "data" / fname
        content = path.read_text(encoding="utf-8")
        doc = load_yaml_text(content, fname)
        validate_doc(doc, fname)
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
