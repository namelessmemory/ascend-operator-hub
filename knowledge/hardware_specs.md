# Ascend NPU Microarchitecture & Generation Isolation Guide

> [!IMPORTANT]
> Exact usable scratchpad bytes, core counts, and clock/bandwidth figures vary by specific SKU, driver/HDK, and CANN runtime workspace reservation. Treat the numbers below as **planning priors** and confirm on the target device via platform query APIs (`platform_ascendc`) and `msprof op`.

---

## 1. Da Vinci Decoupled Core Architecture (AIC vs AIV & 1:2 Ratio)

Modern Ascend AI Cores decouple matrix and vector execution into specialized engines with **explicit software-managed scratchpad memories** (unlike transparent GPU L1 caches):

```text
Matrix Path (AIC / Cube):
  GM (HBM) ──[MTE2]──> L1 Buffer ──[MTE1]──> L0A (Left Matrix)  ─┐
                                 ──[MTE1]──> L0B (Right Matrix) ─┼─> Cube (MAD) ──> L0C (Accum) ──[FixPipe]──> GM / L1

Vector Path (AIV / Vector):
  GM (HBM) ──[MTE2]──> UB (Unified Buffer) <──> Vector SIMD Engine ──[MTE3]──> GM (HBM)
```

Key structural properties:
- **AIC:AIV = 1:2 Core Ratio**: Each logical AI Core cluster pairs **1 AI Cube Core (AIC)** with **2 AI Vector Cores (AIV)** (e.g., Ascend 910B SKU variants with 20 or 24 AIC / 40 or 48 AIV; Ascend 950DT reference config with 32 AIC / 64 AIV).
  - Practical implication: `SetBlockDim` and task partitioning must account for whether the workload is Cube-bound, Vector-bound, or mixed 1C2V (`mix` kernel). Pairing 1C2V helps amortize `MTE2` issue queues, FixPipe output bandwidth, dequantization, and Softmax work.
- **Asymmetric compute ratio**: Matrix throughput scales far faster than Vector/SFU (`exp`, `rsqrt`) throughput and HBM bandwidth. Heavy non-matrix work benefits from fusion or overlap behind Cube pipelines (conceptually aligned with FlashAttention-4).
- **Explicit data movement**: Overlapping `MTE2` (GM→on-chip), compute (`Cube`/`Vector`), and `MTE3`/`FixPipe` (on-chip→GM) requires deliberate double/multi-buffering and explicit pipe synchronization.

---

## 2. Reference On-Chip Scratchpad Budgets (Ascend 910B / Atlas A2 Per-Core)

| Buffer | Typical Capacity | Attached Unit | Primary Usage |
| :--- | :--- | :--- | :--- |
| **L1 Buffer** | **512 KiB** | AIC (Cube) | Intermediate staging between GM/L2 and L0A/L0B |
| **L0A Buffer** | **64 KiB** | AIC (Cube) | Left operand matrix tiles ($A$) for MAD |
| **L0B Buffer** | **64 KiB** | AIC (Cube) | Right operand matrix tiles ($B$) for MAD |
| **L0C Buffer** | **128 KiB** | AIC (Cube) | Matrix multiply accumulator (typically FP32 partial sums) |
| **UB (Unified Buffer)** | **192 KiB** (`196,608` bytes) | AIV (Vector) | Vector inputs/outputs, reductions, alignment & fusion intermediates |

> Note: Some documents cite `~196 KB` for UB—this is simply the decimal SI conversion of `192 KiB` (`196,608 B`), not a separate hardware capacity variant. Enabling double buffering (`BUFFER_NUM = 2`) halves the effective per-stage usable tile budget.

---

## 3. Ascend 950 / Atlas A5 Architectural Deltas (Planning Priors)

Verify exact device parameters via `platform_ascendc` and installed CANN 9.2+/9.3+ headers:

