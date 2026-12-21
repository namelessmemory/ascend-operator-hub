# High-Frequency Ascend C / DSL Operator Pitfalls

A compact technical reference of bugs, hardware traps, and cross-platform porting gotchas in Ascend C, Triton-Ascend, and TileLang kernels.

---

## 1. Memory Alignment & Unaligned Tail Handling

- **32-byte alignment rule**: DMA transfers (`DataCopy` / `MTE2` / `MTE3`) and scratchpad allocations operate cleanly on **32-byte aligned** boundaries. Misaligned addresses or lengths cause silent truncation, garbage outputs, runtime faults, or severe bandwidth cliffs.
- **512B HBM burst alignment & transfer granularity**: While 32B is the minimum functional DMA alignment, saturating HBM bandwidth on Atlas A2/A3 requires **512B-aligned contiguous bursts** (ideally `>= 16 KB` per `DataCopy` transaction). Fragmented small DMA copies hit launch/latency walls long before peak HBM bandwidth.
- **Tail blocks**: Never assume sequence length, hidden size, or batch size is divisible by the tile size or 32B. Handle tail blocks explicitly (e.g., `DataCopyPad` / masked vector operations / safe padded UB rounding) and test odd/non-aligned shapes (e.g., `M = 1, 7, 17, 129`).
- **Workspace rounding**: Round temporary UB/L1 allocation sizes up to 32B multiples before slicing offsets.

---

## 2. UB Capacity & Double Buffering Traps

- Enabling double buffering (`BUFFER_NUM = 2`) **halves** the usable capacity per stage for each queued buffer.
- Budget **ALL** concurrent buffers in UB simultaneously: inputs + outputs + cast temporaries (e.g., FP16/BF16 → FP32) + reduction scratchpads + broadcast tensors.
- Exceeding UB capacity triggers compile failures, Triton-Ascend spilling/slowdown, or runtime OOM faults—query platform UB size on the host (`platform_ascendc`) and derive tiling dynamically rather than hardcoding magic byte constants.

---

## 3. Data Layout Transitions (ND vs NZ Fractal)

- Cube (`AIC`) matrix operations operate natively on fractal layouts (e.g., `FRACTAL_NZ` / `FRACTAL_Z`), whereas PyTorch tensors and Vector (`AIV`) ops usually expect row-major `ND`.
- Redundant layout conversions (`ND ↔ NZ`) in inner loops erase GEMM speedups. Keep weights/tiles in fractal layout when reused across steps, or fuse contiguous conversion during `MTE2`/`L1` staging.
- Non-contiguous sparse gathers (e.g., per-token KV loads in DSA/MLA) cannot use contiguous hardware on-the-fly ND2NZ conversion—see [`attention_mla_fusion.md`](attention_mla_fusion.md).

---

## 4. Synchronization Deadlocks & Data Races

- **Do NOT mix manual `SetFlag`/`WaitFlag` blindly with `TQue`**: High-level Ascend C `TQue` (`EnQue` / `DeQue`) automatically manages cross-stage pipeline synchronization. Manually stacking redundant `SetFlag` / `WaitFlag` calls on top of `TQue`-managed buffers easily causes **deadlocks** or destroys overlap.
- **Mismatched `SetFlag` / `WaitFlag` pairs**: Every cross-pipe dependency must have a matching signal and wait in exact execution order across **every control-flow branch** (including tail and early-return paths). Missing one hangs the NPU.
- **Over-broad `PipeBarrier<PIPE_ALL>()`**: Masks races during prototyping, **but destroys pipeline overlap**. Replace with precise pipe-pair sync (`MTE2→V`, `V→MTE3`, `MTE1→M`, etc.) after verifying with `mssanitizer`.
- **Inter-core sync**: Only synchronize across AIC/AIV or different cores when required; validate race/sync safety via `mssanitizer`.

---

## 5. Numerical Precision & Mixed-Precision Drift

- **Reductions & Softmax / RMSNorm**: Accumulate long reductions (`sum`, `sumsq`, `exp` denominator, attention `QK^T` partial sums) in **`FP32`**, normalize, then cast back on store. Do not accumulate directly in `FP16` or `BF16`.
- **Online Softmax stability**: Maintain running `max` in FP32 and rescale previous accumulators carefully before adding new tiles.
- **Low-bit Quantization (W4A16 / W8A8 / FP8 / MXFP4)**: Watch scale/zero-point broadcasting alignment and inspect saturation/NaN/Inf edge cases using `msprobe` dump comparisons across representative dynamic ranges.

---

## 6. Cross-Platform Porting Traps (CUDA → Ascend)

| CUDA Assumption | Ascend Reality |
| :--- | :--- |
| Transparent hardware L1 cache coalescing | Explicit software-managed scratchpads (`L1`, `L0A/B/C`, `UB`); no automatic caching of arbitrary pointer dereferences. |
| Warp-level SIMT shuffle / divergence freedom | **A2 / A3 AIV is pure SIMD** (no CUDA warp shuffles); hybrid SIMD+SIMT arrives on **Ascend 950 / A5**. |
| Row/column-major stride math directly on tensor core operands | Cube operands require fractal layouts (`FRACTAL_NZ` / `FRACTAL_Z`) and 32B/512B DMA alignment. |
| In-place accumulator rescaling in registers (e.g., FlashAttention `O *= exp(...)`) | **`L0C` cannot perform in-place scalar multiplication**—see [`attention_mla_fusion.md`](attention_mla_fusion.md) for UB accumulator patterns. |
| Single SM owns both MMA and SFU/vector instructions | Decoupled `AIC` and `AIV` (1:2 ratio); inter-engine communication flows through L0C→FixPipe/GM/UB pipelines. |
