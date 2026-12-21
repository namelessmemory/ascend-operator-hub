# AGENTS.md — Ascend Operator Hub (V3)

This repository is an **Agent-Native Ascend NPU AI Operator Knowledge Hub**.

## Quick Bootstrap for AI Agents

1. **Read [`SKILL.md`](SKILL.md) first** for mandatory hardware-isolation rules, stack selection, empirical-first tuning loop, and anti-reward-hacking discipline.
2. **Consult offline microarchitecture & debugging playbooks** in [`knowledge/`](knowledge/):
   - [`knowledge/hardware_specs.md`](knowledge/hardware_specs.md) — AIC/AIV memory hierarchy & Atlas A2 / A3 / A5 isolation matrix.
   - [`knowledge/msopprof_diagnosis.md`](knowledge/msopprof_diagnosis.md) — `msprobe` / `mssanitizer` / `msopprof` / `msprof-analyze` closed-loop diagnosis.
   - [`knowledge/ascendc_pitfalls.md`](knowledge/ascendc_pitfalls.md) — 32B alignment, UB double buffering, ND/NZ layout, sync deadlocks, FP32 accumulation.
3. **Query the curated index deterministically** via `scripts/query_hub.py` instead of scanning raw YAML blindly:
   - `python scripts/query_hub.py --soc <SoC> --topic <tag> --tier <S|A> --json`
   - `--soc` automatically expands Ascend generation aliases (`Atlas-A2 ↔ 910B`, `Atlas-A3 ↔ 910C`, `Atlas-A5 ↔ Ascend-950`) and includes `generic` tools (while strictly isolating other Ascend generations and `nvidia-gpu`); pass `--strict-soc` for exact single-tag matching. `--topic` uses substring matching when length `>= 4` (e.g. `--topic quant` matches `quantization`).
   - Valid hardware/scope tags: `910B`, `Atlas-A2`, `Atlas-A3`, `Ascend-950`, `Atlas-A5`, `nvidia-gpu`, `methodology-only`, `methodology-ref`, `cross-platform`, `generic`.
4. **Never confuse reference-only repos with Ascend-runnable code**:
   - Entries tagged `nvidia-gpu` + `methodology-ref` / `methodology-only` are strictly algorithmic or workflow references.
   - Entries tagged `Ascend-950` / `Atlas-A5` (e.g., `DeepGEMM-Ascend`) must NOT be ported blindly to `910B` / `Atlas-A2` / `Atlas-A3`.

## Repository Maintenance Commands

- Edit only `data/*.yaml` as the single source of truth (keep single-line double-quoted strings and inline bracket lists for zero-dependency stdlib YAML parsing).
- Regenerate `README.md`: `python scripts/build_readme.py`
- Validate schema, duplicate URLs, and README sync: `python scripts/build_readme.py --check`
- Smoke-test query CLI: `python scripts/query_hub.py --tier S --json`

## Hard Repo Rule

- Do **NOT** commit large binary PDFs/PPTs. Store curated URLs (with `archive_url` snapshots when available) and concise local markdown guides only.
- Do **NOT** modify `.github/workflows/` unless the GitHub token has the `workflow` scope; keep templates in `templates/workflows/`.