| Dimension | Ascend 910B / Atlas A2 (Da Vinci v2) | Ascend 950 / Atlas A5 (Da Vinci v3) |
| :--- | :--- | :--- |
| **Core Model** | Decoupled AIC/AIV pure SIMD vector (1:2 ratio) | Hybrid **SIMD + SIMT** execution model (1:2 AIC:AIV ratio, e.g., 32 AIC / 64 AIV on 950DT ref) |
| **Variants & HBM** | Ascend 910B (HBM) | **950DT** (decode/training, HiZQ 2.0, up to ~4.0 TB/s) & **950PR** (prefill/rec, HiBL 1.0) |
| **Native Low-Bit Formats** | FP16 / BF16 / INT8 (W4A16/W8A8 via dequant) | Native **FP8 / HiF8 / MXFP8 / MXFP4 / HiF4** (~1 PFLOPS FP8-class, ~2 PFLOPS MXFP4-class) |
| **On-Chip Memory** | UB `192 KiB`, L0C `128 KiB` | Expanded scratchpads (UB up to **256 KiB** class, L0C **256 KiB** class) |
| **Pipeline & Queues** | Standard MTE/TQue async staging | Coroutine-based pipelines; per-AIV `MTE2` max **16** outstanding requests (observed in FlashMLA 950 report); 1C1V FixPipe bandwidth (~128 B/cycle/AI Core ref) |
| **Scale-Up Interconnect** | HCCS / RoCE | **UnifiedBus 2.0** (`UB Link`, `UBMEM`, `URMA`, `UBoE`) |

---

## 4. Generation Hard Isolation Matrix

Never mix kernels, compiler flags, or ISA intrinsics across generations without explicit dispatch guards:

| Tag in Hub | Representative Hardware | Architecture / Interconnect | CANN Line | Key Operator & Ecosystem Boundaries |
| :--- | :--- | :--- | :--- | :--- |
| **`910B` / `Atlas-A2`** | Ascend 910B | Da Vinci v2 (decoupled AIC/AIV) | CANN 8.x / 9.0+ | Baseline for `catlass`, `ops-transformer`, `ops-nn`, `ops-math`, `triton-ascend`, `tilelang-ascend`, `vllm-ascend`, `sgl-kernel-npu`, `FlagGems`. |
| **`Atlas-A3`** | Ascend 910C (dual-die) / CloudMatrix384 | Da Vinci v2 dual-die, SuperPoD fabric | CANN 8.x / 9.0+ | Dual-die scheduling, L2 cache reuse, and MoE `MC2` comm-compute overlap across SuperPoD links. |
| **`Ascend-950` / `Atlas-A5`** | Ascend 950PR / 950DT | Da Vinci v3, hybrid SIMD+SIMT, UnifiedBus 2.0 | **CANN 9.2+ / 9.3+** | Native `HiF8 / MXFP8 / MXFP4`, coroutine pipelines, `UBMEM`/`URMA`, `aclnnGemmSyrk`. **`DeepGEMM-Ascend` (9.3+), `DeepEP-Ascend` (9.2+), and `FlashMLA` main branch (9.2+) target this generation ONLY.** |
| **`nvidia-gpu` + `methodology-ref`** | NVIDIA Hopper / Blackwell | SIMT / TMA / WGMMA / TMEM | CUDA / CUTLASS | **NOT runnable on Ascend.** Algorithmic/architectural references only (`CUTLASS`, `FlashAttention-4`, `FlashInfer`, NVIDIA `DeepEP`). |

---

## 5. Related Local References

- Profiling & bottleneck diagnosis: [`msopprof_diagnosis.md`](msopprof_diagnosis.md)
- Ascend C & porting pitfalls: [`ascendc_pitfalls.md`](ascendc_pitfalls.md)
- GEMM tiling & fractal layouts: [`gemm_and_layout.md`](gemm_and_layout.md)
- Attention, MLA & fusion patterns: [`attention_mla_fusion.md`](attention_mla_fusion.md)
- MoE communication & low-bit quantization: [`moe_comm_and_quant.md`](moe_comm_and_quant.md)
