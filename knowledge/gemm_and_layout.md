# GEMM Tiling, Fractal Layout & L2 Reuse Reference

Concise technical reference for matrix multiplication (`GEMM`), epilogue fusion, L2 cache reuse, and Grouped/MoE GEMM optimization on Ascend NPUs.

---

## 1. Cube Pipeline & On-Chip Tiling Budgets

```text
GM (HBM/L2) ──[MTE2]──> L1 (staging) ──[MTE1]──> L0A / L0B ──[Cube MAD]──> L0C (FP32 accum) ──[FixPipe]──> GM / L1
```

Key tiling trade-offs:
- **Double buffering halves per-stage capacity**: On 910B/A2 (`L1: 512 KiB`, `L0A: 64 KiB`, `L0B: 64 KiB`, `L0C: 128 KiB`), enabling `BUFFER_NUM = 2` caps each L0A/L0B stage at `32 KiB` and each L0C ping-pong partition at `64 KiB`.
- **Cube saturation threshold**: Micro-benchmarks show that `M >= 64` is typically sufficient to saturate Cube MAD throughput (e.g., Ascend 950 FlashMLA report confirms `MMA_M = 64` reaches full Cube throughput).
- **Avoid filling L0C unnecessarily**: Oversized output tiles (e.g., `128 × 512` in FP32 = `256 KiB`) completely exhaust L0C on 950 and exceed L0C on 910B/A2, preventing pipelined accumulation or forcing spills to UB/GM.
- **FP32 accumulation / HF32 caveat**: Disabling HF32 for strict FP32 Cube matmul drops throughput drastically (e.g., down to ~256 FMA/cycle/AI Core on 950 vs 4096 FMA/cycle for BF16/FP16-class MAD). Avoid synthetic FP32 Cube multiplies in hot paths.

---

## 2. ND vs Fractal (`FRACTAL_NZ` / `FRACTAL_Z`) Layout

- **Why fractal exists**: The Cube MAD engine natively consumes 16×16-aligned fractal blocks (`FRACTAL_NZ` / `FRACTAL_Z`; exact block dimensions depend on dtype such as FP16/BF16 vs INT8/FP8). PyTorch tensors and Vector units default to row-major `ND`.
- **Avoid inner-loop conversions**: Converting `ND ↔ NZ` on every $K$-iteration cancels GEMM compute gains.
  - **Static / reused weights**: Pre-pack into fractal layout once or keep them cached in L1/L2 across iterations.
  - **Contiguous activations**: Fuse ND→NZ conversion on the fly during `MTE2` (`GM → L1`) staging when supported by hardware and stride alignment.
- **FixPipe epilogue fusion**: On the `L0C → GM / L1` path, `FixPipe` supports hardware-fused post-processing (e.g., FP32→FP16/BF16 cast, bias add, scale, activation, quantization) depending on generation—eliminating an extra UB round-trip and `MTE3` write-back.

---

## 3. L2 Cache Reuse & Grid Swizzling

- **Problem with linear row-major block scheduling**: When AIC cores sweep `M`-tiles linearly along rows of `C`, concurrent cores fetch distinct `A` rows while evicting `B` columns before reuse, thrashing L2 cache on large shapes.
- **Swizzle / diagonal grid ordering**: Grouping output tiles into 2D super-blocks (e.g., swizzle along `M` or `N` groups, or diagonal block scheduling) keeps active `A` and `B` slices hot in L2 across multiple AIC cores simultaneously.
- **When it matters**: Most impactful on large GEMM shapes whose working set exceeds L2 capacity or when `MTE2` latency/bandwidth ratio is elevated in `msprof op`.

---

## 4. Grouped GEMM & MoE GEMM Patterns

- **Uneven expert token counts**: MoE layers assign varying numbers of tokens (`M_i`) to each expert. Naive one-core-per-expert mapping causes severe tail-wave core idling.
- **Common mitigation patterns**:
  - **Persistent / dynamic tile scheduling**: Partition all `(expert_id, m_tile, n_tile)` tasks across active cores so fast cores pick up remaining tiles dynamically.
  - **Alignment & padding**: Pad group boundaries to hardware/DMA multiples (or use offset tables with tail masking) to keep Cube tiles aligned without corrupting neighboring experts.
  - **Dual-buffer metadata prefetch**: Stage group offset/tiling tables in Scalar/L1 cleanly so `Scalar` ratio stays low.

---

## 5. Primary Source Pointers

- **Atlas A2 / A3**: `cann/catlass` (white-box GEMM / Cube-Vector epilogue templates, HiFloat8, Flash-MLA)
- **Atlas A5 / Ascend 950 (CANN 9.3+ only)**: `deepseek-ai/DeepGEMM-Ascend` (BF16/FP8/FP4 GEMM, sparse loading, coroutine pipeline, MegaMoE)
- **Multi-backend Tile DSL**: `tile-ai/tilelang-ascend`, `cann/pto-isa`, `cann/pypto`
- **Cross-platform layout theory (`methodology-ref`)**: `NVIDIA/cutlass` (CUTLASS / CuTe DSL)
