# Attention, MLA & Fusion Optimization Reference

Concise technical reference for Attention, Multi-head Latent Attention (MLA), Sparse Attention (DSA/NSA), and Cube–Vector asynchronous pipelining on Ascend NPUs.

---

## 1. Asymmetric Compute Scaling (AIC vs AIV / SFU)

- Matrix throughput on `AIC` (Cube) scales significantly faster than Vector/SFU (`exp`, `rsqrt`, `max`, `sum`) throughput on `AIV` and HBM/L2 bandwidth.
- **Ping-pong / async overlap**: Overlap Cube computation of tile $k+1$ (`QK^T` / `PV`) with Vector Softmax, dequantization, and epilogue work of tile $k$. This mirrors the asymmetric-scaling co-design analyzed in FlashAttention-4 (`arxiv:2603.05451`, `methodology-ref`).
- **Software/bounded `exp` optimization**: Reducing transcendental SFU pressure (keeping exponent inputs bounded and minimizing redundant rescale passes) yields direct end-to-end latency gains when `AIV` lags `AIC`.

---

## 2. Online Softmax on Decoupled AIC/AIV

Running states (all maintained in **`FP32`**): `running_max [h_q]`, `running_max_for_softmax [h_q]`, `running_sumexp [h_q]`, and `out_accum [h_q, d_v]`.

Two Ascend-specific design constraints (verified in DeepSeek's Ascend 950 FlashMLA deep-dive):

1. **Where to keep the output accumulator (`out_accum`)**:
   - **Hardware constraint**: `L0C` can only be drained via `FixPipe` or accumulated into by the Cube engine—it **cannot perform in-place scalar multiplication** (`O *= exp(old_max - new_max)`).
   - Pulling `L0C → UB`, rescaling, and multiplying by an identity matrix to load back into `L0C` wastes Cube cycles (and strict FP32 without HF32 severely throttles Cube throughput).
   - **Preferred pattern**: Keep `out_accum` on **AIV (UB)** and accumulate `FixPipe`-drained partial `PV` outputs from Cube onto UB directly.

2. **Skip-scale Online Softmax**:
   - Trigger rescaling of `out_accum` and `running_sumexp` **only when** any row satisfies `running_max[i] - running_max_for_softmax[i] > RESCALE_THRES` (e.g., `6.0`).
   - If no row crosses the threshold, skip the `out_accum` rescale multiply entirely for that tile—cutting Vector traffic while keeping `exp(running_max - running_max_for_softmax) <= exp(6)`.

---

## 3. 1C2V vs 1C1V Pairing Trade-Offs

Although running `1C1V` frees the second Vector core per AI Core for unrelated modules, high-utilization Attention/MLA kernels typically require **`1C2V` (1 Cube + 2 Vector cores)**:

- **`MTE2` issue-queue entry limit**: On Ascend 950, a single AIV can hold at most **16** outstanding (issued but incomplete) `MTE2` copy requests—severely throttling sparse KV token gathering under 1C1V.
- **KV dequantization bound**: During decode with FP8/FP4 KV cache, a single AIV's dequantization throughput can lag behind Cube `QK^T`/`PV` consumption.
- **FixPipe bandwidth bound**: With 1C1V on Ascend 950, FixPipe drain bandwidth (~128 B/cycle/AI Core ref) forces large `B_TOPK` tiles (e.g., `>= 96–128`) just to avoid FixPipe becoming the bottleneck, worsening UB pressure and `MTE2` queue pressure.
- **Result**: Splitting `MTE2` issuing, KV dequantization, FixPipe draining, and Softmax across **2 AIVs** keeps Cube fed.

---

## 4. MLA & Sparse Attention (DSA / NSA) Patterns

- **MLA latent KV compression**: Storing compressed latent KV dramatically cuts HBM read bytes in memory-bound decode and long-context prefill.
- **Sparse KV gather vs ND2NZ layout conversion**: Contiguous dense Attention fuses `ND → NZ` conversion during `MTE2` (`GM → L1`). In token-level sparse Attention (DSA), KV tokens are gathered non-contiguously one token at a time via `MTE2`, **preventing contiguous hardware ND2NZ conversion on the fly**—plan explicit staging/layout conversion in UB or L1.
- **Coarse block-aligned sparsity (NSA)**: Grouping sparse reads into contiguous hardware-aligned blocks (compress / select / sliding window) improves burst efficiency and DMA utilization (`arxiv:2502.11089`).
- **End-to-end fusion around Attention**: Fusing adjacent small vector ops—e.g., `Q-norm + Q-RoPE + Attention + conjugate O-RoPE + FP8 cast`—eliminates intermediate GM round-trips (demonstrated in `FlashMLA` on Ascend 950: Prefill 425 TFlops / 98.5% peak, Decode 372 TFlops / 86.1% peak).

---

## 5. Primary Source Pointers

- **Atlas A2 / A3**: `cann/ops-transformer`, `cann/catlass` (Flash-MLA templates), `vllm-project/vllm-ascend`, `sgl-project/sgl-kernel-npu`
- **Atlas A5 / Ascend 950 (CANN 9.2+ only)**: `deepseek-ai/FlashMLA` + [`20260930-ascend-prefill-deep-dive-zh.md`](https://github.com/deepseek-ai/FlashMLA/blob/main/docs/20260930-ascend-prefill-deep-dive-zh.md)
- **Cross-platform theory (`methodology-ref`)**: `FlashAttention-4` (`arxiv:2603.05451`), `Native Sparse Attention` (`arxiv:2502.11089`), `deepseek-ai/DeepSelect` (DSA TopK), `flashinfer-ai/flashinfer`
