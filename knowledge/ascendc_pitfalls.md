# High-Frequency Ascend C / DSL Operator Pitfalls

A compact checklist of real-world bugs and performance traps that frequently trip up AI Agents writing Ascend C, Triton-Ascend, or TileLang kernels.

---

## 1. Memory Alignment & Unaligned Tail Handling

- **32-byte alignment rule**: DMA transfers (`DataCopy` / `MTE2` / `MTE3`) and scratchpad allocations operate cleanly on **32-byte aligned** boundaries. Misaligned addresses or lengths cause silent truncation, garbage outputs, runtime faults, or severe bandwidth cliffs.
- **Tail blocks**: Never assume sequence length, hidden size, or batch size is divisible by the tile size or 32B. Always handle tail blocks explicitly (e.g., `DataCopyPad` / masked vector operations / safe padded UB rounding) and test **odd/prime/non-aligned shapes** (like `M=1, 7, 17, 129`).
- **512B HBM burst alignment & transfer granularity**: While 32B is the minimum functional DMA alignment, saturating HBM bandwidth on Atlas A2/A3 requires **512B-aligned contiguous bursts** (ideally `>= 16KB` per `DataCopy` transaction). Fragmented small DMA copies hit launch/latency walls long before peak HBM bandwidth.
- **Workspace rounding**: Round temporary UB/L1 allocation sizes up to 32B multiples before slicing offsets.

---

## 2. UB Capacity & Double Buffering Traps

- Enabling double buffering (`BUFFER_NUM = 2`) **halves** the usable capacity per stage for each queued buffer.
- Remember to budget **ALL** concurrent buffers in UB simultaneously: inputs + outputs + cast temporaries (e.g., FP16/BF16 → FP32) + reduction scratchpads + broadcast tensors.
- Exceeding UB capacity triggers compile failures, Triton-Ascend spilling/slowdown, or runtime OOM faults—query platform UB size on the host and derive tiling dynamically rather than hardcoding magic byte constants.

---

## 3. Data Layout Transitions (ND vs NZ Fractal)

- Cube (`AIC`) matrix operations operate natively on fractal layouts (e.g., `FRACTAL_NZ` / `FRACTAL_Z`), whereas PyTorch tensors and Vector (`AIV`) ops usually expect row-major `ND`.
- Redundant layout conversions (`ND ↔ NZ`) in inner loops erase GEMM speedups. Keep weights/tiles in fractal layout when reused across steps, or fuse conversion during `MTE2`/`L1` staging.
- Never copy CUDA row/column-major stride assumptions directly into `L0A`/`L0B`/`L0C` address calculations.

---

## 4. Synchronization Deadlocks & Data Races

- **Do NOT mix manual `SetFlag`/`WaitFlag` blindly with `TQue`**: High-level Ascend C `TQue` (`EnQue` / `DeQue`) automatically manages cross-stage pipeline synchronization. Manually stacking redundant `SetFlag` / `WaitFlag` calls on top of `TQue`-managed buffers can easily cause **deadlocks** or destroy overlap.
- **Mismatched `SetFlag` / `WaitFlag` pairs**: Every cross-pipe dependency must have a matching signal and wait in the exact execution order across **every control-flow branch** (including tail and early-return paths). Missing one hangs the NPU.
- **Over-broad `PipeBarrier<PIPE_ALL>()`**: Fixes races quickly during prototyping, **but destroys pipeline overlap**. Replace with precise pipe-pair sync (`MTE2→V`, `V→MTE3`, `MTE1→M`, etc.) only after passing `mssanitizer`.
- **Inter-core sync**: Only synchronize across AIC/AIV or different cores when genuinely required; always run `mssanitizer` in race/sync-check mode after changing sync primitives.

---

## 5. Numerical Precision & Mixed-Precision Drift

- **Reductions & Softmax / RMSNorm**: Never accumulate long reductions (`sum`, `sumsq`, `exp` denominator, attention `QK^T` partial sums) directly in `FP16` or `BF16`. Upcast to **`FP32`**, reduce/normalize, then cast back on store.
- **Online Softmax stability**: Maintain running `max` in FP32 and rescale previous accumulators carefully before adding new tiles.
- **Low-bit Quantization (W4A16 / W4A8 / FP8 / MXFP4)**: Watch scale/zero-point broadcasting alignment and verify saturation/NaN/Inf edge cases using `msprobe` dump comparison across representative dynamic ranges.

---

## 6. Anti-Reward-Hacking Verification Checklist

Before claiming a kernel implementation is complete or faster:

- [ ] No silent fallback to `torch_npu` / `aclnn` / eager PyTorch reference inside the hot path.
- [ ] No shape-specific hardcoded lookup table for benchmark inputs.
- [ ] Same input tensors, dtypes, and error tolerances across baseline and candidate.
- [ ] Warmup iterations excluded and proper device synchronization performed before/after timing.
- [ ] Passed **both** `msprobe`/reference numerical checks AND `mssanitizer` memory/race/sync checks.
- [ ] Verified on aligned, unaligned tail, small-M (decode), and large-M (prefill) shapes.
