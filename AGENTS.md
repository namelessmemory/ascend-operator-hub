# AGENTS.md — Ascend Operator Hub (V4)

This repository is a **reference-only Ascend NPU AI operator knowledge hub**. It provides offline microarchitecture/pattern manuals and a curated, hardware-isolated external index. It is **not** an opinionated full-loop autonomous tuning framework.

## Local Offline References (`knowledge/`)

Consult these concise manuals when looking up hardware constraints, optimization patterns, or profiling metrics:

- [`knowledge/hardware_specs.md`](knowledge/hardware_specs.md) — AIC/AIV 1:2 decoupled architecture, 910B/A2 on-chip SRAM budgets, Ascend 950 / A5 deltas, and generation isolation matrix.
- [`knowledge/msopprof_diagnosis.md`](knowledge/msopprof_diagnosis.md) — Profiling/debugging tools (`msprobe`, `mssanitizer`, `msprof op`, `msprof-analyze`), pipeline units, symptom-to-action matrix, and Roofline metrics.
- [`knowledge/ascendc_pitfalls.md`](knowledge/ascendc_pitfalls.md) — 32B/512B alignment, UB double-buffering traps, ND/NZ layout, `TQue`/flag sync deadlocks, FP32 accumulation, and CUDA-to-Ascend porting traps.
- [`knowledge/gemm_and_layout.md`](knowledge/gemm_and_layout.md) — Cube pipeline tiling, `FRACTAL_NZ` layout, FixPipe epilogue fusion, L2 grid swizzling, and Grouped/MoE GEMM patterns.
- [`knowledge/attention_mla_fusion.md`](knowledge/attention_mla_fusion.md) — Asymmetric AIC/AIV overlap, Online Softmax & skip-scale on UB, 1C2V vs 1C1V trade-offs, MLA/DSA sparse attention, and end-to-end fusion.
- [`knowledge/moe_comm_and_quant.md`](knowledge/moe_comm_and_quant.md) — MoE EP comm-compute overlap (`MC2` on A2/A3 vs `HCOMM`/`UBMEM`/`URMA` on A5) and low-bit quantization (`W4A16`, `FP8`, `HiF8`, `MXFP8`, `MXFP4`).
- [`knowledge/meta_skills.md`](knowledge/meta_skills.md) — Empirical tuning discipline (`MS-01`~`MS-07`): `.o < 32 KiB` gate, 2-round no-gain architecture leap, every-3-versions subtraction ablation, version-pinned taboo promotion.
- [`data/verified_redlines.yaml`](data/verified_redlines.yaml) — **Verified Absolute Redlines** (`RL-*`, `hw_isa_law` & exact-pinned `version_bug`; ZERO performance heuristics mixed in).
- [`data/empirical_skills.yaml`](data/empirical_skills.yaml) — Quantified Kernel Skill triples `σ = (c, s, e)` (`TABOO` redlines & `VERIFIED` positive rules with SoC/CANN version bounds).
- [`data/hardware_baselines.yaml`](data/hardware_baselines.yaml) — Machine-readable SKU ceiling baselines (`910B1/B2/B3/B4`, `910C`, `Ascend 950`: cores, SRAM, I-Cache, BW, launch floor).
- [`data/tuning_traces.yaml`](data/tuning_traces.yaml) — Real multi-step ablation traces (`TRACE-FIELD-ICACHE-001`, `TRACE-A5-FLASHMLA-001`).
- Anti-staleness gate: `python scripts/check_freshness.py --offline` (add `--json` online for HTTP + GitHub repo activity).

## Deterministic Query CLI (`scripts/query_hub.py`)

Use `scripts/query_hub.py` instead of scanning raw files blindly:

- Query external index (`data/*.yaml`, default `--scope links`):
  - `python scripts/query_hub.py --soc Atlas-A2 --topic mla`
  - `python scripts/query_hub.py --soc Atlas-A2 --topic mla --include-ref`
  - `python scripts/query_hub.py --soc Atlas-A5 --tier S --json`
- Query local offline knowledge sections (`knowledge/*.md`):
  - `python scripts/query_hub.py --scope knowledge --keyword "bank conflict"`
- Query empirical Kernel Skill triples `σ = (c, s, e)` (`--skills` is shorthand for `--scope skills`):
  - `python scripts/query_hub.py --redlines --soc Atlas-A2 --cann 9.1.0 --json`
  - `python scripts/query_hub.py --skills --kind anti_pattern --json`
  - `python scripts/query_hub.py --skills --keyword "32 KiB" --json`
  - `python scripts/query_hub.py --skills --grade L1 --json`
  - `python scripts/query_hub.py --hardware --soc 910B4 --json`
  - `python scripts/query_hub.py --traces --soc Atlas-A5 --json`
- Query all three (`knowledge`, `skills`, `resources`) in one call:
  - `python scripts/query_hub.py --scope all --soc Atlas-A5 --keyword "DeepEP" --json`

Tag behavior:
- `--soc` expands Ascend generation aliases (`Atlas-A2 ↔ 910B`, `Atlas-A3 ↔ 910C`, `Atlas-A5 ↔ Ascend-950`) and includes `generic` tools while isolating other Ascend generations and `nvidia-gpu`.
- `--strict-soc` disables alias expansion and `generic` inclusion for exact single-tag matching.
- `--include-ref` (with an Ascend `--soc`) also includes `cross-platform` and `methodology-ref` algorithmic references.
- `--topic` uses substring matching when length `>= 4` (e.g., `--topic quant` matches `quantization`).
- Valid hardware/scope tags: `910B`, `Atlas-A2`, `Atlas-A3`, `Ascend-950`, `Atlas-A5`, `nvidia-gpu`, `methodology-ref`, `cross-platform`, `generic`.

## Hardware Isolation Reminder

- Entries tagged `Ascend-950` / `Atlas-A5` (e.g., `DeepGEMM-Ascend`, `DeepEP-Ascend`, `FlashMLA` main branch) target Da Vinci v3 / CANN 9.2+–9.3+ and must not be assumed compatible with `910B` / `Atlas-A2` / `Atlas-A3`.
- Entries tagged `nvidia-gpu` + `methodology-ref` are algorithmic/architectural references only, not runnable Ascend code.

## Repository Maintenance Commands

- Edit only `data/*.yaml` as the single source of truth for external links (keep single-line double-quoted JSON strings and inline bracket arrays for zero-dependency stdlib YAML parsing).
- Regenerate `README.md`: `python scripts/build_readme.py`
- Validate schema, duplicate URLs, local `knowledge/` files, and `README.md` sync: `python scripts/build_readme.py --check`
- Smoke-test query CLI: `python scripts/query_hub.py --tier S --json`

## Hard Repo Rules

- Do **NOT** commit large binary PDFs/PPTs. Store curated URLs (with `archive_url` snapshots when available) and concise local markdown references only.
- Do **NOT** modify `.github/workflows/` unless the GitHub token has the `workflow` scope; keep templates in `templates/workflows/`.
