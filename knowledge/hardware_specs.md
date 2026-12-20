# Ascend NPU Microarchitecture & Generation Isolation Guide

> [!IMPORTANT]
> Exact usable scratchpad bytes, core counts, and clock/bandwidth figures vary by specific SKU, driver/HDK, and CANN runtime workspace reservation. Treat the numbers below as **planning priors** and always confirm on the target machine via platform query APIs (`platform_ascendc`) and `msopprof`.

---

## 1. Da Vinci Decoupled Core Architecture (AIC vs AIV)

Modern Ascend AI Cores decouple matrix and vector execution into specialized engines with **explicit software-managed scratchpad memories** (unlike transparent GPU L1 caches):

```text
Matrix Path (AIC / Cube):
  GM (HBM) ──[MTE2]──> L1 Buffer ──[MTE1]──> L0A (Left Matrix)  ─┐
                                 ──[MTE1]──> L0B (Right Matrix) ─┼─> Cube (MAD) ──> L0C (Accum) ──[FixPipe]──> GM / L1

Vector Path (AIV / Vector):
  GM (HBM) ──[MTE2]──> UB (Unified Buffer) <──> Vector SIMD Engine ──[MTE3]──> GM (HBM)
```

Key architectural consequences for operator tuning:
- **AIC (AI Cube Core)** excels at dense matrix multiply-add (GEMM / Attention QK, PV).
- **AIV (AI Vector Core)** handles element-wise ops, Softmax/RMSNorm/RoPE, reductions, activations, and dequantization.
- **Asymmetric compute ratio**: Matrix throughput grows far faster than Vector/SFU (`exp`, `rsqrt`) throughput and HBM bandwidth—keep heavy non-matrix work fused or hidden behind Cube pipelines (conceptually aligned with FlashAttention-4's asymmetric scaling co-design).
- **Explicit data movement**: Overlapping `MTE2` (GM→on-chip), compute (`Cube`/`Vector`), and `MTE3`/`FixPipe` (on-chip→GM) requires deliberate **double/multi-buffering** and explicit pipe synchronization events.

---

## 2. Reference On-Chip Scratchpad Budgets (Ascend 910B / Atlas A2 Typical Per-Core)

| Buffer | Typical Capacity | Attached Unit | Primary Usage |
| :--- | :--- | :--- | :--- |
| **L1 Buffer** | **512 KB** | AIC (Cube) | Intermediate staging between GM/L2 and L0A/L0B |
| **L0A Buffer** | **64 KB** | AIC (Cube) | Left operand matrix tiles ($A$) for MAD |
| **L0B Buffer** | **64 KB** | AIC (Cube) | Right operand matrix tiles ($B$) for MAD |
| **L0C Buffer** | **128 KB** | AIC (Cube) | Matrix multiply accumulator (typically FP32 partial sums) |
| **UB (Unified Buffer)** | **192 KB** *(~196 KB accounting variants)* | AIV (Vector) | Vector inputs/outputs, reductions, alignment & intermediate fusion |

> **Rule of Thumb**: When enabling **double buffering** (`BUFFER_NUM = 2`), effective per-stage usable tile budget halves. Always leave headroom for temporary cast/broadcast/reduction workspaces (e.g., FP16/BF16 → FP32 accumulation).

---

## 3. Generation Hard Isolation Matrix

Never mix kernels, compiler flags, or ISA intrinsics across these generations without explicit dispatch guards:

| Tag in Hub | Representative Hardware | Architecture / Interconnect | CANN Line | Key Operator & Ecosystem Boundaries |
| :--- | :--- | :--- | :--- | :--- |
| **`910B` / `Atlas-A2`** | Ascend 910B | Da Vinci v2 (decoupled AIC/AIV) | CANN 8.x / 9.0+ | Primary baseline for `catlass`, `ops-transformer`, `ops-nn`, `triton-ascend`, `tilelang-ascend`, `vllm-ascend`, `sgl-kernel-npu`. |
| **`Atlas-A3`** | Ascend 910C (dual-die) / Atlas 900 A3 SuperPoD (CloudMatrix384) | Da Vinci v2 dual-die, high-bandwidth SuperPoD fabric | CANN 8.x / 9.0+ | Pay special attention to dual-die scheduling, L2 cache reuse, and MoE `MC2` comm-compute overlap across SuperPoD links. |
| **`Ascend-950` / `Atlas-A5`** | Ascend 950PR / 950DT | Da Vinci v3, HiZQ 2.0 / high-BW HBM, UnifiedBus (UBoE) | **CANN 9.3+** | Native low-precision (**HiF8 / MXFP8 / MXFP4**), coroutine-based pipelines, `aclnnGemmSyrk`. **`deepseek-ai/DeepGEMM-Ascend` targets this generation ONLY.** |
| **`nvidia-gpu` + `methodology-ref` / `methodology-only`** | NVIDIA Hopper / Blackwell | SIMT / TMA / WGMMA / TMEM | CUDA / CUTLASS | **NOT runnable on Ascend.** Use strictly for algorithmic insights (`FlashMLA`, `DeepEP`, `FlashAttention-4`, `CUTLASS/CuTe DSL`) or agent workflow discipline (`KernelWiki`, `TileGym`). |

---

## 4. Related References in This Repo

- Pipeline bottleneck diagnosis: [`msopprof_diagnosis.md`](msopprof_diagnosis.md)
- Common coding & precision traps: [`ascendc_pitfalls.md`](ascendc_pitfalls.md)
- Query hardware-specific repos: `python scripts/query_hub.py --soc Atlas-A2` / `--soc Atlas-A3` / `--soc Atlas-A5`
