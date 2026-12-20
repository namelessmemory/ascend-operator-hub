---
name: ascend-operator-hub
description: Agent-native knowledge hub and routing guide for Huawei Ascend NPU AI operator development, debugging, profiling, and optimization (Ascend C, CATLASS, PTO-ISA, Triton-Ascend, TileLang, msprof/msopprof/mssanitizer/msprobe) across Atlas A2 (910B), Atlas A3 (910C), and Atlas A5 (Ascend 950).
---

# Ascend Operator Hub — Agent Skill (`SKILL.md`)

Use this skill whenever designing, implementing, porting, debugging, profiling, or optimizing AI operators (GEMM, Grouped GEMM, Attention/MLA/NSA, MoE/MC2, RMSNorm/RoPE, FP8/FP4/W4A16 quantization) on Huawei Ascend NPUs.

## 1. Three Non-Negotiable Rules

1. **Hardware & CANN Generation Hard Isolation**
   - Always identify the exact target SoC and CANN version before writing or adapting code:
     - `910B` / `Atlas-A2` (Da Vinci v2)
     - `910C` / `Atlas-A3` (dual-die Da Vinci v2 / CloudMatrix384 SuperPoD)
     - `Ascend-950` / `Atlas-A5` (Da Vinci v3, CANN 9.3+, native HiF8/MXFP8/MXFP4, UnifiedBus, coroutine pipeline)
   - **NEVER** copy `Atlas-A5` / `CANN 9.3+` code (e.g., `deepseek-ai/DeepGEMM-Ascend`, `aclnnGemmSyrk`) onto `910B` / `Atlas-A2` / `Atlas-A3`.
   - **NEVER** treat `nvidia-gpu` / `methodology-ref` / `methodology-only` resources (e.g., `FlashMLA`, `DeepEP`, `CUTLASS`, `KernelWiki`, `TileGym`, `FA4`) as directly compilable Ascend code. Borrow algorithms and empirical methodology only.

2. **Empirical-First Closed-Loop Workflow**
   Follow **Think First → Baseline → Correctness → Safety → Profile → Optimize → Re-verify**:
   1. Record exact hardware SKU, CANN version, input shapes, dtypes, and baseline latency.
   2. Verify numerical precision against a trusted reference using `msprobe` or strict FP32 tolerance checks before tuning.
   3. Run `mssanitizer` on custom Ascend C kernels to rule out UB/GM out-of-bounds, data races, and inter-core deadlocks.
   4. Profile with `msopprof` (single-op hardware/simulator metrics) or `msprof` + `msprof-analyze` (end-to-end). Identify the dominant bottleneck (see [`knowledge/msopprof_diagnosis.md`](knowledge/msopprof_diagnosis.md)).
   5. Change **one hypothesis at a time** (tiling, double buffering, fusion, bank-conflict padding, layout, sync), re-measure on target hardware, and revert regressions.
   6. Re-verify across **all shapes** (aligned, unaligned tails, small/large batches, dynamic shapes).

3. **Anti-Reward-Hacking Checklist**
   - Do **NOT** silently fall back to `torch_npu` / `aclnn` / eager PyTorch ops when asked to build or optimize a custom kernel.
   - Do **NOT** hardcode branches for a single benchmark shape.
   - Do **NOT** weaken tolerance thresholds, skip warmups, or omit synchronization when reporting speedups.
   - Do **NOT** declare a kernel faster based on simulator estimates alone—verify real device wall-clock time.

## 2. Operator Stack Selection Decision Tree

Start from the highest-leverage maintainable layer and drop lower only when profiling proves the ceiling is insufficient:

1. **Reuse Production Official Ops First**
   - Transformer / Attention / MoE → `cann/ops-transformer`, `vllm-project/vllm-ascend`, `sgl-project/sgl-kernel-npu`
   - NN / Low-bit Quantization (FP8 / MXFP8 / MXFP4 / W4A16) → `cann/ops-nn`
2. **Rapid Cross-Platform / Fusion Prototyping (Python)**
   - Standard LLM Triton primitives → `FlagOpen/FlagGems`
   - Custom block-level fusion / vector / reduction → `triton-lang/triton-ascend` (+ `Ascend/triton-ascend-ops`)
   - Explicit tiled pipelines across Cube/Vector → `tile-ai/tilelang-ascend` / `cann/pto-isa` (via `AscendNPU-IR`)
3. **Maximum Hardware Control (C++ Templates / Intrinsics)**
   - GEMM / Grouped GEMM / Cube-Vector epilogue fusion / HiFloat8 / Flash-MLA → `cann/catlass` (A2/A3) or `deepseek-ai/DeepGEMM-Ascend` (A5 / CANN 9.3+ only)
   - Irregular shapes, bespoke sync, or extreme tail handling → Raw `Ascend C` (guided by `knowledge/ascendc_pitfalls.md`)
4. **Framework Integration**
   - PyTorch ATen registration / dispatching → `Ascend/pytorch` & `Ascend/op-plugin`

## 3. Local Knowledge & Deterministic Retrieval Map

Read local offline references **before** searching external dynamic portals:

- Microarchitecture & generation isolation: [`knowledge/hardware_specs.md`](knowledge/hardware_specs.md)
- Profiling & bottleneck diagnosis matrix: [`knowledge/msopprof_diagnosis.md`](knowledge/msopprof_diagnosis.md)
- High-frequency Ascend C / DSL bugs & checks: [`knowledge/ascendc_pitfalls.md`](knowledge/ascendc_pitfalls.md)
- Structured external index (`data/*.yaml`), queried deterministically with:

```bash
python scripts/query_hub.py --soc Atlas-A2 --topic mla
python scripts/query_hub.py --soc Atlas-A5 --json
python scripts/query_hub.py --tier S --type skill
python scripts/query_hub.py --keyword "bank conflict"
```

## 4. Key External Skill Companions

- `gitcode.com/ascend/agent-skills` — focus strictly on `skills/ascendc-operator-*`, `skills/catlass-operator-*`, `skills/triton-operator-*`, `skills/tilelang-*`, and `skills/ascend-profiling-anomaly` (skip unrelated ops/K8s/driver skills).
- `gitcode.com/cann/cannbot-skills` — official CANN 9.0+ workflows spanning Ascend C, PyPTO, TileLang, and Triton.
- `github.com/DAGroup-PKU/ResearchBoost-Agent/tree/ascend/skills/ascend-opt` — 4-layer pipeline model, overlap factor, and generation hard isolation for Atlas A2/A3.
